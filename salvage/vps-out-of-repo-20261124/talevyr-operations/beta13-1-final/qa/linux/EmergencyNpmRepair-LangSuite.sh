#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
CLIENT_DIR="$PROJECT_ROOT/client"
NODE_MODULES_DIR="$CLIENT_DIR/node_modules"
DIST_DIR="$CLIENT_DIR/dist"
TSBUILDINFO_PATH="$CLIENT_DIR/tsconfig.tsbuildinfo"
USER_NPM_DIR="${HOME:-$PROJECT_ROOT}/.npm"
LOG_PATH=""
DRY_RUN=0
WIPE_USER_NPM_STATE=0
SKIP_FRONTEND_BUILD=0
REINSTALL_SYSTEM_NODE_NPM=0
NPM_INSTALL_MAX_ATTEMPTS=${NPM_INSTALL_MAX_ATTEMPTS:-3}
NPM_FETCH_RETRIES=${NPM_FETCH_RETRIES:-5}
NPM_FETCH_RETRY_MINTIMEOUT_MS=${NPM_FETCH_RETRY_MINTIMEOUT_MS:-2000}
NPM_FETCH_RETRY_MAXTIMEOUT_MS=${NPM_FETCH_RETRY_MAXTIMEOUT_MS:-120000}

write_step() {
  printf '%s\n' "$1"
  if [[ -n "$LOG_PATH" ]]; then printf '%s\n' "$1" >> "$LOG_PATH"; fi
}

initialize_log_file() {
  if [[ -z "$LOG_PATH" ]]; then return; fi
  if [[ "$LOG_PATH" != /* ]]; then LOG_PATH="$PROJECT_ROOT/$LOG_PATH"; fi
  mkdir -p "$(dirname "$LOG_PATH")"
  printf 'LangSuite emergency npm repair log %s\n' "$(date -Iseconds)" > "$LOG_PATH"
}

require_path() {
  [[ -e "$1" ]] || { echo "$2 was not found at $1" >&2; exit 1; }
}

require_command() {
  command -v "$1" >/dev/null 2>&1 || { echo "Required command '$1' was not found in PATH." >&2; exit 1; }
}

is_npm_transient_network_error() {
  local haystack="${1:-}"
  [[ "$haystack" == *"ECONNRESET"* ]] || \
  [[ "$haystack" == *"ETIMEDOUT"* ]] || \
  [[ "$haystack" == *"EAI_AGAIN"* ]] || \
  [[ "$haystack" == *"ENOTFOUND"* ]] || \
  [[ "$haystack" == *"ECONNREFUSED"* ]] || \
  [[ "$haystack" == *"socket hang up"* ]] || \
  [[ "$haystack" == *"network request to "*failed* ]]
}

run_npm_dependency_install() {
  local mode="$1"
  if [[ "$mode" == "ci" ]]; then
    npm ci --fetch-retries "$NPM_FETCH_RETRIES" --fetch-retry-mintimeout "$NPM_FETCH_RETRY_MINTIMEOUT_MS" --fetch-retry-maxtimeout "$NPM_FETCH_RETRY_MAXTIMEOUT_MS" --prefer-offline --no-audit --no-fund
  else
    npm install --fetch-retries "$NPM_FETCH_RETRIES" --fetch-retry-mintimeout "$NPM_FETCH_RETRY_MINTIMEOUT_MS" --fetch-retry-maxtimeout "$NPM_FETCH_RETRY_MAXTIMEOUT_MS" --prefer-offline --no-audit --no-fund
  fi
}

install_frontend_dependencies_with_retry() {
  local mode="install"
  if [[ -f "$CLIENT_DIR/package-lock.json" ]]; then
    mode="ci"
  fi
  local attempt=1
  local tmp_log=""
  local status=0
  while (( attempt <= NPM_INSTALL_MAX_ATTEMPTS )); do
    write_step "Running npm $mode (attempt $attempt/$NPM_INSTALL_MAX_ATTEMPTS)..."
    tmp_log=$(mktemp)
    set +e
    if [[ -n "$LOG_PATH" ]]; then
      run_npm_dependency_install "$mode" 2>&1 | tee -a "$LOG_PATH" "$tmp_log"
      status=${PIPESTATUS[0]}
    else
      run_npm_dependency_install "$mode" 2>&1 | tee "$tmp_log"
      status=${PIPESTATUS[0]}
    fi
    set -e
    local captured_output
    captured_output=$(cat "$tmp_log")
    rm -f "$tmp_log"
    if [[ $status -eq 0 ]]; then
      return 0
    fi
    if ! is_npm_transient_network_error "$captured_output"; then
      write_step "npm $mode failed without a transient network signature; not retrying."
      return $status
    fi
    if (( attempt >= NPM_INSTALL_MAX_ATTEMPTS )); then
      write_step "npm $mode failed after retrying transient npm network errors."
      write_step 'Hint: check npm registry/proxy connectivity, then rerun emergency repair. You can also retry with clean user npm state.'
      return $status
    fi
    write_step 'Detected transient npm network failure; verifying npm cache and retrying...'
    npm cache verify >/dev/null 2>&1 || true
    sleep $(( attempt * 2 ))
    attempt=$(( attempt + 1 ))
  done
}

remove_if_exists() {
  local target="$1"
  if [[ ! -e "$target" ]]; then return; fi
  if [[ $DRY_RUN -eq 1 ]]; then
    write_step "[dry-run] Would remove $target"
  else
    rm -rf "$target"
    write_step "Removed $target"
  fi
}

run_or_echo() {
  local label="$1"; shift
  write_step "$label"
  if [[ $DRY_RUN -eq 1 ]]; then
    write_step "[dry-run] Skipped: $label"
    return 0
  fi
  "$@"
}

repair_system_node_npm_with_apt() {
  if [[ $EUID -ne 0 ]]; then
    echo 'System node/npm reinstall requires root.' >&2
    return 1
  fi
  require_command apt-get
  export DEBIAN_FRONTEND=noninteractive
  apt-get update
  apt-get install --reinstall -y nodejs npm
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --wipe-user-npm-state) WIPE_USER_NPM_STATE=1 ;;
    --skip-frontend-build) SKIP_FRONTEND_BUILD=1 ;;
    --reinstall-system-node-npm) REINSTALL_SYSTEM_NODE_NPM=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --log-path) shift; LOG_PATH="${1:-}" ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
  shift
done

initialize_log_file
require_path "$CLIENT_DIR/package.json" 'Frontend package.json'
require_command npm
require_command node

if [[ $EUID -eq 0 ]]; then
  write_step 'Running with root privileges.'
else
  write_step 'Running in user scope only (no root system package changes).'
fi

if [[ $REINSTALL_SYSTEM_NODE_NPM -eq 1 ]]; then
  if [[ $EUID -eq 0 ]]; then
    run_or_echo 'Reinstalling system nodejs/npm packages through apt-get...' repair_system_node_npm_with_apt
  elif [[ $DRY_RUN -eq 1 ]]; then
    write_step '[dry-run] Would reinstall system nodejs/npm packages through apt-get when run as root.'
  else
    echo 'Flag --reinstall-system-node-npm requires root on Linux.' >&2
    exit 1
  fi
fi

stop_args=()
[[ $DRY_RUN -eq 1 ]] && stop_args+=(--dry-run)
"$PROJECT_ROOT/qa/linux/Stop-LangSuite.sh" "${stop_args[@]}" >/dev/null 2>&1 || true

write_step 'Cleaning project-local frontend state...'
remove_if_exists "$NODE_MODULES_DIR"
remove_if_exists "$DIST_DIR"
remove_if_exists "$TSBUILDINFO_PATH"

if [[ $WIPE_USER_NPM_STATE -eq 1 ]]; then
  write_step 'Cleaning user npm cache/log state...'
  remove_if_exists "$USER_NPM_DIR/_cacache"
  remove_if_exists "$USER_NPM_DIR/_logs"
  remove_if_exists "$USER_NPM_DIR/_update-notifier-last-checked"
else
  write_step 'Keeping broader user ~/.npm state; only npm cache clean/verify will run.'
fi

if [[ $DRY_RUN -eq 1 ]]; then
  write_step '[dry-run] Would run: npm cache clean --force'
  write_step '[dry-run] Would run: npm cache verify'
else
  write_step 'Cleaning npm cache...'
  npm cache clean --force || true
  npm cache verify || true
fi

write_step 'Restoring frontend dependencies...'
if [[ $DRY_RUN -eq 1 ]]; then
  write_step '[dry-run] Skipped frontend dependency restore/build commands'
else
  pushd "$CLIENT_DIR" >/dev/null
  install_frontend_dependencies_with_retry
  if [[ $SKIP_FRONTEND_BUILD -eq 0 ]]; then
    npm run build
  fi
  popd >/dev/null
fi

write_step ''
write_step 'LangSuite emergency npm repair complete.'
write_step 'This module repairs project-local frontend state in user mode and can optionally reinstall system node/npm packages when run as root on apt-based Linux.'
if [[ $DRY_RUN -eq 1 ]]; then
  write_step 'Dry-run mode only described the npm repair plan.'
fi
