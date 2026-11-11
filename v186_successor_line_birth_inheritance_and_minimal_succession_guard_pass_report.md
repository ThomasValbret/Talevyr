# v186 — successor-line birth, inheritance, and minimal succession guard pass report

## Summary

This pass makes hidden GM regie more precise once the current primary line is already spent or retired.

v185 already made the runtime better at recognizing whether the current primary line was:

- still alive,
- merely carried by the table,
- already spent,
- retired because overtaken,
- or retired because the scene broke.

The remaining weakness was that the birth of a successor line still stayed implicit.
The runtime could know that the previous primary line should stop competing, while remaining too vague about whether the next line:

- must still wait,
- is only latent,
- is already borne by the table,
- needs at most one light named relay,
- or is not a successor at all because the scene actually reset.

v186 adds that missing bounded succession discipline.

## What changed

### 1. Explicit successor-line succession surface

`gmPrepRuntime` now exposes `interventionLineSuccession`.

This compact surface separates:

- whether a successor may exist now,
- how that successor is born,
- and whether it should inherit the current handle lightly or be treated as a fresh line.

It carries fields such as:

- `successorBirthState`
- `successorBirthReason`
- `successorBirthDirective`
- `successorBirthAllowed`
- `successorMustStayLight`
- `successorShouldInheritCurrentHandle`
- `successorRequiresNamedRelay`
- `doNotForceSuccessorFromRetiredPrimary`
- `sceneBreakStartsFreshLine`

### 2. Real distinction between deferred, latent, table-borne, relayed, and fresh-reset succession

The runtime now treats separately:

- a successor that must still wait,
- a successor that is only latent,
- a successor already carried by the table,
- a successor needing one light relay,
- and a fresh line created by scene break.

### 3. Minimal inheritance discipline

When a successor is legitimate, the runtime now prefers a small inheritance rule:

- keep it light,
- inherit the current handle,
- avoid adding extra pressure,
- return the floor quickly.

### 4. Scene-break reset discipline

v186 explicitly blocks a common false continuity error:

a line born after a real scene break should be treated as a fresh line, not as succession of the previous primary line.

### 5. Policy enriched by successor birth

`gmPrepRuntime.interventionPolicy` now materially reuses `interventionLineSuccession`.

### 6. MJ output contract enriched by successor birth

`gmPrepRuntime.mjOutputContract` now reflects:

- `successorBirthState`
- `successorBirthDirective`
- successor-lightness rules,
- fresh-scene reset rules,
- and anti-forcing / anti-extra-pressure guards.

### 7. Pipeline integration

The hidden GM pipeline now includes succession discipline in:

- `pipeline.compact`
- `pipeline.tableOutput`
- `pipeline.tableOutput.contract`
- `/gm-regie` digest

### 8. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `interventionLineSuccessionRules`

and the hidden prep prompt now explicitly mentions:

- deferred vs latent successor,
- player-borne successor,
- one light named relay,
- and fresh line on scene break.

### 9. Medium-term regie reuse

`gmRegieMemory` now stores compact succession summaries.

## Documentation added / updated

Added:

- `docs/jdr_gm_successor_line_birth_inheritance_and_minimal_succession_guard_guide.md`

Updated:

- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_lab_notebook.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v186_gm_successor_line_birth_inheritance_and_minimal_succession_guard.py`
- `docs/jdr_gm_successor_line_birth_inheritance_and_minimal_succession_guard_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_lab_notebook.md`
- `v186_successor_line_birth_inheritance_and_minimal_succession_guard_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v186 + neighboring GM-regie tests

Passed:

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

- `52 passed`

## Honest note

This pass still refuses to become a thread scheduler for the GM.

What it adds is smaller and more useful:

- a bounded succession surface,
- a real distinction between deferred and latent successor,
- a table-borne successor case,
- a one-light-relay case,
- a fresh-scene-reset case,
- and a clearer refusal to force successor birth or smuggle extra pressure through it.

That is enough to make succession cleaner without inflating the architecture.
