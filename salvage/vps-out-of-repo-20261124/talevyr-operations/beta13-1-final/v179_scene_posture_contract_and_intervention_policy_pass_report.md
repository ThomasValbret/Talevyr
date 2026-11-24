# v179 — scene posture contract and intervention policy pass report

## Summary

This pass closes the loop opened by the recent GM-regie calibration passes.

The goal was **not** to add a new simulation layer.
The goal was to make the existing calibration actually actionable by the hidden GM.

v179 therefore turns existing backstage signals into a small operational chain:

- scene posture,
- intervention policy,
- MJ output contract,
- over-intervention risk.

The visible game stays the same.
What changes is that the hidden regie can now explain more clearly:

- why it is intervening or not,
- under which posture,
- and why the visible MJ output should stay silent, clarify, compress, pressure, or hand off.

## What changed

### 1. Explicit scene posture

`gmPrepRuntime` now exposes `scenePosture`.

This posture is synthesized from already-existing calibration, including:

- runtime capability,
- table autonomy,
- campaign-versus-scene style hierarchy,
- dominant scenario structure,
- compiled-pattern policy,
- recommendation status,
- clarification cost,
- table information clarity,
- front density.

The resulting stance remains bounded and readable:

- `hold`
- `observe`
- `compress`
- `clarify`
- `pressure`
- `escalate`
- `release`
- `handoff_to_players`

### 2. Explicit intervention policy

`gmPrepRuntime` now exposes `interventionPolicy`.

This converts posture into a small actionable regie decision:

- stay silent,
- compact now,
- clarify,
- inject pressure,
- accelerate,
- hand off to players,
- recenter,
- fall back to a safer compiled pattern when needed.

This is the point where recommendation status now materially affects behavior instead of remaining descriptive.

### 3. Light MJ output contract derived from posture

`gmPrepRuntime` now exposes `mjOutputContract`.

This keeps the visible MJ answer aligned with the current backstage stance through bounded fields such as:

- density,
- directivity,
- non-intervention right,
- clarification need,
- need for amorce,
- dramatic-step need,
- max sentences,
- named handoff requirement,
- preserve / forbid constraints.

The existing table-output contract is still present, but is now informed by posture-aware calibration.

### 4. Real use of recommendation / costly / non-recommended status

The recommendation status inherited from the previous pass is now used by the intervention layer.

Typical effects include:

- earlier compaction under costly modes,
- safer compiled fallbacks under non-recommended conditions,
- less willingness to over-refine socially dense scenes under weak budget,
- more explicit hold / observe / release decisions when the table is already carrying the scene.

### 5. Small transverse MJ reinforcement

A new soft signal was added:

- `surInterventionRisk`

This is not a hard blocker.
It warns when the projected posture risks overrunning a scene that:

- is already alive,
- structurally needs breathing room,
- or should not yet receive extra visible pressure.

The matching cue card added to the prompt layer is:

- `when = let_breathe`

### 6. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `scenePostureRules`
- `interventionPolicyRules`
- `mjOutputContractRules`
- `surInterventionRiskRules`

The hidden-prep phases now explicitly include posture, intervention, output contract, and over-intervention risk.

### 7. Pipeline integration

The hidden GM pipeline now carries the new surfaces in operational positions.

Important effects:

- `pipeline.compact` now includes scene posture, intervention policy, and over-intervention risk;
- `pipeline.tableOutput` now includes scene posture, intervention policy, MJ output contract, and over-intervention risk;
- visible output shape can now vary more honestly between silent handoff, light clarification, compact recentering, or bounded pressure.

### 8. Medium-term regie reuse

`gmRegieMemory` now stores compact posture / intervention / contract / risk summaries.

This keeps the hidden GM from recomputing the same stance every beat and reinforces the memory-economy design rule.

### 9. GM regie digest visibility

The `/gm-regie` view now exposes compact digest lines for:

- `scenePosture`
- `interventionPolicy`
- `mjOutputContract`
- `surInterventionRisk`

This keeps the new decision layer inspectable without forcing the operator to read the entire prep tree.

## Documentation added / updated

Added:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`

Updated:

- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `v179_scene_posture_contract_and_intervention_policy_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`
- `node --check branch_demo_static/play-assets/table.js`

### Targeted v179 + neighboring GM-regie tests

Passed:

- `tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py`
- `tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py`
- `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
- `tests/test_v176_gm_open_objectives_and_net_yield.py`
- `tests/test_v175_gm_useful_information_delta_and_support_fronts.py`
- `tests/test_v174_gm_multifront_continuity_and_soft_output.py`

Result:

- `24 passed`

## Honest note

This pass still does **not** try to solve all GM behavior with one new layer.
It stays deliberately small.

What it now does well is make the existing calibration operational:

- the runtime can state a posture,
- derive a policy,
- derive a bounded output contract,
- and warn when the scene should be left alone.

That is a genuine improvement in decision quality without creating a second hidden engine.
