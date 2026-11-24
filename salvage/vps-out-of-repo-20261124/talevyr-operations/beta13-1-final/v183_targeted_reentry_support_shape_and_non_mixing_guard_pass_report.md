# v183 — targeted re-entry, support-shape discipline, and non-mixing guard pass report

## Summary

This pass makes hidden GM regie more precise when a re-entry becomes legitimate.

v182 already made the runtime better at recognizing whether a recent line was:

- still active,
- taken up,
- partially taken up,
- misdirected,
- abandoned,
- or overtaken.

The remaining weakness was that legitimacy to re-enter did not yet imply a disciplined **shape** of re-entry.
The runtime could still know that it may intervene again, while remaining too vague about whether it should:

- lightly reanchor,
- compact briefly then return the floor,
- relay a handoff,
- do nothing because pressure is already sufficient,
- or re-enter more firmly.

v183 adds that missing targeted re-entry discipline.

## What changed

### 1. Explicit intervention-support-shape surface

`gmPrepRuntime` now exposes `interventionSupportShape`.

This compact surface separates:

- `reentryReason`
- and `supportShape`

and carries fields such as:

- `reentryLegitimate`
- `preferredSupportShape`
- `supportDirective`
- `reentryShouldStaySinglePurpose`
- `doNotMixClarifyAndPressure`
- `lightReanchorPreferred`
- `compactThenReturnFloor`
- `handoffRelayPreferred`
- `pressureAlreadySufficient`
- `supportWouldBeExcessive`
- `freshMoveOnlyIfLineTrulySpent`
- `doNotResurrectOvertakenLine`
- `returnFloorAfterSupport`
- `avoidSupportShapes`

### 2. Real distinction between reason and gesture

The runtime now treats separately:

- why the line is not yet properly carried,
- and which single minimal support form is appropriate now.

### 3. Small non-mixing guard

The runtime now explicitly discourages mixed regie gestures such as:

- clarify + pressure,
- compact + hold the floor,
- handoff + retake the scene,
- or reopening a line while injecting unrelated extra dramatic load.

### 4. Light reanchor as its own operational case

v183 adds a clean intermediate support form:

- not full silence,
- not a new pressure push,
- not a full reclaiming move,
- but a bounded **light reanchor**.

### 5. Compact then return floor discipline

Compaction-oriented re-entry can now be selected explicitly as:

- `compact_then_return_floor`

rather than as an ambiguous “reframe” that might also overtake the scene.

### 6. Policy enriched by support shape

`gmPrepRuntime.interventionPolicy` now materially reuses `interventionSupportShape`.

### 7. MJ output contract enriched by support shape

`gmPrepRuntime.mjOutputContract` now reflects:

- `supportShape`
- `supportDirective`
- `reentryReason`
- and the non-mixing guard.

### 8. Pipeline integration

The hidden GM pipeline now includes support-shape discipline in:

- `pipeline.compact`
- `pipeline.tableOutput`
- `pipeline.tableOutput.contract`
- `/gm-regie` digest

### 9. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `interventionSupportShapeRules`

and the hidden prep prompt now explicitly mentions:

- the difference between re-entry reason and support shape,
- the bounded support families,
- and the rule against mixing multiple regie functions in one gesture.

### 10. Medium-term regie reuse

`gmRegieMemory` now stores compact intervention-support-shape summaries.

## Documentation added / updated

Added:

- `docs/jdr_gm_targeted_reentry_support_shape_and_non_mixing_guard_guide.md`

Updated:

- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v183_gm_targeted_reentry_support_shape_and_non_mixing_guard.py`
- `docs/jdr_gm_targeted_reentry_support_shape_and_non_mixing_guard_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `v183_targeted_reentry_support_shape_and_non_mixing_guard_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v183 + neighboring GM-regie tests

Passed:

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

- `42 passed`

## Honest note

This pass still refuses to become a strategy planner for the GM.

What it adds is smaller and more useful:

- a bounded support-shape surface,
- a clean distinction between diagnosis and gesture,
- a real light-reanchor case,
- a compact-then-return-floor case,
- a no-mixing guard,
- and a clearer refusal to resurrect overtaken lines.

That is enough to make re-entry more disciplined without inflating the architecture.
