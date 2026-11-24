# v182 — intervention uptake, closure, and release discipline pass report

## Summary

This pass makes the hidden GM regie better at recognizing whether a recent intervention line is actually being carried by the table.

v181 already stabilized the distinction between a recent nudge that is still active and one that has dissipated, been contradicted, or been reset by a scene break.
The remaining weakness was that activity alone was not enough.
A line can still be active while players are not really taking it up yet, and it can already be sufficiently carried by the table even though its effect is still technically landing.

v182 adds that missing release discipline.

The runtime can now explain more clearly:

- why it lets players carry a line without repeating it,
- why it leaves partial uptake alone instead of crowding it,
- why it allows at most one light reframe,
- why a line is considered ready to release,
- why a line is still insufficiently taken up,
- and why support may need to be reopened carefully when uptake stayed weak, misdirected, or abandoned.

## What changed

### 1. Explicit intervention-uptake surface

`gmPrepRuntime` now exposes `interventionUptakeState`.

This compact surface tracks how the recent intervention is being received by the table through bounded fields such as:

- `uptakeInferenceMode`
- `uptakeState`
- `closureState`
- `uptakeDirective`
- `playersAlreadyCarryingIt`
- `doNotRestateTakenUpQuestion`
- `partialUptakeKeepSpace`
- `allowSingleReframe`
- `closureLikely`
- `uptakeStillInsufficient`
- `reframeCount`
- `tableResponseShapes`

### 2. Real distinction between effect and uptake

The runtime now treats separately:

- whether the recent nudge is still propagating / landing / dissipated,
- and whether the table has actually taken up the line.

### 3. Light closure and release discipline

v182 adds a compact closure reading through states such as:

- `no_line`
- `open`
- `keep_space`
- `ready_to_release`
- `reframe_window_open`
- `reopen_support`
- `closed_as_overtaken`

This does not create a hidden ticket system.
It simply gives the regie a clearer answer about whether to leave space, release a line, or reopen support.

### 4. One-shot reframe discipline

The runtime now has a bounded intermediate response when uptake is weak or misdirected:

- not endless repetition,
- not immediate abandonment,
- but **at most one** light reframe.

This is tracked through `allowSingleReframe` and `reframeCount`.

### 5. Intervention policy enriched by uptake and closure

`gmPrepRuntime.interventionPolicy` now materially reuses `interventionUptakeState`.

### 6. MJ output contract enriched by uptake state

`gmPrepRuntime.mjOutputContract` now reflects uptake and closure as well.

### 7. Pipeline integration

The hidden GM pipeline now includes intervention uptake in the effective prep chain.

### 8. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes `interventionUptakeRules`.

### 9. Medium-term regie reuse

`gmRegieMemory` now stores compact intervention-uptake summaries.

### 10. GM regie digest visibility

The `/gm-regie` digest now exposes `interventionUptake`.

## Documentation added / updated

Added:

- `docs/jdr_gm_intervention_uptake_closure_and_release_discipline_guide.md`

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
- `tests/test_v182_gm_intervention_uptake_closure_and_release_discipline.py`
- `docs/jdr_gm_intervention_uptake_closure_and_release_discipline_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `v182_intervention_uptake_closure_and_release_discipline_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v182 + neighboring GM-regie tests

Passed:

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

- `38 passed`

## Honest note

This pass still refuses to become a social simulator.

What it adds is smaller and more useful:

- bounded table-uptake reading,
- compact closure/release states,
- a one-shot reframe window,
- cleaner “players already carrying it” recognition,
- and uptake-aware policy / contract restraint.

That is enough to make the regie not only more patient, but also better at **letting go at the right moment**.
