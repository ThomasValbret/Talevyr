# v266 — Browser manager fallback without Tkinter

## Goal

Restore the graphical console as the default experience even when the active Python cannot import `_tkinter`.

## Implemented

- Added `qa/browser_launcher.py`.
- The browser manager runs on a local stdlib HTTP server.
- It exposes install, launch, stop, hard reset, emergency npm repair and direct `/play` / `/table` links.
- `qa.launcher_core.launch_headless_help()` now opens the browser manager fallback on Linux when Tkinter is unavailable.
- `LangSuiteLauncher.sh` keeps the native graphical manager as default but adds explicit `--browser-manager` / `--web-manager` flags.
- Terminal JDR launch remains available through `--jdr`, `--terminal`, or `--launch`.
- Linux README and guide updated.

## Validation

- Python compile checks passed for the new launcher module.
- Shell syntax checks passed.
- Node static checks passed.
- v266 tests validate:
  - stdlib browser manager contract;
  - Tk fallback wiring;
  - safe command construction;
  - README documentation.

## Limitation

This fallback is a local browser control panel, not a replacement for the full native Tk manager. It deliberately focuses on the JDR backend-only corridor and operational rescue actions.
