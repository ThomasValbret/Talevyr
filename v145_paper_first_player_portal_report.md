# v145 — paper-first player portal declutter report

## Goal

Apply the same paper-first declutter doctrine to the `/table` player portal that was already applied to the main `/play` shell.

The player portal should remain a bounded secondary surface:

- join a table,
- see the current lobby phase,
- vote only when voting is actually relevant,
- edit biography and readiness only during the correct phases,
- avoid presenting a control cockpit when the player only needs one useful next step.

## What changed

### 1. Table portal HTML simplified

`branch_demo_static/table.html` now exposes a lighter structure:

- a compact join surface,
- a phase callout,
- a small live state summary,
- a folded join-preferences block,
- a hidden-by-default table-details panel,
- phase-specific vote and bio sections.

The previous always-visible mix of join, vote, bio, readiness and raw status was reduced.

### 2. Join flow folded after connection

Once a seat is joined, the portal now shows a concise connected summary and folds the join details by default.

The player can still reopen them with:

- `Show join details`

This keeps the useful state visible without wasting most of the screen on controls already used.

### 3. Phase-gated controls

`branch_demo_static/play-assets/table.js` now applies explicit phase-gated visibility:

- votes only during `world_vote` or `rules_vote`
- biography / readiness only during `character_build` or `ready_check`
- raw table details only when explicitly reopened

This makes the portal reflect what is actually useful **now** instead of displaying every possible control at once.

### 4. Optional details are repliés by default

The portal now treats:

- preferred actor
- initial biography note
- raw roster / votes / seat details

as secondary affordances rather than primary surface.

### 5. Documentation + manifest

Added:

- `docs/jdr_paper_first_player_portal_guide.md`

Updated:

- `branch_demo/generation_manifest.py`

The docs manifest now exposes:

- `paperFirstPlayerPortalGuide`

### 6. Tests

Added:

- `tests/test_v145_paper_first_player_portal.py`

Validated together with the existing staged lobby test to ensure the declutter did not break the real portal flow.

## Validation executed

Executed:

- `python -m py_compile branch_demo/generation_manifest.py`
- `node --check branch_demo_static/play-assets/table.js`
- `pytest -q tests/test_v116_staged_player_lobby_flow.py tests/test_v145_paper_first_player_portal.py`

Result:

- **5 tests passed**
- **1 non-blocking warning** (`python_multipart`)

## What is now real

After this pass, the `/table` portal:

- hides irrelevant controls by lobby phase,
- folds connection details after join,
- keeps a concise useful-state summary visible,
- stops behaving like a multi-purpose control surface,
- aligns better with the paper-first doctrine already applied to `/play`.

## What remains intentionally partial

This pass does **not** yet turn `/table` into the full active player play surface.

Still deferred:

- a truly minimal in-play player view linked to live declarations and pending roll requests,
- tighter coupling with active table speech / declaration flow,
- advanced private / subgroup player channels,
- richer per-seat status summaries once the internet-facing flow matures.

The point of this pass was narrower: make the existing portal less noisy and more phase-honest.
