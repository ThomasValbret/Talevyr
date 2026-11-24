# v239 — table-first multiplayer dice policy and player join recovery pass report

## Summary

This pass freezes cockpit work and recenters the branch on the actual product:

- one paper-first multiplayer JDR experience,
- with AI as MJ, PNJ, and optionally some PJ,
- with `/table` as the normal player surface,
- and with dice that are freely throwable unless a MJ/AI roll request is pending.

The cockpit is not expanded in this pass.

## Product decision applied

There are not two product versions here.

The branch now treats multiplayer as the normal table mode rather than a later alternate edition. The current implementation is still local/dev-first, but the player surface is no longer treated as secondary to cockpit/regie work.

## What changed

### 1. Cockpit freeze discipline

No new cockpit helper, panel, or guidance layer was added.

Existing cockpit code remains present, but this pass does not extend it.

### 2. Player join recovery

The `/table` frontend no longer treats a stale local-storage seat id as proof that the player is joined.

A player is considered joined only if the current lobby actually contains the seat claim.

If the stored seat id is stale, the client clears it and shows the join form again.

### 3. Join-code handoff improvement

The table portal can now accept a prefilled join code from:

- `?joinCode=...`
- or `?code=...`

The backend table access payload also exposes `tableUrlWithCode` for host-side handoff.

The operator lobby summary now prints a player portal URL that can include the join code.

### 4. Table dice policy

The runtime now exposes a compact `tableDicePolicy` in the player view.

It distinguishes:

- `free_rolls_only` — no MJ/AI public roll request is pending; dice are decorative and consequence-free.
- `consequence_pending` — at least one public MJ/AI roll request is pending; free decorative dice are paused, and the requested roll is the consequence-bearing path.

Actor-less public requests are considered table-open: if several players see the request, the first one to answer/roll resolves it.

### 5. Dice color / blocking behavior

On `/table`:

- free dice remain available and visually neutral when no MJ/AI roll request is pending;
- when a public MJ/AI roll request is pending, decorative free dice buttons are disabled;
- the requested roll card is highlighted;
- consequence-bearing dice use a distinct visual class;
- the UI explains that free dice resume after the requested response/roll is handled.

## Files changed

- `branch_demo/engine.py`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v239_table_first_multiplayer_dice_policy_and_join_recovery.py`
- `docs/jdr_table_first_multiplayer_dice_policy_and_join_recovery_guide.md`
- `docs/jdr_lab_notebook.md`
- `v239_table_first_multiplayer_dice_policy_and_join_recovery_pass_report.md`

## Validation

Passed:

- `node --check branch_demo_static/play-assets/table.js`
- `node --check branch_demo_static/play-assets/play.js`
- manual execution of the new static test functions with `/usr/bin/python3`

Not fully reproduced in this environment:

- `pytest`, because `/usr/bin/python3` does not have pytest installed and `/opt/pyvenv/bin/python` hangs in this container.
- `py_compile branch_demo/engine.py`, because the very large `engine.py` compile attempt timed out in this container.
- backend boot and browser/manual QA.

## Honest note

This pass improves player entry and dice semantics, but does not prove full multiplayer runtime play in a browser.

The next pass should validate a live `/table` join and a real request-bound dice flow end to end.
