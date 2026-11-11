# v263 — Launcher root import repair and live table spectator handoff

## Summary

Fixed the Linux launcher failure reported from a real run and corrected the `/table` live handoff so the table appears as the main game surface even before a seat is claimed.

## Changes

- `qa/linux/Launch-LangSuite.sh`
  - backend import preflight now runs from `$PROJECT_ROOT`;
  - avoids `ModuleNotFoundError: No module named 'main'` when launched from `qa/linux`.
- `qa/launcher_core.py`
  - added `launch_headless_help()`;
  - missing Tkinter now prints direct terminal commands instead of a traceback.
- `branch_demo_static/play-assets/table.js`
  - live table renders whenever phase is `in_play`, even without a joined seat;
  - unjoined live visitors get `tabletop-spectator` state;
  - join/details labels are more table-facing.
- `branch_demo_static/play-assets/play.css`
  - live table becomes the dominant surface;
  - side panels move to the right;
  - spectator mode is explicit;
  - transcript/live area gets more space.
- `branch_demo_static/play-assets/play.js`
  - stale `/player` handoff copy corrected to `/table`.

## Validation

- `bash -n qa/linux/Launch-LangSuite.sh`
- `bash -n qa/linux/Install-LangSuite.sh`
- `python -m py_compile qa/launcher_core.py main.py`
- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- `node --check branch_demo_static/play-assets/memory-studio.js`
- targeted pytest including v263 launcher/table repair tests

## Not done

- no Playwright/browser QA;
- no new live-turn streaming branch;
- no new provider feature in this pass.
