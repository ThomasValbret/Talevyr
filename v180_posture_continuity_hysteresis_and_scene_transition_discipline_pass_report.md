# v180 — posture continuity, hysteresis, and scene transition discipline pass report

## Summary

This pass makes the hidden GM regie more stable over time.

v179 already turned backstage calibration into an operational chain:

- scene posture,
- intervention policy,
- MJ output contract,
- over-intervention risk.

v180 does **not** add a new simulation layer.
It adds a small temporal discipline so that this chain does not zigzag from beat to beat on local micro-variations.

The runtime can now explain more clearly:

- why the same posture is maintained,
- why a posture is softly relaxed or hardened,
- why the same clarification or pressure should not be repeated yet,
- and why a real scene break does or does not justify a reset.

## What changed

### 1. Explicit scene-transition discipline

`gmPrepRuntime` now exposes `sceneTransitionDiscipline`.

This surface qualifies whether the current situation is best read as:

- `continue_same_scene`
- `soft_shift`
- `structural_pivot`
- `scene_break`
- `handoff_continuation`

It reuses recent regie state instead of inventing a new scene-simulation layer.

### 2. Explicit posture continuity

`gmPrepRuntime` now exposes `scenePostureContinuity`.

This surface describes the temporal evolution of the current posture as one of:

- `maintained`
- `softening`
- `hardening`
- `released`
- `replaced`
- `reinitialized`

This keeps posture history bounded and readable.

### 3. Light hysteresis through repeat guards

The runtime now exposes a small repeat-guard discipline instead of a rigid cooldown system.

Current guards include:

- `allow`
- `avoid_repeat_clarify`
- `avoid_repeat_pressure`
- `avoid_repeat_compaction`
- `preserve_handoff`

This prevents the regie from replaying the same nudge too quickly when recent memory suggests the previous one is still active.

### 4. Temporal stability threaded into intervention policy

`gmPrepRuntime.interventionPolicy` now materially reuses temporal continuity.

It now carries temporal fields such as:

- `transitionKind`
- `continuityState`
- `repeatGuard`
- `recentInterventionStillActive`
- `maintainCurrentLine`
- `continuityDirective`

Operational effects include:

- repeated clarification pressure can collapse back to silence,
- a prior pressure push can block immediate re-pressure,
- handoff continuity can be preserved,
- scene-break logic can allow cleaner reassessment.

### 5. Temporal stability threaded into the MJ output contract

`gmPrepRuntime.mjOutputContract` now reflects not only instantaneous posture, but also temporal stability.

It now carries and/or derives fields such as:

- `transitionKind`
- `continuityState`
- `repeatGuard`
- `stabilityDirective`
- `recentInterventionStillActive`

This helps visible MJ output avoid nervous redundancy.

Typical directives include:

- `continue_soberly`
- `do_not_reclarify_yet`
- `do_not_stack_pressure_yet`
- `do_not_recompact_yet`
- `preserve_handoff`
- `accompany_pivot`
- `accompany_scene_break`
- `tighten_without_zigzag`

### 6. Small transverse MJ reinforcement

A new soft signal was added:

- `postureJitterRisk`

This warns when posture changes risk becoming too reactive or redundant.
It is a cue, not a hard veto.

### 7. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `sceneTransitionDisciplineRules`
- `postureContinuityRules`
- `interventionHysteresisRules`

The hidden prep prompt now explicitly mentions:

- transition discipline,
- continuity,
- hysteresis / light inertia,
- and jitter risk.

### 8. Pipeline integration

The hidden GM pipeline now includes explicit temporal stages:

- `scene_transition_discipline`
- `posture_continuity`
- `light_hysteresis`

And the compact/table-output pipeline layers now carry the new temporal surfaces so they remain inspectable.

### 9. Medium-term regie reuse

`gmRegieMemory` now stores compact summaries for:

- scene transition discipline,
- posture continuity,
- posture jitter risk,
- plus the already-existing posture / policy / contract chain.

This keeps the pass aligned with the memory-economy rule.

### 10. GM regie digest visibility

The `/gm-regie` digest now exposes compact lines for:

- `sceneTransition`
- `postureContinuity`
- `postureJitterRisk`

This keeps the temporal stabilization layer inspectable without requiring full-tree reading.

## Documentation added / updated

Added:

- `docs/jdr_gm_posture_continuity_hysteresis_and_scene_transition_discipline_guide.md`

Updated:

- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v180_gm_posture_continuity_hysteresis_and_scene_transition_discipline.py`
- `docs/jdr_gm_posture_continuity_hysteresis_and_scene_transition_discipline_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `v180_posture_continuity_hysteresis_and_scene_transition_discipline_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v180 + neighboring GM-regie tests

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

## Honest note

This pass still deliberately refuses to become a hidden narrative state machine.

What it adds is smaller and more useful:

- temporal continuity cues,
- bounded repeat guards,
- a distinction between same-scene continuation and real pivots,
- and a more stable visible MJ contract.

That is enough to improve regie tenue without inflating the architecture.
