# v146 — player portal live mirror

## Goal

Continue the paper-first declutter by making `/table` useful during active play, without turning it into a second GM console.

The target was:

- keep the join/lobby path light,
- but let the joined player see the live table once the session reaches `in_play`,
- expose only transcript, pending public rolls, and free declaration,
- avoid surfacing regie/debug clutter.

## What changed

### 1. `/table` now has an in-play live mirror section

A new `table-play-section` appears only when:

- a seat is joined,
- and the lobby phase is `in_play`.

It contains:

- a compact live summary,
- the latest visible public roll,
- a bounded transcript,
- pending public roll requests,
- one free declaration textarea.

### 2. The portal now reads real live play data

`table.js` now fetches:

- `GET /api/play/sessions/{sid}/view?...`
- `GET /api/play/sessions/{sid}/sync`

This lets the player portal reuse the already-existing play truth instead of inventing a separate mirror model.

### 3. Pending public rolls are actionable from the portal

If the current seat/actor has a pending public roll request, the portal now shows a button that resolves it through:

- `POST /api/play/sessions/{sid}/roll`

This keeps the player path aligned with the tabletop loop.

### 4. Free declaration is now possible from `/table`

If the joined seat is bound to an actor, the player can send a free declaration directly from the portal through:

- `POST /api/play/sessions/{sid}/action`

If the seat has no actor bound yet, the transcript still works, but declaration stays disabled.

### 5. Live refresh remains bounded

The live mirror refreshes periodically only while the seat is joined and the session is actually `in_play`.

The goal was to avoid adding noisy always-on refresh behavior to the earlier lobby phases.

## Files changed

- `branch_demo_static/table.html`
- `branch_demo_static/play-assets/table.js`
- `branch_demo/generation_manifest.py`
- `docs/jdr_player_portal_live_mirror_guide.md`
- `tests/test_v146_player_portal_live_mirror.py`

## What is now real

The player portal is no longer only a lobby/join page.
Once play begins, it becomes a minimal player-facing mirror of the ongoing session.

The portal now supports the paper-first loop more directly:

- read what is happening,
- see if a roll is waiting,
- roll if asked,
- write a declaration,
- stay out of regie/debug clutter.

## What remains intentionally partial

This pass does **not** claim to provide:

- a full player-side replacement for `/play`,
- private whisper channels,
- rich player-side targeting controls,
- player-side regie widgets,
- a polished voice-input flow.

It is intentionally a **minimal mirror**, not a second cockpit.

## Validation

Executed:

- `python -m py_compile branch_demo/generation_manifest.py`
- `node --check branch_demo_static/play-assets/table.js`
- `pytest -q tests/test_v116_staged_player_lobby_flow.py tests/test_v145_paper_first_player_portal.py tests/test_v146_player_portal_live_mirror.py`

Result:

- **8 tests passed**
- **1 non-blocking warning** (`python_multipart`)
