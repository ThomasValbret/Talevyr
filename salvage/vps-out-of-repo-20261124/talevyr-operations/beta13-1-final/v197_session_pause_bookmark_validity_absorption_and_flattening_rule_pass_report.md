# v197 — session pause bookmark validity, absorption, and flattening rule pass report

## Summary

This pass adds a small deterministic layer on top of v196.

v196 already let hidden GM regie:

- save one minimal mid-scene bookmark on table pause,
- resume from that bookmark without replay,
- and refuse fake retrospective closure.

The remaining weakness was that the bookmark could still linger conceptually as a special contract for too long.

v197 fixes that by answering one bounded question:

- is the old bookmark still the right explicit resume anchor,
- should it now be absorbed into ordinary restart state,
- or should it be flattened because a stronger macro restart logic already took over?

## What changed

### 1. New explicit validity surface

`gmPrepRuntime` now exposes `sessionPauseBookmarkValidity`.

Current core fields include:

- `sessionPauseBookmarkValidityState`
- `sessionPauseBookmarkValidityReason`
- `sessionPauseBookmarkValidityDirective`
- `bookmarkStillValidAsResume`
- `absorbBookmarkIntoOrdinaryRestart`
- `flattenOldBookmark`
- `clearBookmarkSpecialHandling`
- `doNotKeepBookmarkSpecialTooLong`

### 2. Deterministic progression instead of fuzzy duration

The pass deliberately avoids a vague “aging” model.
It uses a short deterministic progression instead:

- still valid as direct resume,
- then absorbed,
- otherwise flattened.

### 3. Policy and contract integration

The validity surface is now threaded through:

- `interventionPolicy`
- `mjOutputContract`
- pipeline compact/table-output surfaces
- regie memory
- `/gm-regie` digest
- hidden prep prompt rules

### 4. Anti-noise guards

The pass adds explicit guards against:

- keeping an old bookmark special for too long,
- forcing a bookmark to remain central after closure/carryover logic took over,
- or inventing a mushy middle state.

## Points affected

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v197_gm_session_pause_bookmark_validity_absorption_and_flattening_rule.py`
- `docs/jdr_gm_session_pause_bookmark_validity_absorption_and_flattening_rule_guide.md`
- `docs/jdr_lab_notebook.md`
- `v197_session_pause_bookmark_validity_absorption_and_flattening_rule_pass_report.md`

## Points intentionally left untouched

The pass does **not** rebalance:

- closure logic from v191,
- restart logic from v192,
- carryover gate from v193,
- carryover decay from v194,
- stop authority from v195,
- pause/resume bookmark creation from v196,
- or earlier micro-regie layers.

It only governs how long the **bookmark** remains special.

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v197 test

Passed:

- `tests/test_v197_gm_session_pause_bookmark_validity_absorption_and_flattening_rule.py`

Result:

- `4 passed`

### Pause/restart neighborhood

Passed:

- `tests/test_v195_gm_session_stop_authority_table_pause_and_in_state_save.py`
- `tests/test_v196_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure.py`
- `tests/test_v197_gm_session_pause_bookmark_validity_absorption_and_flattening_rule.py`

Result:

- `12 passed`

### Recent macro chain

Passed:

- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
- `tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`
- `tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py`
- `tests/test_v194_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge.py`
- `tests/test_v195_gm_session_stop_authority_table_pause_and_in_state_save.py`
- `tests/test_v196_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure.py`
- `tests/test_v197_gm_session_pause_bookmark_validity_absorption_and_flattening_rule.py`

Result:

- `29 passed`

## Honest note

This pass stays intentionally narrow.

It does not try to measure actual elapsed time.
It does not create a bookmark journal.
It does not try to infer subtle table drift.

What it adds is smaller and more useful:

- keep the bookmark special only while it still directly reopens the same scene,
- absorb it quickly once it has served,
- or flatten it when a stronger restart logic already took over.

That is enough to solve the lingering-bookmark weakness without creating a new equivalent kind of noise.
