#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PY="$ROOT_DIR/.venv/bin/python"
if [[ ! -x "$PY" ]]; then PY=$(command -v python3 || command -v python); fi

if [[ "${1:-}" == "--jdr" || "${1:-}" == "--terminal" || "${1:-}" == "--launch" ]]; then
  shift
  exec bash "$ROOT_DIR/qa/linux/Launch-GraphwriteRPG.sh" --surface-mode jdr "$@"
fi
if [[ "${1:-}" == "--gui" || "${1:-}" == "--manager" || "${1:-}" == "--tkinter" ]]; then shift; fi
if [[ "${1:-}" == "--browser-manager" || "${1:-}" == "--web-manager" ]]; then
  shift
  exec "$PY" "$ROOT_DIR/qa/browser_launcher.py" "$@"
fi
exec "$PY" "$ROOT_DIR/GraphwriteRPGLauncher.py" "$@"
