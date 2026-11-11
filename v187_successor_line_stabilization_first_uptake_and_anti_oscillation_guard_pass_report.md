# v187 — successor-line stabilization, first uptake, and anti-oscillation guard pass report

## Summary

This pass makes hidden GM regie more precise once a successor line has just been born.

v186 already made the runtime better at recognizing whether a successor line:

- must still stay deferred,
- is merely latent,
- is already borne by the table,
- needs at most one light named relay,
- or should be treated as a fresh line because the scene broke.

The remaining weakness was that the runtime still treated a fresh successor as if birth already meant stability.
The GM could therefore still:

- relay the same fresh successor twice,
- bounce back toward the retired primary line,
- or open a competing successor before the first one stabilized.

v187 adds that missing stabilization discipline.

## What changed

### 1. Explicit successor-stabilization surface

`gmPrepRuntime` now exposes `interventionSuccessorStabilization`.

This compact surface separates:

- how a successor was born,
- and how that fresh successor should now be stabilized.

It carries fields such as:

- `successorStabilizationState`
- `successorStabilizationReason`
- `successorStabilizationDirective`
- `letFreshSuccessorBreathe`
- `letFirstSuccessorUptakeLand`
- `doNotRelayFreshSuccessorTwice`
- `doNotBounceBackToRetiredPrimary`
- `doNotOpenCompetingSuccessor`
- `antiOscillationGuard`
- `successorNowStable`

### 2. Real distinction between fragile successor, first uptake, stable successor, and oscillation risk

The runtime now treats separately:

- a fresh successor that was only just named,
- a successor whose first uptake is underway,
- a successor stable enough to stop special handling,
- and a successor picture that should be frozen against oscillation.

### 3. Small anti-oscillation guard

The runtime now explicitly discourages:

- re-relaying the same fresh successor,
- bouncing back to the retired primary line,
- and opening a competing successor too early.

### 4. Policy enriched by stabilization

`gmPrepRuntime.interventionPolicy` now materially reuses `interventionSuccessorStabilization`.

### 5. MJ output contract enriched by stabilization

`gmPrepRuntime.mjOutputContract` now reflects:

- fragile successor breathing,
- first uptake landing,
- anti-oscillation guards,
- and the stable-successor case.

### 6. Pipeline integration

The hidden GM pipeline now includes stabilization discipline in:

- `pipeline.compact`
- `pipeline.tableOutput`
- `pipeline.tableOutput.contract`
- `/gm-regie` digests

### 7. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `successorLineStabilizationRules`

and the hidden prep prompt now explicitly mentions:

- fresh successor breathing,
- first uptake landing,
- and avoiding oscillation.

### 8. Medium-term regie reuse

`gmRegieMemory` now stores compact successor-stabilization summaries.

## Documentation added / updated

Added:

- `docs/jdr_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard_guide.md`

Updated:

- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_lab_notebook.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v187_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard.py`
- `docs/jdr_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_lab_notebook.md`
- `v187_successor_line_stabilization_first_uptake_and_anti_oscillation_guard_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v187 + neighboring GM-regie tests

Passed:

- `tests/test_v187_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard.py`
- `tests/test_v186_gm_successor_line_birth_inheritance_and_minimal_succession_guard.py`
- `tests/test_v185_gm_primary_line_lifecycle_spend_retirement_and_successor_gate.py`
- `tests/test_v184_gm_line_arbitration_primary_line_and_dormant_guard.py`
- `tests/test_v183_gm_targeted_reentry_support_shape_and_non_mixing_guard.py`
- `tests/test_v182_gm_intervention_uptake_closure_and_release_discipline.py`
- `tests/test_v181_gm_intervention_effect_persistence_active_nudge_and_decay_discipline.py`
- `tests/test_v180_gm_posture_continuity_hysteresis_and_scene_transition_discipline.py`
- `tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py`
- `tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py`
- `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
- `tests/test_v176_gm_open_objectives_and_net_yield.py`
- `tests/test_v175_gm_useful_information_delta_and_support_fronts.py`
- `tests/test_v174_gm_multifront_continuity_and_soft_output.py`

Result:

- `56 passed`

## Honest note

This pass still refuses to become a relay scheduler for the GM.

What it adds is smaller and more useful:

- a bounded stabilization surface,
- a real distinction between fragile successor and first uptake,
- a stable-successor case,
- a true anti-oscillation guard,
- and a clearer refusal to relay the same fresh successor twice or reopen the retired primary line.

That is enough to make successor handling cleaner without inflating the architecture.
