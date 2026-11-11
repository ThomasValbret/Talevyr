#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# Default = graphical manager (native Tkinter). If Tkinter is unavailable for the active Python,
# the Python launcher opens the browser-based local manager fallback.
# Direct terminal JDR launch remains available with --jdr, --terminal or --launch.
# Explicit graphical aliases are accepted to make the intended native manager path obvious.
if [[ "${1:-}" == "--jdr" || "${1:-}" == "--terminal" || "${1:-}" == "--launch" ]]; then
  shift
  exec bash "$ROOT_DIR/qa/linux/Launch-LangSuite.sh" --surface-mode jdr "$@"
fi

if [[ "${1:-}" == "--gui" || "${1:-}" == "--manager" || "${1:-}" == "--tkinter" ]]; then
  shift
fi

if [[ "${1:-}" == "--browser-manager" || "${1:-}" == "--web-manager" ]]; then
  shift
  if command -v python3 >/dev/null 2>&1; then
    exec python3 "$ROOT_DIR/qa/browser_launcher.py" "$@"
  fi
  exec python "$ROOT_DIR/qa/browser_launcher.py" "$@"
fi

if command -v python3 >/dev/null 2>&1; then
  exec python3 "$ROOT_DIR/LangSuiteLauncher.py" "$@"
fi
exec python "$ROOT_DIR/LangSuiteLauncher.py" "$@"
