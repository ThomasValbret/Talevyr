# v150 — Packaging hygiene

This pass does not change gameplay or code behavior.
It produces a cleaner distributable bundle from v149 by removing packaging/runtime byproducts that should not be shipped by default.

## Removed from the distributable

- `__pycache__/`
- `.pytest_cache/`
- `*.pyc`
- `*.pyo`
- local database files (`*.db`, `*.db-shm`, `*.db-wal`)
- local auth/runtime state (`_play_admin_auth.json`)
- QA logs (`qa/logs/`)
- `client/tsconfig.tsbuildinfo`
- stray `*.log`
- `.DS_Store`

## Preserved intentionally

- launchers (`LangSuiteLauncher.py`, `LangSuiteLauncher.pyw`, `LangSuiteLauncher.sh`, `LangSuiteLauncher.bat`)
- `main.py`
- full JDR branch code and static assets
- tests
- QA scripts
- docs and guides
- package/build metadata

## Validation executed on the cleaned bundle

- ZIP integrity check
- Python compilation of launchers and key entrypoints
- focused launcher/installer tests

## Scope

This is a packaging cleanup only.
No gameplay/runtime feature was added or removed.
