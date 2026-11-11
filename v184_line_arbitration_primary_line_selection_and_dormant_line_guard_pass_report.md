# v184 — line arbitration, primary-line selection, and dormant-line guard pass report

## Summary

This pass makes hidden GM regie more precise when several recent lines still coexist in memory.

v183 already made the runtime better at recognizing:

- why a re-entry is or is not legitimate,
- what minimal support shape is allowed now,
- and why mixed gestures should be refused.

The remaining weakness was that a clean re-entry could still land on the wrong recent line.
An older clarification could still float in memory while a newer handoff had become the true line of the beat.
A line could be under-carried without still deserving primary support.
A dormant line could still be revived by inertia.

v184 adds that missing arbitration discipline.

## What changed

### 1. Explicit recent-line arbitration surface

`gmPrepRuntime` now exposes `interventionLineArbitration`.

This compact surface carries:

- `lineArbitrationReason`
- `lineArbitrationDirective`
- `primaryRecentLine`
- `secondaryLines`
- `singleSupportedLine`
- `supportPrimaryLineOnly`
- `deferSecondaryLine`
- `doNotReviveBackgroundLine`
- `dormantLineGuard`
- `secondaryLineWouldBeExcessive`
- `noLineMeritsReentry`

### 2. Real distinction between under-carried and still-primary

The runtime now treats separately:

- a line that was not perfectly carried,
- and a line that is still the line worth supporting now.

### 3. Explicit background-line and dormant-line handling

The runtime can now remember a recent line without letting it keep competing.
It can also mark a line as dormant and refuse to revive it casually.

### 4. Policy enriched by line arbitration

`gmPrepRuntime.interventionPolicy` now materially reuses `interventionLineArbitration`.

### 5. MJ output contract enriched by line arbitration

`gmPrepRuntime.mjOutputContract` now reflects:

- support-one-line-only discipline,
- background-line deferral,
- dormant-line guard,
- and anti-dispersion cues for visible re-entry.

### 6. Pipeline integration

The hidden GM pipeline now includes line arbitration in:

- `pipeline.compact`
- `pipeline.tableOutput`
- `pipeline.tableOutput.contract`
- `/gm-regie` digest

### 7. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `interventionLineArbitrationRules`

and the hidden prep prompt now explicitly mentions:

- support one primary line only,
- leave secondary lines in the background,
- do not revive dormant lines without a present need.

### 8. Medium-term regie reuse

`gmRegieMemory` now stores compact line-arbitration summaries.

## Documentation added / updated

Added:

- `docs/jdr_gm_line_arbitration_primary_line_selection_and_dormant_line_guard_guide.md`
- `docs/jdr_lab_notebook.md`

Updated:

- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v184_gm_line_arbitration_primary_line_and_dormant_guard.py`
- `docs/jdr_gm_line_arbitration_primary_line_selection_and_dormant_line_guard_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_lab_notebook.md`
- `v184_line_arbitration_primary_line_selection_and_dormant_line_guard_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v184 + neighboring GM-regie tests

Passed:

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

- `45 passed`

## Honest note

This pass still refuses to become a planner of scene threads.

What it adds is smaller and more useful:

- a bounded primary-line picture,
- a clear distinction between background and dormant lines,
- a real guard against reviving older lines by inertia,
- and a cleaner rule that one visible re-entry should support one recent line only.

That is enough to make re-entry more accurate without inflating the architecture.
