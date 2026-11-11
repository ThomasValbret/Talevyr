# v177 — GM capability profiles, table-autonomy profiles, compiled patterns, and graceful degradation report

## Summary

This pass adds a **stability / tenue-de-route** layer for the JDR branch.

The goal was not to create multiple games.
The goal was to keep the **same game** playable across different runtime budgets and different table preferences by making hidden GM regie explicitly aware of:

- runtime capability,
- table autonomy,
- compatible compiled scene patterns,
- and graceful degradation policy.

## What changed

### 1. Runtime capability profile

`gmPrepRuntime` and `gmRegieMemory` now expose a bounded `runtimeCapabilityProfile`.

It captures:

- capability tier,
- regie mode,
- prompt-discipline need,
- regie complexity budget,
- social-inference budget,
- compiled-pattern bias,
- max simultaneous scenario threads,
- unsupported lanes.

### 2. Table-autonomy profile

The runtime now keeps a `tableAutonomyProfile`.

It helps distinguish:

- live player-to-player play,
- useful deliberation,
- scenes that can be left alone for another beat,
- scenes that need an external push.

### 3. Compatible compiled-pattern policy

The runtime now exposes a `compiledPatternPolicy`.

This does not change the game rules.
It only chooses which **compiled support patterns** are compatible with the current runtime budget and scene type.

### 4. Graceful degradation policy

The runtime now exposes `gracefulDegradationPolicy`.

This keeps the system honest about what it can support and how it should simplify:

- rich,
- structured,
- sober,
- minimal.

It also introduces an explicit non-intervention decision:

- hold,
- watch,
- nudge,
- intervene.

### 5. GM prompt kit reinforcement

`promptDossier.gmSystemPromptKit` now includes:

- `capabilityCalibrationRules`
- `tableAutonomyRules`
- `compatiblePatternRules`
- `gracefulDegradationRules`

The hidden GM prep prompt now also mentions:

- capability calibration,
- table-autonomy profiling,
- compiled-pattern compatibility,
- graceful degradation,
- and the right to **hold space** when the players are productively carrying the scene.

### 6. New MJ cue

New rules cue card:

- `when = hold_space`

This reminds the GM/regie that non-intervention can be the correct move when the table is already alive.

### 7. Digest / regie exposure

The GM regie digest now includes compact strings for:

- `capability`
- `tableAutonomy`
- `compiledPatterns`
- `degradation`

This keeps the backstage calibration visible without forcing the model to reconstruct it from raw state.

## Documentation added / updated

Added:

- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`

Updated:

- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`
- `node --check branch_demo_static/play-assets/table.js`

### Targeted v177 + neighboring regie tests

Passed:

- `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
- `tests/test_v176_gm_open_objectives_and_net_yield.py`
- `tests/test_v175_gm_useful_information_delta_and_support_fronts.py`
- `tests/test_v174_gm_multifront_continuity_and_soft_output.py`

Result:

- **16 tests passed**
- **1 non-blocking warning** (`python_multipart`)

### Wider non-regression subset

Passed:

- `tests/test_v170_gm_amorce_portfolio_and_load_contract.py`
- `tests/test_v168_gm_regie_medium_term_and_continuation.py`
- `tests/test_v160_lightweight_world_memory.py`
- `tests/test_v159_proactive_world_beats.py`

Result:

- **16 additional tests passed**
- **1 non-blocking warning** (`python_multipart`)

## Honest note

This pass does not claim to make every runtime equally capable.

It makes the system more honest and more stable by explicitly encoding:

- what the runtime can probably sustain,
- when the table should simply be left to play,
- when compiled support is safer than open improvisational branching,
- and how to simplify without silently changing the game.
