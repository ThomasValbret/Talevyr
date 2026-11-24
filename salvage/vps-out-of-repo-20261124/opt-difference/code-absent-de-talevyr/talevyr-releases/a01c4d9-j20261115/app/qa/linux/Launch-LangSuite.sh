#!/usr/bin/env bash
set -euo pipefail
PROJECT_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
CLIENT_DIR="$PROJECT_ROOT/client"
PYTHON_EXE="$PROJECT_ROOT/.venv/bin/python"
STATIC_DIST="$CLIENT_DIR/dist"
MAIN_PY="$PROJECT_ROOT/main.py"
PACKAGE_JSON_PATH="$CLIENT_DIR/package.json"
RUNTIME_DIR="$PROJECT_ROOT/qa/runtime"
STATE_FILE="$RUNTIME_DIR/launcher-state.json"
BACKEND_PORT=8000
FRONTEND_PORT=5000
NO_BROWSER=0
PREVIEW_BUILD=0
DRY_RUN=0
WAIT_TIMEOUT_SECONDS=90
SURFACE_MODE="jdr"
LOG_PATH=""
KILL_STALE_PORTS=1

write_step() { printf '%s\n' "$1"; if [[ -n "$LOG_PATH" ]]; then printf '%s\n' "$1" >> "$LOG_PATH"; fi; }
write_step_err() { printf '%s\n' "$1" >&2; if [[ -n "$LOG_PATH" ]]; then printf '%s\n' "$1" >> "$LOG_PATH"; fi; }
initialize_log_file() { if [[ -z "$LOG_PATH" ]]; then return; fi; if [[ "$LOG_PATH" != /* ]]; then LOG_PATH="$PROJECT_ROOT/$LOG_PATH"; fi; mkdir -p "$(dirname "$LOG_PATH")"; printf 'LangSuite launch log %s\n' "$(date -Iseconds)" > "$LOG_PATH"; }
require_path() { [[ -e "$1" ]] || { echo "$2 was not found at $1" >&2; exit 1; }; }
require_path_soft() {
  if [[ -e "$1" ]]; then return 0; fi
  if [[ $DRY_RUN -eq 1 ]]; then
    write_step "[dry-run] Missing $2 at $1; install/setup is expected to create or restore it before a real launch."
    return 0
  fi
  echo "$2 was not found at $1" >&2
  exit 1
}
require_command_soft() {
  if command -v "$1" >/dev/null 2>&1; then return 0; fi
  if [[ $DRY_RUN -eq 1 ]]; then
    write_step "[dry-run] Missing command '$1'; a real launch would require it in PATH."
    return 0
  fi
  echo "Required command '$1' was not found in PATH." >&2
  exit 1
}
port_available() { "$PYTHON_EXE" - "$1" <<'PY'
import socket, sys
port = int(sys.argv[1])
s = socket.socket()
try:
    s.bind(('127.0.0.1', port))
except OSError:
    raise SystemExit(1)
finally:
    s.close()
PY
}
wait_for_http() {
  local url="$1"; local label="$2"; local timeout="$3"
  "$PYTHON_EXE" - "$url" "$label" "$timeout" <<'PY'
import sys, time, urllib.request
url, label, timeout = sys.argv[1], sys.argv[2], int(sys.argv[3])
deadline = time.time() + timeout
while time.time() < deadline:
    try:
        with urllib.request.urlopen(url, timeout=2) as resp:
            if resp.status < 500:
                print(f"{label} ready at {url}")
                raise SystemExit(0)
    except Exception:
        time.sleep(0.4)
raise SystemExit(f"{label} did not become ready at {url} within {timeout} seconds.")
PY
}

collect_port_owners() {
  local port="$1"
  [[ -n "$port" ]] || return 0
  "$PYTHON_EXE" - "$port" <<'PYPORTS'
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
                if len(parts) < 10 or ':' not in parts[1]:
                    continue
                _, local_port = parts[1].rsplit(':', 1)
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
PYPORTS
}

kill_port_owners() {
  local port="$1"
  [[ -n "$port" ]] || return 0
  if [[ $DRY_RUN -eq 1 ]]; then
    write_step_err "[dry-run] Would free stale process(es) on port $port if needed."
    return 0
  fi
  local owners=()
  while IFS= read -r pid; do
    pid="${pid//[[:space:]]/}"
    [[ -n "$pid" && "$pid" =~ ^[0-9]+$ ]] && owners+=("$pid")
  done < <(collect_port_owners "$port" || true)
  [[ ${#owners[@]} -gt 0 ]] || return 0
  write_step_err "Freeing stale process(es) on port $port: ${owners[*]}"
  if [[ $DRY_RUN -eq 1 ]]; then return 0; fi
  for pid in "${owners[@]}"; do kill -TERM "$pid" 2>/dev/null || true; done
  sleep 0.6
  for pid in "${owners[@]}"; do if kill -0 "$pid" 2>/dev/null; then kill -KILL "$pid" 2>/dev/null || true; fi; done
}

tail_log_for_error() {
  local logfile="$1"
  [[ -f "$logfile" ]] || { write_step_err "No backend/frontend log was written at $logfile"; return 0; }
  write_step_err "Last log lines from $logfile:"
  tail -80 "$logfile" >&2 || true
}

format_command_for_log() {
  local out=()
  for part in "$@"; do
    if [[ "$part" == *' '* ]]; then out+=("\"$part\""); else out+=("$part"); fi
  done
  printf '%s' "${out[*]}"
}
start_or_describe() {
  local label="$1"; shift
  local workdir="$1"; shift
  local wait_url="$1"; shift
  local wait_label="$1"; shift
  local logfile="$1"; shift
  write_step_err "$label"
  write_step_err "$(format_command_for_log "$@")"
  if [[ $DRY_RUN -eq 1 ]]; then
    write_step_err "[dry-run] Would run in $workdir: $(format_command_for_log "$@")"
    printf '0'
    return 0
  fi
  mkdir -p "$(dirname "$logfile")"
  local started_pid
  # Redirect the entire detached subshell: otherwise it holds the command
  # substitution's stdout open until the long-lived server exits.
  started_pid=$( (cd "$workdir" && exec nohup "$@") > "$logfile" 2>&1 < /dev/null & printf '%s' "$!" )
  printf '%s\n' "$started_pid" > "$logfile.pid"
  if [[ -n "$wait_url" ]]; then
    local wait_output wait_status
    set +e
    wait_output=$(wait_for_http "$wait_url" "$wait_label" "$WAIT_TIMEOUT_SECONDS" 2>&1)
    wait_status=$?
    set -e
    if [[ $wait_status -ne 0 ]]; then
      write_step_err "$wait_output"
      if kill -0 "$started_pid" 2>/dev/null; then
        write_step_err "$wait_label did not become ready; stopping PID $started_pid to avoid a zombie process."
        kill -TERM "$started_pid" 2>/dev/null || true
        sleep 0.4
        kill -KILL "$started_pid" 2>/dev/null || true
      else
        write_step_err "$wait_label process exited before readiness."
      fi
      tail_log_for_error "$logfile"
      return $wait_status
    fi
    write_step_err "$wait_output"
  fi
  printf '%s' "$started_pid"
}
write_state_file() {
  local backend_pid="$1"
  local frontend_pid="$2"
  local browser_url="$3"
  mkdir -p "$RUNTIME_DIR"
  "$PYTHON_EXE" - "$STATE_FILE" "$SURFACE_MODE" "$BACKEND_PORT" "$FRONTEND_PORT" "$backend_pid" "$frontend_pid" "$browser_url" <<'PY'
import json, sys
from pathlib import Path
path = Path(sys.argv[1])
payload = {
  'surfaceMode': sys.argv[2],
  'backendPort': int(sys.argv[3]),
  'frontendPort': int(sys.argv[4]),
  'backendPid': int(sys.argv[5]) if sys.argv[5].isdigit() and int(sys.argv[5]) > 0 else None,
  'frontendPid': int(sys.argv[6]) if sys.argv[6].isdigit() and int(sys.argv[6]) > 0 else None,
  'browserUrl': sys.argv[7],
}
path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
PY
}
while [[ $# -gt 0 ]]; do
  case "$1" in
    --backend-port) shift; BACKEND_PORT="${1:-}" ;;
    --frontend-port) shift; FRONTEND_PORT="${1:-}" ;;
    --surface-mode) shift; SURFACE_MODE="${1:-}" ;;
    --no-browser) NO_BROWSER=1 ;;
    --preview-build) PREVIEW_BUILD=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --no-kill-stale-ports) KILL_STALE_PORTS=0 ;;
    --log-path) shift; LOG_PATH="${1:-}" ;;
    --wait-timeout-seconds) shift; WAIT_TIMEOUT_SECONDS="${1:-}" ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
  shift
done
initialize_log_file
require_path_soft "$PYTHON_EXE" 'Virtual environment python'
require_path "$MAIN_PY" 'Backend main.py'
if [[ "$SURFACE_MODE" != "jdr" && "$SURFACE_MODE" != "editor" ]]; then
  echo "Unknown surface mode '$SURFACE_MODE'. Expected 'jdr' or 'editor'." >&2
  exit 1
fi
SERVER_PROFILE=workbench
if [[ "$SURFACE_MODE" == "jdr" ]]; then SERVER_PROFILE=rpg; fi
if [[ "$SURFACE_MODE" == "editor" ]]; then
  require_path "$PACKAGE_JSON_PATH" 'Frontend package.json'
  require_path_soft "$CLIENT_DIR/node_modules" 'Frontend node_modules'
  require_command_soft npm
  if [[ $PREVIEW_BUILD -eq 1 ]]; then
    require_path_soft "$STATIC_DIST" 'Built frontend dist directory'
    write_step 'Editor launch mode uses the built dist output from the last successful install/build step.'
  else
    write_step 'Editor launch mode mirrors the classic QA path: backend + Vite dev server on the fixed frontend port.'
  fi
else
  write_step 'JDR branch launch mode is active: backend + hidden play shell on /play. Frontend dev server is not started in this mode.'
fi
if [[ $KILL_STALE_PORTS -eq 1 ]]; then
  kill_port_owners "$BACKEND_PORT"
  if [[ "$SURFACE_MODE" == "editor" ]]; then kill_port_owners "$FRONTEND_PORT"; fi
fi
if [[ $DRY_RUN -eq 0 ]]; then
  port_available "$BACKEND_PORT" || { echo "Backend port $BACKEND_PORT is already in use. Stop it or relaunch with --no-kill-stale-ports disabled." >&2; exit 1; }
  if [[ "$SURFACE_MODE" == "editor" ]]; then
    port_available "$FRONTEND_PORT" || { echo "Frontend port $FRONTEND_PORT is already in use. The launcher uses --strictPort and will not silently drift." >&2; exit 1; }
  fi
fi
BACKEND_LOG="$PROJECT_ROOT/qa/logs/backend-$BACKEND_PORT.log"
FRONTEND_LOG="$PROJECT_ROOT/qa/logs/frontend-$FRONTEND_PORT.log"
if [[ $DRY_RUN -eq 0 ]]; then
  write_step 'Checking backend import before launch...'
  (cd "$PROJECT_ROOT" && TALEVYR_SERVER_PROFILE="$SERVER_PROFILE" "$PYTHON_EXE" -c "import main; print('backend import ok')") || { echo 'Backend import failed before launch.' >&2; exit 1; }
fi
BACKEND_PID=$(start_or_describe "Starting $SERVER_PROFILE backend on http://127.0.0.1:$BACKEND_PORT" "$PROJECT_ROOT" "http://127.0.0.1:$BACKEND_PORT/openapi.json" 'Backend' "$BACKEND_LOG" env "TALEVYR_SERVER_PROFILE=$SERVER_PROFILE" "$PYTHON_EXE" -m uvicorn main:app --host 127.0.0.1 --port "$BACKEND_PORT")
FRONTEND_PID=0
BROWSER_URL="http://127.0.0.1:$BACKEND_PORT/play"
if [[ "$SURFACE_MODE" == "editor" ]]; then
  if [[ $PREVIEW_BUILD -eq 1 ]]; then
    FRONTEND_PID=$(start_or_describe "Starting frontend on http://127.0.0.1:$FRONTEND_PORT using npm preview" "$CLIENT_DIR" "http://127.0.0.1:$FRONTEND_PORT" 'Frontend' "$FRONTEND_LOG" npm run preview -- --host 127.0.0.1 --port "$FRONTEND_PORT" --strictPort)
  else
    FRONTEND_PID=$(start_or_describe "Starting frontend on http://127.0.0.1:$FRONTEND_PORT using npm dev" "$CLIENT_DIR" "http://127.0.0.1:$FRONTEND_PORT" 'Frontend' "$FRONTEND_LOG" npm run dev -- --host 127.0.0.1 --port "$FRONTEND_PORT" --strictPort)
  fi
  BROWSER_URL="http://127.0.0.1:$FRONTEND_PORT"
fi
if [[ $DRY_RUN -eq 0 ]]; then
  write_state_file "$BACKEND_PID" "$FRONTEND_PID" "$BROWSER_URL"
fi
if [[ $NO_BROWSER -eq 0 ]]; then
  if [[ $DRY_RUN -eq 1 ]]; then
    write_step "[dry-run] Would open browser: $BROWSER_URL"
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$BROWSER_URL" >/dev/null 2>&1 || true
  else
    "$PYTHON_EXE" -m webbrowser "$BROWSER_URL" >/dev/null 2>&1 || true
  fi
fi
write_step 'LangSuite launcher prepared:'
write_step "  Surface  -> $SURFACE_MODE"
write_step "  Backend  -> http://127.0.0.1:$BACKEND_PORT"
if [[ "$SURFACE_MODE" == "editor" ]]; then
  write_step "  Frontend -> http://127.0.0.1:$FRONTEND_PORT"
else
  write_step "  Play mode -> $BROWSER_URL"
  write_step "  Frontend (editor only / unused in jdr mode) -> http://127.0.0.1:$FRONTEND_PORT"
fi
if [[ $DRY_RUN -eq 1 ]]; then
  write_step 'Dry-run mode only validated launch prerequisites and command composition.'
fi
