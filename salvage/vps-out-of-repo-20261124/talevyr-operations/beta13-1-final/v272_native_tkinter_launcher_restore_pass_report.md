# v272 — Native Tkinter launcher restored as explicit primary path

## Trigger

The user asked to restore the graphical Tkinter launcher after the recent launch/QA passes. The launcher still existed in v271, but its product signal had become ambiguous because of the browser-manager fallback added for Python builds without `_tkinter`.

## Changes

- Kept `./LangSuiteLauncher.sh` as the default native graphical launcher.
- Added explicit native-manager aliases:
  - `./LangSuiteLauncher.sh --gui`
  - `./LangSuiteLauncher.sh --manager`
  - `./LangSuiteLauncher.sh --tkinter`
- Kept direct JDR terminal launch as an explicit escape hatch:
  - `./LangSuiteLauncher.sh --jdr`
  - `./LangSuiteLauncher.sh --terminal`
  - `./LangSuiteLauncher.sh --launch`
- Kept browser manager as fallback/explicit rescue path only:
  - `./LangSuiteLauncher.sh --browser-manager`
- Renamed the manager window/header/status to make the native Tkinter identity visible.
- Added preflight truth line: `Tkinter importable by current Python: True/False`.
- Updated Windows batch wrappers so arguments are not dropped when opening the `.pyw` manager.
- Added v272 guide and structural tests.

## Files touched

- `LangSuiteLauncher.sh`
- `LangSuiteLauncher.bat`
- `qa/windows/manager.bat`
- `qa/launcher_core.py`
- `qa/linux/README.md`
- `docs/jdr_native_tkinter_launcher_restore_guide.md`
- `docs/jdr_lab_notebook.md`
- `tests/test_v272_native_tkinter_launcher_restore.py`

## Validation

- `py_compile` of launcher core, browser launcher, root entrypoint, backend entrypoint and engine: OK.
- Targeted launcher tests v263-v266 + v272: `20 passed`.
- Focused recent v268-v272 tests: `12 passed`.
- Full `pytest -q` was attempted but collection stops on legacy tests requiring missing optional dependency `langchain_core`; this is an environment/dependency gap, not a v272 launcher regression.

## Boundary

This pass does not change game runtime behavior, provider routing, lobby flow, turn streaming, or the v271 QA corridor.
