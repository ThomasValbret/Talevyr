# v178 — GM table style hierarchy, scenario-linked compiled patterns, and non-recommended thresholds report

## Summary

This pass reinforces the **tenue-de-route** layer added in v177.

The goal was not to invent a new game mode.
The goal was to keep the same paper-first assisted JDR playable while making hidden GM regie more explicit about:

- campaign-level table style,
- scene-level effective posture,
- live scenario structure,
- and the point where a mode becomes costly or honestly non-recommended.

## What changed

### 1. Table style hierarchy

`gmPrepRuntime` and `gmRegieMemory` now expose a bounded `tableStyleHierarchy`.

It distinguishes:

- campaign style baseline,
- effective scene style,
- style drift,
- key style axes used by regie.

This does not change the game.
It changes how the hidden GM calibrates posture for the current scene.

### 2. Scenario structure profile

The runtime now exposes a `scenarioStructureProfile`.

It identifies the dominant scenario form currently in play, such as:

- entry,
- pressure,
- clarification,
- light inquiry,
- pivot,
- survival,
- conflict,
- player breathing room.

This helps compiled support stay anchored in scenario logic.

### 3. Scenario-linked compiled patterns

`compiledPatternPolicy` now links compatible patterns not only to runtime budget, but also to:

- the dominant scenario structure,
- the current campaign style baseline.

The runtime can therefore say not only *which pattern is cheap enough*, but also *which pattern fits the actual scene shape*.

### 4. Honest non-recommended thresholds

The runtime now exposes `nonRecommendedModeThresholds`.

It states whether the current mode is:

- `recommended`,
- `costly`,
- or `non_recommended`.

This depends on a combination of:

- cognitive budget,
- table style,
- scenario structure,
- front density,
- social density.

The design intent is not to forbid abruptly.
It is to state a truthful threshold before the regie overpromises.

### 5. Graceful degradation now carries recommendation status

`gracefulDegradationPolicy` now also exposes the recommendation status coming from the threshold layer.

This keeps degradation and honesty aligned:
when the system says a mode is costly or non-recommended, the simplification posture becomes explicit.

### 6. Small transverse MJ reinforcement

A new cue card was added:

- `when = style_shift`

This reminds the hidden GM that a local scene may require a posture shift without implying a new game or a new rules regime.

### 7. Bootstrap request now carries the new calibration hints

The play bootstrap request now explicitly accepts and forwards:

- `runtimeCapabilityHint`
- `tableAutonomyHint`
- `tableStyleMode`

This keeps the new hierarchy and threshold layer controllable from the existing bootstrap API instead of relying only on scenario defaults.

### 8. Digest and regie visibility

The GM regie digest now includes compact strings for:

- `styleHierarchy`
- `scenarioStructure`
- `recommendation`

This keeps backstage calibration visible without forcing the model to reconstruct it from raw state.

## Documentation added / updated

Added:

- `docs/jdr_gm_table_style_hierarchy_scenario_patterns_and_non_recommended_thresholds_guide.md`

Updated:

- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `branch_demo/router.py`
- `tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py`
- `docs/jdr_gm_table_style_hierarchy_scenario_patterns_and_non_recommended_thresholds_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`
- `node --check branch_demo_static/play-assets/table.js`

### Targeted v178 + neighboring regie tests

Passed:

- `tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py`
- `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
- `tests/test_v176_gm_open_objectives_and_net_yield.py`
- `tests/test_v175_gm_useful_information_delta_and_support_fronts.py`
- `tests/test_v174_gm_multifront_continuity_and_soft_output.py`

### Wider non-regression subset

Passed:

- `tests/test_v170_gm_amorce_portfolio_and_load_contract.py`
- `tests/test_v168_gm_regie_medium_term_and_continuation.py`
- `tests/test_v160_lightweight_world_memory.py`
- `tests/test_v159_proactive_world_beats.py`

## Honest note

This pass does not pretend that all styles are equally supportable under all budgets.

It makes the system more honest by encoding:

- the difference between campaign style and local scene posture,
- the difference between runtime compatibility and scenario fit,
- and the point where a rich mode becomes only costly or plainly non-recommended.

The result should be a more stable hidden GM posture without creating a second game.
