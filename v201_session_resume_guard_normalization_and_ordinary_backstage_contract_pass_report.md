# v201 — session resume-guard normalization and ordinary-backstage contract pass report

## Summary

This pass removes restart-specific guardrails once the resumed scene is truly ordinary again, not just visibly ordinary for a single beat.

v200 already made MJ output stop sounding like restart.
The remaining weakness was backstage inertia:

- restart-only preserves still lingering,
- replay/bookmark forbids still lingering,
- resume-handle guards still lingering,
- and hidden contract space still occupied by a restart corridor that had already done its job.

v201 adds a small normalization layer to clean that up.

## What changed

### 1. New `sessionResumeGuardNormalization` surface

`gmPrepRuntime` now exposes `sessionResumeGuardNormalization`.

Current bounded states:

- `none`
- `keep_restart_guards`
- `normalize_restart_guards`
- `fully_normalized`
- `fresh_scene_reset`

### 2. Backstage normalization instead of counterposed noise

The pass removes restart-only contract pressure when it no longer does real work.
It does **not** replace removed restart guards with a disguised equivalent.

### 3. Memory-aware timing

Normalization now reuses the recent restart corridor from medium-term regie memory.
That avoids cleaning too early on the first “ordinary-looking” beat.

### 4. Policy + contract wiring

The new surface now threads through:

- `interventionPolicy`
- `mjOutputContract`
- `pipeline.compact`
- `pipeline.tableOutput`
- `/gm-regie` digests
- hidden prep prompt rules
- medium-term regie memory

### 5. Contract cleanup

When normalization becomes legitimate, the contract stops carrying restart-only cues such as:

- explicit restart preserves,
- replay / recap guards,
- bookmark-restart guards,
- resume-handle overmarking guards,
- and restart-priority output guards.

The ordinary scene contract remains intact.

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v201_gm_session_resume_guard_normalization_and_ordinary_backstage_contract.py`
- `docs/jdr_gm_session_resume_guard_normalization_and_ordinary_backstage_contract_guide.md`
- `docs/jdr_lab_notebook.md`
- `v201_session_resume_guard_normalization_and_ordinary_backstage_contract_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v201 test

Passed:

- `tests/test_v201_gm_session_resume_guard_normalization_and_ordinary_backstage_contract.py`

Result:

- `4 passed`

### Pause / restart corridor neighbor block

Passed:

- `tests/test_v196_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure.py`
- `tests/test_v197_gm_session_pause_bookmark_validity_absorption_and_flattening_rule.py`
- `tests/test_v198_gm_session_pause_bookmark_handoff_current_handle_takeover_and_no_residue_rule.py`
- `tests/test_v199_gm_session_resume_handle_decay_and_table_reentry_qol.py`
- `tests/test_v200_gm_session_resume_context_fade_and_reentry_regie_quality.py`
- `tests/test_v201_gm_session_resume_guard_normalization_and_ordinary_backstage_contract.py`

Result:

- `24 passed`

### Macro recent chain

Passed:

- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
- `tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`
- `tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py`
- `tests/test_v194_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge.py`
- `tests/test_v195_gm_session_stop_authority_table_pause_and_in_state_save.py`
- `tests/test_v196_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure.py`
- `tests/test_v197_gm_session_pause_bookmark_validity_absorption_and_flattening_rule.py`
- `tests/test_v198_gm_session_pause_bookmark_handoff_current_handle_takeover_and_no_residue_rule.py`
- `tests/test_v199_gm_session_resume_handle_decay_and_table_reentry_qol.py`
- `tests/test_v200_gm_session_resume_context_fade_and_reentry_regie_quality.py`
- `tests/test_v201_gm_session_resume_guard_normalization_and_ordinary_backstage_contract.py`

Result:

- `45 passed`

## Honest note

The subtle point in this pass was timing.

A first version normalized too early, as soon as the scene *looked* fully ordinary.
That broke the intended v200 behavior on the first fully-ordinary-looking beat.

The corrected version now normalizes only once ordinary-scene status is stable enough to justify removing restart-only backstage guards.

That keeps the pass small and prevents it from creating the very kind of counterposed noise it was supposed to eliminate.
