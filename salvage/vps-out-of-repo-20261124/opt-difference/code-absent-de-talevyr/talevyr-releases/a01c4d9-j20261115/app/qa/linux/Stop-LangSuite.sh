#!/usr/bin/env bash
set -euo pipefail
PROJECT_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
DRY_RUN=0
LOG_PATH=""
BACKEND_PORT=""
FRONTEND_PORT=""
STATE_FILE="$PROJECT_ROOT/qa/runtime/launcher-state.json"

write_step() { printf '%s\n' "$1"; if [[ -n "$LOG_PATH" ]]; then printf '%s\n' "$1" >> "$LOG_PATH"; fi; }
initialize_log_file() { if [[ -z "$LOG_PATH" ]]; then return; fi; if [[ "$LOG_PATH" != /* ]]; then LOG_PATH="$PROJECT_ROOT/$LOG_PATH"; fi; mkdir -p "$(dirname "$LOG_PATH")"; printf 'LangSuite stop log %s\n' "$(date -Iseconds)" > "$LOG_PATH"; }
collect_descendants() {
  local parent_pid="$1"
  local child
  while IFS= read -r child; do
    child="${child//[[:space:]]/}"
    [[ -z "$child" ]] && continue
    if [[ -z "${protected_pids[$child]:-}" && -z "${pid_seen[$child]:-}" ]]; then
      pid_seen[$child]=1
      pids+=("$child")
      collect_descendants "$child"
    fi
  done < <(ps -o pid= --ppid "$parent_pid" 2>/dev/null || true)
}
collect_protected_ancestors() {
  local current="$$"
  while [[ -n "$current" && "$current" =~ ^[0-9]+$ && "$current" != "0" ]]; do
    if [[ -n "${protected_pids[$current]:-}" ]]; then break; fi
    protected_pids[$current]=1
    current=$(ps -o ppid= -p "$current" 2>/dev/null | tr -d '[:space:]' || true)
  done
  return 0
}
load_state_value() {
  local key="$1"
  [[ -f "$STATE_FILE" ]] || return 0
  python3 - "$STATE_FILE" "$key" <<'PY'
import json, sys
from pathlib import Path
path = Path(sys.argv[1])
key = sys.argv[2]
try:
    data = json.loads(path.read_text(encoding='utf-8'))
except Exception:
    raise SystemExit(0)
value = data.get(key)
if value is None:
    raise SystemExit(0)
print(value)
PY
}
collect_port_owners() {
  local port="$1"
  [[ -n "$port" ]] || return 0
  python3 - "$port" <<'PY'
import os, sys
port = int(sys.argv[1])
hex_port = f"{port:04X}"
inodes = set()
for table in ('/proc/net/tcp', '/proc/net/tcp6'):
    try:
        with open(table, 'r', encoding='utf-8') as fh:
            next(fh, None)
            for line in fh:
                parts = line.split()
                if len(parts) < 10:
                    continue
                local = parts[1]
                if ':' not in local:
                    continue
                _, local_port = local.rsplit(':', 1)
                if local_port.upper() == hex_port:
                    inodes.add(parts[9])
    except FileNotFoundError:
        pass
owners = set()
for pid in os.listdir('/proc'):
    if not pid.isdigit():
        continue
    fd_dir = f'/proc/{pid}/fd'
    try:
        for fd in os.listdir(fd_dir):
            try:
                target = os.readlink(os.path.join(fd_dir, fd))
            except OSError:
                continue
            if target.startswith('socket:[') and target[8:-1] in inodes:
                owners.add(int(pid)); break
    except OSError:
        continue
for owner in sorted(owners):
    print(owner)
PY
}
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --log-path) shift; LOG_PATH="${1:-}" ;;
    --backend-port) shift; BACKEND_PORT="${1:-}" ;;
    --frontend-port) shift; FRONTEND_PORT="${1:-}" ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
  shift
done
initialize_log_file
write_step 'Stopping obvious local LangSuite processes...'
declare -A pid_seen=()
declare -A protected_pids=()
collect_protected_ancestors
pids=()
for key in backendPid frontendPid; do
  pid=$(load_state_value "$key" | tr -d '[:space:]' || true)
  if [[ -n "$pid" && "$pid" =~ ^[0-9]+$ && -z "${protected_pids[$pid]:-}" && -z "${pid_seen[$pid]:-}" ]]; then
    pid_seen[$pid]=1
    pids+=("$pid")
    collect_descendants "$pid"
  fi
done
[[ -n "$BACKEND_PORT" ]] || BACKEND_PORT=$(load_state_value backendPort | tr -d '[:space:]' || true)
[[ -n "$FRONTEND_PORT" ]] || FRONTEND_PORT=$(load_state_value frontendPort | tr -d '[:space:]' || true)
for port in "$BACKEND_PORT" "$FRONTEND_PORT"; do
  while IFS= read -r pid; do
    pid="${pid//[[:space:]]/}"
    [[ -z "$pid" ]] && continue
    [[ -n "${protected_pids[$pid]:-}" ]] && continue
    if [[ -z "${pid_seen[$pid]:-}" ]]; then
      pid_seen[$pid]=1
      pids+=("$pid")
      collect_descendants "$pid"
    fi
  done < <(collect_port_owners "$port")
done
mapfile -t candidate_rows < <(ps -eo pid=,args= | awk -v root="$PROJECT_ROOT" 'index($0, root) > 0 && ($0 ~ /uvicorn/ || $0 ~ /vite/ || $0 ~ /node .*vite/ || $0 ~ /npm run dev/ || $0 ~ /npm run preview/) {print $1}')
for pid in "${candidate_rows[@]}"; do
  pid="${pid//[[:space:]]/}"
  [[ -z "$pid" ]] && continue
  [[ -n "${protected_pids[$pid]:-}" ]] && continue
  if [[ -z "${pid_seen[$pid]:-}" ]]; then
    pid_seen[$pid]=1
    pids+=("$pid")
    collect_descendants "$pid"
  fi
done
if [[ ${#pids[@]} -eq 0 ]]; then
  write_step 'No obvious LangSuite backend/frontend processes were found.'
  [[ $DRY_RUN -eq 1 ]] && write_step 'Dry-run mode only described the stop plan.'
  exit 0
fi
if [[ $DRY_RUN -eq 1 ]]; then
  for pid in "${pids[@]}"; do write_step "[dry-run] Would stop process $pid"; done
  write_step 'Dry-run mode only described the stop plan.'
  exit 0
fi
for (( idx=${#pids[@]}-1; idx>=0; idx-- )); do kill -TERM "${pids[$idx]}" 2>/dev/null || true; done
sleep 1
for (( idx=${#pids[@]}-1; idx>=0; idx-- )); do
  pid="${pids[$idx]}"
  if kill -0 "$pid" 2>/dev/null; then kill -KILL "$pid" 2>/dev/null || true; fi
done
sleep 0.2
for pid in "${pids[@]}"; do
  if kill -0 "$pid" 2>/dev/null; then write_step "Process $pid is still alive after stop attempts."; else write_step "Stopped process $pid"; fi
done
rm -f "$STATE_FILE" "$PROJECT_ROOT"/qa/logs/backend-*.pid "$PROJECT_ROOT"/qa/logs/frontend-*.pid 2>/dev/null || true
