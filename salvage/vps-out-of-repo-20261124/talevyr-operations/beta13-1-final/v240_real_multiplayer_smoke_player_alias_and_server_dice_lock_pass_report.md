# v240 — real multiplayer smoke, player alias, and server-side dice lock pass report

## Summary

This pass moves from the previous table-first correction toward a real multiplayer smoke path.

It keeps the AI cockpit frozen and secondary, while making the player/table path more concrete:

- `/player` now aliases the player table client,
- host summaries expose player/table URLs from backend `tablePortalAccess`,
- lobby join returns a deterministic seat id instead of rediscovering the player by display name,
- direct player links can auto-join for QA/demo use,
- backend free-roll sharing is blocked during consequence-roll windows,
- and a small stdlib HTTP smoke client exercises the real multiplayer path.

## Files changed

- `main.py`
- `branch_demo/engine.py`
- `branch_demo_static/table.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/table.js`
- `qa/jdr_multiplayer_smoke_client.py`
- `tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py`
- `docs/jdr_real_multiplayer_smoke_player_alias_and_server_dice_lock_guide.md`
- `docs/jdr_lab_notebook.md`
- `v240_real_multiplayer_smoke_player_alias_and_server_dice_lock_pass_report.md`

## What changed

### 1. `/player` alias

The same player table client is now served from `/player` as well as `/table`.

This is not a separate mode. It is a clearer multiplayer player entrypoint.

### 2. Backend portal access

`tablePortalAccess` now includes:

- `playerUrl`
- `playerUrlWithCode`
- `tableUrl`
- `tableUrlWithCode`

The bootstrap and session bundles expose this access object.

### 3. Host summary link

The host summary in `/play` now shows a clickable player client link when available.

### 4. Join recovery and duplicate-name discipline

`join_lobby_player` now generates the seat id before joining and returns it directly.

It no longer searches claims by display name.

### 5. Direct auto-join links

The player client accepts:

- `seatName` / `name`,
- `actorId`,
- `seatId`,
- `autoJoin=1`.

This makes local QA and simple demos easier.

### 6. Server-side dice lock

`share_table_free_roll` now rejects ordinary free-roll sharing while a public consequence roll is pending.

Requested-roll frontend candidates are still allowed so the real requested roll path remains smooth.

### 7. Multiplayer smoke client

Added `qa/jdr_multiplayer_smoke_client.py`.

It is a pure stdlib HTTP probe that can bootstrap or use an existing session, join two seats, create an open public roll request, verify both players see it, resolve it as first responder, and verify the request clears.

## Validation

Passed in this container:

- `node --check branch_demo_static/play-assets/table.js`
- `node --check branch_demo_static/play-assets/play.js`
- `/usr/bin/python3 -m py_compile qa/jdr_multiplayer_smoke_client.py tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py`
- `/usr/bin/python3 -m py_compile branch_demo/engine.py main.py branch_demo/router.py`
- manual execution of all v240 test functions with `/usr/bin/python3`

Not run here:

- full `pytest` suite,
- backend boot,
- browser/manual QA,
- real smoke client against a live backend.

Reason: this container does not provide a clean project runtime with all server dependencies. The smoke client is included so the next local run can verify the real HTTP path.

## Honest boundary

This pass improves the real multiplayer entry path and adds a runnable smoke client, but it does not prove browser multiplayer end-to-end inside this container.

## Next weakness

The next useful pass is to actually run the v240 smoke client against a live backend, then fix any runtime failures it exposes in the action/roll/resolution/history/table sync seam.
