# v192 — session restart, minimal resume, and light recap contract pass report

## Summary

This pass adds the missing macro layer after v191.

v191 made hidden GM regie better at ending things honestly:

- scene close,
- session soft close,
- adventure close,
- minimal aftermath.

The remaining weakness was reopening.
A branch that can stop a session cleanly still needs a bounded way to start the next one again **without**:

- replaying the whole previous session,
- inventing a fake heavy recap,
- or pretending a closed adventure was only paused.

v192 adds that bounded restart contract.

## What changed

### 1. Explicit restart surface

`gmPrepRuntime` now exposes `sessionRestartContract`.

This compact surface distinguishes:

- `none`
- `resume_from_stop_point`
- `resume_with_light_recap`
- `fresh_start_after_adventure_close`
- `fresh_scene_reset`

### 2. Real distinction between closure and reopening

The runtime now treats separately:

- why the previous session could stop,
- and how the next one should reopen.

### 3. Restart cues threaded through policy and contract

`interventionPolicy` and `mjOutputContract` now expose restart fields such as:

- `resumeHandleHint`
- `resumeHandleSource`
- `recapMustStayLight`
- `restartFromStopPoint`
- `restartOverridesFreshPressure`
- `doNotReplayWholeSession`
- `doNotReinventState`
- `doNotPretendAdventureStillOpen`

### 4. Light recap can soften an early pressure spike

When the restart picture is still slightly blurred, v192 allows a one-light-anchor restart instead of jumping straight into fresh pressure.

### 5. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `sessionRestartRules`

and the hidden prep prompt explicitly mentions:

- direct resume from stop point,
- one light recap anchor,
- and refusal to replay a whole previous session.

### 6. Manifest and digest exposure

The generation manifest now includes the new runtime mechanism and document reference.
The regie digest now also exposes a compact restart summary.

## Points deliberately touched

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`
- `docs/jdr_gm_session_restart_minimal_resume_and_light_recap_contract_guide.md`
- `docs/jdr_lab_notebook.md`
- `v192_session_restart_minimal_resume_and_light_recap_contract_pass_report.md`

## Points deliberately *not* rebalanced

Not reopened in this pass:

- posture
- continuity / hysteresis
- effect persistence
- uptake / closure
- support shape
- line arbitration
- primary-line lifecycle
- successor birth
- successor stabilization
- successor normalization
- residual memory
- residual decay
- macro closure criteria from v191

v192 consumes those outputs.
It does not retune their equilibrium.

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`

### Targeted v192 test

Passed:

- `tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`

Result:

- `4 passed`

### Neighboring GM-regie blocks

Passed:

- `tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`
- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
- `tests/test_v190_gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge.py`
- `tests/test_v189_gm_successor_residual_memory_minimal_recall_and_no_double_status_guard.py`
- `tests/test_v188_gm_successor_line_normalization_protection_decay_and_clean_merge.py`

Result:

- `17 passed`

Passed:

- `tests/test_v187_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard.py`
- `tests/test_v186_gm_successor_line_birth_inheritance_and_minimal_succession_guard.py`
- `tests/test_v185_gm_primary_line_lifecycle_spend_retirement_and_successor_gate.py`
- `tests/test_v184_gm_line_arbitration_primary_line_and_dormant_guard.py`
- `tests/test_v183_gm_targeted_reentry_support_shape_and_non_mixing_guard.py`
- `tests/test_v182_gm_intervention_uptake_closure_and_release_discipline.py`
- `tests/test_v181_gm_intervention_effect_persistence_active_nudge_and_decay_discipline.py`

Result:

- `27 passed`

Passed:

- `tests/test_v180_gm_posture_continuity_hysteresis_and_scene_transition_discipline.py`
- `tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py`
- `tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py`
- `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
- `tests/test_v176_gm_open_objectives_and_net_yield.py`
- `tests/test_v175_gm_useful_information_delta_and_support_fronts.py`
- `tests/test_v174_gm_multifront_continuity_and_soft_output.py`

Result:

- `29 passed`

### Total validated

- `60 passed`

## Honest note

This pass still refuses to become:

- a recap generator,
- a campaign planner,
- or a “previously on” subsystem.

What it adds is smaller and more useful:

- a bounded restart surface,
- a direct-resume vs light-recap distinction,
- restart-facing contract cues,
- and a real refusal to fake a resume after `adventure_close`.

That is enough to make reopening cleaner without inflating the architecture.
