# v241 — player-visible resolution truth and multiplayer smoke extension pass report

## Summary

This pass freezes cockpit growth and strengthens the ordinary multiplayer table after v240.

The goal is not to add another operator surface. The goal is to make the player side understand what happened after a requested MJ/AI roll:

- free dice remain decorative,
- requested dice remain consequence-bearing,
- and the player surface now shows a compact truth card after resolution.

## Files changed

- `branch_demo/engine.py`
- `branch_demo_static/table.html`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`
- `qa/jdr_multiplayer_smoke_client.py`
- `tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py`
- `docs/jdr_player_visible_resolution_truth_and_multiplayer_smoke_extension_guide.md`
- `docs/jdr_lab_notebook.md`
- `v241_player_visible_resolution_truth_and_multiplayer_smoke_extension_pass_report.md`

## What changed

### 1. Backend `tableResolutionTruth`

Added a compact player-facing resolver:

- `_table_resolution_truth(...)`

It summarizes `lastResolution` without becoming a cockpit feature.

It is now exposed in both:

- game view payloads,
- table sync payloads.

### 2. Table sync mutation on roll outcomes

`roll_dice_on_table(...)` now touches table sync when a public visible dice event changes table truth:

- `free_roll_candidate`
- `manual_table_roll`
- `roll_resolution`

This gives multiplayer clients a clearer table mutation after dice events.

### 3. `/table` and `/player` resolution card

Added a small player-facing card:

- `Dernière résolution visible`

It distinguishes decorative/free dice from consequence-bearing requested dice.

### 4. Smoke client strengthened

`qa/jdr_multiplayer_smoke_client.py` now verifies the full visible seam after a requested roll:

- pending request clears for both players,
- dice unlock,
- resolution truth is consequence-bearing,
- sync agrees,
- dice tray references the request,
- history carries the resolved roll.

## Validation

Passed:

- `node --check branch_demo_static/play-assets/table.js`
- `node --check branch_demo_static/play-assets/play.js`
- `/usr/bin/python3 -m py_compile qa/jdr_multiplayer_smoke_client.py tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py branch_demo/engine.py main.py branch_demo/router.py`
- `/usr/bin/python3 qa/jdr_multiplayer_smoke_client.py --help`
- live backend smoke on `127.0.0.1:18473` with `python qa/jdr_multiplayer_smoke_client.py --base http://127.0.0.1:18473`
  - result: `status: ok`, `lastMutation.kind: roll_resolution`, `tableResolutionTruth.consequenceBearing: true`
- `pytest -q tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py`
  - result: `4 passed`
- `pytest -q tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py`
  - result: `9 passed`

Not run here:

- browser manual QA.

## Honest boundary

This pass improves and live-smokes the HTTP path in this container, but it does not prove the real browser rendering.

## Next weakness

The next likely weakness is not cockpit logic.

It is player action declaration after join:

- player sends text,
- runtime decides whether it is speech or action,
- if action requires roll, request appears,
- first relevant player rolls,
- resolution truth/history/tray remain coherent.
