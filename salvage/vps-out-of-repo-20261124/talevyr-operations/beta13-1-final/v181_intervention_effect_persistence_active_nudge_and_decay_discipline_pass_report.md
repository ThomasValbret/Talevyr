# v181 — intervention effect persistence, active nudge, and decay discipline pass report

## Summary

This pass makes the hidden GM regie less impatient from one beat to the next.

v180 already stabilized the existing chain through:

- scene-transition discipline,
- posture continuity,
- light hysteresis,
- and posture-jitter control.

The remaining weakness was that a recent intervention could still be doing useful work on the next beat while the regie had no explicit small surface to recognize that.

v181 adds that missing patience layer.

The runtime can now explain more clearly:

- why a recent clarification is still landing,
- why pressure is already in play,
- why a handoff should be left to players for a moment,
- why the same nudge should not be re-stacked yet,
- why an effect has dissipated,
- and why a real scene break resets that effect cleanly.

## What changed

### 1. Explicit intervention-effect surface

`gmPrepRuntime` now exposes `interventionEffectState`.

This compact surface tracks the near afterlife of a recent intervention through bounded fields such as:

- `recentNudgeType`
- `effectInferenceMode`
- `effectState`
- `tableRelay`
- `recentEffectStillRunning`
- `activeNudge`
- `activeNudgeWarning`
- `doNotRestackSameNudge`
- `letQuestionLand`
- `pressureAlreadyInPlay`
- `letHandoffBreathe`
- `effectDirective`

### 2. Real active-nudge discipline, not just a cooldown

The runtime can now distinguish between:

- a recent nudge still propagating,
- a nudge currently landing,
- a dissipated nudge,
- a contradicted/overtaken nudge,
- and a nudge reset by a real scene break.

This lets the regie avoid treating every unresolved intervention as already finished.

### 3. Light relay reading

v181 adds a small relay discipline through `tableRelay` and `relayCount`.

This does not try to read psychology.
It only checks whether the table has started to pick up the recent clarification / handoff / pressure line.

Bounded relay states now include:

- `none`
- `pending`
- `relayed`
- `not_relayed`
- `overtaken`
- `reset`

### 4. Honest simple-versus-rich inference

The effect layer now degrades honestly:

- richer capability can distinguish propagation / landing / contradiction more cleanly,
- lower capability falls back to a simpler prudence rule,
- namely: same recent intervention family + same-scene continuity = do not restack too quickly.

This is exposed through `effectInferenceMode`.

### 5. Intervention policy enriched by effect state

`gmPrepRuntime.interventionPolicy` now materially reuses `interventionEffectState`.

It now carries effect-oriented fields such as:

- `effectState`
- `effectDirective`
- `recentEffectStillRunning`
- `activeNudge`
- `activeNudgeWarning`
- `letQuestionLand`
- `pressureAlreadyInPlay`
- `letHandoffBreathe`

Operational consequences include:

- repeated clarification can collapse back to silence because the question is still landing,
- repeated pressure can be withheld because pressure is already in play,
- repeated compaction can be withheld if the line is still being absorbed,
- handoff continuity can be preserved without reclaiming the floor too early.

### 6. MJ output contract enriched by effect state

`gmPrepRuntime.mjOutputContract` now also reflects effect persistence.

It now carries fields such as:

- `effectState`
- `effectDirective`
- `recentEffectStillRunning`
- `activeNudge`
- `activeNudgeWarning`

And it can now add effect-aware forbids such as:

- `interrupt_a_question_that_is_still_landing`
- `restack_pressure_that_is_already_in_play`
- `reclaim_the_floor_before_players_use_the_handoff`

### 7. Pipeline integration

The hidden GM pipeline now includes intervention-effect persistence in the effective prep chain.

Effect surfaces are now threaded into:

- `pipeline.compact.interventionEffectState`
- `pipeline.tableOutput.interventionEffectState`
- `pipeline.tableOutput.contract.effectState`
- `pipeline.tableOutput.contract.effectDirective`
- `pipeline.tableOutput.contract.activeNudgeWarning`

### 8. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `interventionEffectRules`

The hidden prep system prompt now explicitly mentions:

- propagation,
- landing,
- dissipation,
- contradiction/overtaking,
- reset by real scene break,
- and the rule that lack of immediate resolution is not automatically lack of effect.

### 9. Medium-term regie reuse

`gmRegieMemory` now stores compact intervention-effect summaries.

This keeps the pass aligned with the memory-economy rule:

- reuse recent regie state,
- keep traces short,
- avoid adding a large new subsystem.

### 10. GM regie digest visibility

The `/gm-regie` digest now exposes:

- `interventionEffect`

This keeps the new layer inspectable in production without requiring deep tree reading.

## Documentation added / updated

Added:

- `docs/jdr_gm_intervention_effect_persistence_active_nudge_and_decay_discipline_guide.md`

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
- `tests/test_v181_gm_intervention_effect_persistence_active_nudge_and_decay_discipline.py`
- `docs/jdr_gm_intervention_effect_persistence_active_nudge_and_decay_discipline_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `v181_intervention_effect_persistence_active_nudge_and_decay_discipline_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v181 + neighboring GM-regie tests

Passed:

- `tests/test_v181_gm_intervention_effect_persistence_active_nudge_and_decay_discipline.py`
- `tests/test_v180_gm_posture_continuity_hysteresis_and_scene_transition_discipline.py`
- `tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py`
- `tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py`
- `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
- `tests/test_v176_gm_open_objectives_and_net_yield.py`
- `tests/test_v175_gm_useful_information_delta_and_support_fronts.py`
- `tests/test_v174_gm_multifront_continuity_and_soft_output.py`

Result:

- `34 passed`

## Honest note

This pass still deliberately refuses to become a hidden social simulation.

What it adds is smaller and more useful:

- short-lived intervention-effect persistence,
- active-nudge recognition,
- bounded relay reading,
- honest dissipation,
- clean reset on scene break,
- and effect-aware policy / contract restraint.

That is enough to make the regie more patient and more coherent without inflating the architecture.
