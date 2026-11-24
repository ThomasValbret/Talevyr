#!/usr/bin/env bash
set -euo pipefail
PROJECT_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
CLIENT_DIR="$PROJECT_ROOT/client"
VENV_DIR="$PROJECT_ROOT/.venv"
PYTHON_EXE="$VENV_DIR/bin/python"
NODE_MODULES_DIR="$CLIENT_DIR/node_modules"
FULL_REQUIREMENTS_PATH="$PROJECT_ROOT/requirements.txt"
JDR_REQUIREMENTS_PATH="$PROJECT_ROOT/requirements-jdr.txt"
REQUIREMENTS_PATH="$JDR_REQUIREMENTS_PATH"
PACKAGE_JSON_PATH="$CLIENT_DIR/package.json"
SHORTCUT_SCRIPT="$PROJECT_ROOT/qa/linux/CreateShortcuts-LangSuite.sh"
DRY_RUN=0
REINSTALL_NODE_MODULES=0
SKIP_FRONTEND_BUILD=0
SKIP_DB_INIT=0
CREATE_DESKTOP_SHORTCUT=0
CREATE_APPLICATIONS_SHORTCUT=0
LOG_PATH=""
SURFACE_MODE="jdr"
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
  printf 'Graphwrite-RPG install log %s\n' "$(date -Iseconds)" > "$LOG_PATH"
}
require_path() {
  [[ -e "$1" ]] || { echo "$2 was not found at $1" >&2; exit 1; }
}
require_command() {
  command -v "$1" >/dev/null 2>&1 || { echo "Required command '$1' was not found in PATH." >&2; exit 1; }
}
invoke_external() {
  local label="$1"; shift
  write_step "$label"
  if [[ $DRY_RUN -eq 1 ]]; then
    write_step "[dry-run] Skipped: $label"
    return
  fi
  "$@"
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
      write_step 'Hint: check npm registry/proxy connectivity, then rerun install. Hard reset with clean npm cache can help if the local cache is corrupted.'
      return $status
    fi
    write_step 'Detected transient npm network failure; verifying npm cache and retrying...'
    npm cache verify >/dev/null 2>&1 || true
    sleep $(( attempt * 2 ))
    attempt=$(( attempt + 1 ))
  done
}
select_python_bin() {
  # Prefer stable Python versions that have been reliable with uvicorn/FastAPI in this project.
  # Homebrew or bleeding-edge python3 may point to 3.13/3.14; use it only when no safer option exists.
  for candidate in python3.12 python3.11 python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
      "$candidate" - <<'PYVERSIONCHECK' >/dev/null 2>&1
import sys
raise SystemExit(0 if sys.version_info >= (3, 11) else 1)
PYVERSIONCHECK
      if [[ $? -eq 0 ]]; then
        printf '%s' "$candidate"
        return 0
      fi
    fi
  done
  return 1
}

selected_python_version() {
  local pybin="$1"
  "$pybin" - <<'PYVERSION'
import sys
print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
PYVERSION
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --reinstall-node-modules) REINSTALL_NODE_MODULES=1 ;;
    --skip-frontend-build) SKIP_FRONTEND_BUILD=1 ;;
    --skip-db-init) SKIP_DB_INIT=1 ;;
    --surface-mode) shift; SURFACE_MODE="${1:-}" ;;
    --create-desktop-shortcut) CREATE_DESKTOP_SHORTCUT=1 ;;
    --create-applications-shortcut|--create-applications-menu-shortcut) CREATE_APPLICATIONS_SHORTCUT=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --log-path) shift; LOG_PATH="${1:-}" ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
  shift
done
initialize_log_file
if [[ "$SURFACE_MODE" == "editor" ]]; then REQUIREMENTS_PATH="$FULL_REQUIREMENTS_PATH"; elif [[ -f "$JDR_REQUIREMENTS_PATH" ]]; then REQUIREMENTS_PATH="$JDR_REQUIREMENTS_PATH"; else REQUIREMENTS_PATH="$FULL_REQUIREMENTS_PATH"; fi
require_path "$REQUIREMENTS_PATH" 'Backend requirements file'
write_step "Dependency profile: $([[ "$SURFACE_MODE" == "jdr" ]] && printf 'JDR minimal' || printf 'Editor/full') · $(basename "$REQUIREMENTS_PATH")"
if [[ "$SURFACE_MODE" != "jdr" && "$SURFACE_MODE" != "editor" ]]; then
  echo "Unknown surface mode '$SURFACE_MODE'. Expected 'jdr' or 'editor'." >&2
  exit 1
fi
if [[ "$SURFACE_MODE" == "editor" ]]; then
  require_path "$PACKAGE_JSON_PATH" 'Frontend package.json'
  require_command npm
fi
PYBIN=$(select_python_bin) || { echo "Python 3.11+ was not found. Install Python 3.12/3.11 if possible, or ensure python3 is in PATH." >&2; exit 1; }
PYBIN_VERSION=$(selected_python_version "$PYBIN")
write_step "Using Python: $PYBIN ($PYBIN_VERSION)"
if [[ "$PYBIN_VERSION" =~ ^3\.(13|14)\. ]]; then
  write_step "Warning: Python $PYBIN_VERSION is newer than the project-tested line. Prefer python3.12 if available."
fi

require_venv_support() {
  if [[ $DRY_RUN -eq 1 ]]; then
    if ! "$PYBIN" -m venv --help >/dev/null 2>&1; then
      write_step "[dry-run] Python venv support is unavailable via $PYBIN; on Debian/Ubuntu install python3-venv before a real install."
    fi
    return
  fi
  if ! "$PYBIN" -m venv --help >/dev/null 2>&1; then
    echo "Python virtual environment support is unavailable via $PYBIN. On Debian/Ubuntu install python3-venv before running the installer." >&2
    exit 1
  fi
}

ensure_virtualenv() {
  if [[ $DRY_RUN -eq 1 ]]; then
    if [[ ! -d "$VENV_DIR" ]]; then
      write_step "[dry-run] Would create Python virtual environment in $VENV_DIR"
    elif [[ ! -x "$PYTHON_EXE" ]]; then
      write_step "[dry-run] Would recreate incomplete Python virtual environment in $VENV_DIR"
    else
      write_step '[dry-run] Verified Python virtual environment shape.'
    fi
    return
  fi
  recreate=0
  if [[ ! -d "$VENV_DIR" ]]; then
    recreate=1
  elif [[ ! -x "$PYTHON_EXE" ]]; then
    write_step "Existing virtual environment is incomplete (missing python executable); recreating $VENV_DIR"
    rm -rf "$VENV_DIR"
    recreate=1
  elif ! "$PYTHON_EXE" -m pip --version >/dev/null 2>&1; then
    write_step "Existing virtual environment is incomplete (pip unavailable); recreating $VENV_DIR"
    rm -rf "$VENV_DIR"
    recreate=1
  else
    local venv_version
    venv_version=$(selected_python_version "$PYTHON_EXE" 2>/dev/null || printf 'unknown')
    if [[ "$venv_version" =~ ^3\.(13|14)\. && ! "$PYBIN_VERSION" =~ ^3\.(13|14)\. ]]; then
      write_step "Existing virtual environment uses Python $venv_version; recreating with $PYBIN_VERSION for launcher stability."
      rm -rf "$VENV_DIR"
      recreate=1
    fi
  fi
  if [[ $recreate -eq 1 ]]; then
    invoke_external "Creating Python virtual environment in $VENV_DIR" "$PYBIN" -m venv "$VENV_DIR"
  fi
}
require_venv_support
ensure_virtualenv
if [[ $DRY_RUN -eq 0 ]]; then require_path "$PYTHON_EXE" 'Virtual environment python'; fi
invoke_external 'Installing backend dependencies...' "$PYTHON_EXE" -m pip install --upgrade pip
invoke_external 'Installing backend requirements...' "$PYTHON_EXE" -m pip install -r "$REQUIREMENTS_PATH"
if [[ "$SURFACE_MODE" == "editor" ]]; then
  if [[ $REINSTALL_NODE_MODULES -eq 1 && -d "$NODE_MODULES_DIR" ]]; then
    invoke_external 'Removing existing node_modules before reinstall...' rm -rf "$NODE_MODULES_DIR"
  fi
  write_step 'Installing frontend dependencies for editor mode...'
  if [[ $DRY_RUN -eq 1 ]]; then
    write_step '[dry-run] Skipped frontend install/build commands'
  else
    pushd "$CLIENT_DIR" >/dev/null
    install_frontend_dependencies_with_retry
    if [[ $SKIP_FRONTEND_BUILD -eq 0 ]]; then npm run build; fi
    popd >/dev/null
  fi
else
  write_step 'JDR install mode: skipping frontend npm dependencies and Vite build. /play, /player and /table are served by the backend static shell.'
fi
write_step 'Running Graphwrite-RPG provider configuration doctor (non-fatal)...'
if [[ $DRY_RUN -eq 1 ]]; then
  write_step '[dry-run] Would validate provider contracts and configured credential environment names.'
else
  doctor_flags=(--no-network)
  if [[ "${GRAPHWRITE_PROVIDER_PROBE:-0}" == "1" ]]; then doctor_flags=(); fi
  "$PYTHON_EXE" "$PROJECT_ROOT/qa/provider_doctor.py" "${doctor_flags[@]}" || write_step 'Provider Doctor reported a configuration issue; install continues because providers can be configured later.'
fi
if [[ $SKIP_DB_INIT -eq 0 ]]; then
  invoke_external 'Initializing local database state...' bash -lc "cd '$PROJECT_ROOT' && '$PYTHON_EXE' -c \"import db; print('Graphwrite-RPG DB initialized')\""
fi
if [[ $CREATE_DESKTOP_SHORTCUT -eq 1 || $CREATE_APPLICATIONS_SHORTCUT -eq 1 ]]; then
  extra=()
  [[ $CREATE_DESKTOP_SHORTCUT -eq 1 ]] && extra+=(--desktop)
  [[ $CREATE_APPLICATIONS_SHORTCUT -eq 1 ]] && extra+=(--applications-menu)
  [[ $DRY_RUN -eq 1 ]] && extra+=(--dry-run)
  invoke_external 'Creating optional Linux shortcuts...' "$SHORTCUT_SCRIPT" "${extra[@]}"
fi
write_step ''
write_step 'Graphwrite-RPG install complete.'
write_step "Launcher: $PROJECT_ROOT/GraphwriteRPGLauncher.py"
write_step "Manager core: $PROJECT_ROOT/qa/launcher_core.py"
if [[ $DRY_RUN -eq 1 ]]; then
  write_step 'Dry-run mode only validated paths, prerequisites, and intended commands.'
fi
