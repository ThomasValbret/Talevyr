# v263 — Launcher root import repair and live table spectator-first handoff

## Purpose

This pass fixes two regressions observed on a real Linux run:

1. `qa/linux/Launch-LangSuite.sh` was executed from `qa/linux` and the preflight `import main` happened from the wrong current working directory.
2. After handoff, `/table` could still look like a small player/GM vignette because the live table was hidden unless a player seat had already been claimed.

The JDR branch remains backend-only by default. It must not need npm/Vite unless the explicit editor surface is selected.

## Linux launcher fix

The backend import check now runs from the project root:

```bash
(cd "$PROJECT_ROOT" && "$PYTHON_EXE" -c "import main; print('backend import ok')")
```

This matches the actual uvicorn start command, which already runs with `$PROJECT_ROOT` as working directory.

## Tkinter fallback

If `python3 LangSuiteLauncher.py` is run with a Python build missing `_tkinter`, the launcher no longer emits an opaque traceback. It prints direct terminal commands instead:

```bash
bash qa/linux/Install-LangSuite.sh --surface-mode jdr
bash qa/linux/Launch-LangSuite.sh --surface-mode jdr
bash qa/linux/Stop-LangSuite.sh
```

The GUI remains available when Python has Tkinter.

## Table handoff fix

When the session phase is `in_play`, `/table` now renders the live table even if the visitor has not claimed a seat. In that case the user is treated as spectator/read-only until they open the join panel and take a seat.

The live table is now the dominant surface:

- main play area on the left;
- join/status/regie side panels on the right;
- larger live table height;
- transcript with more vertical room.

## Current limitation

This pass does not add browser Playwright proof. It is a structural and runtime-launch repair plus table layout correction.
