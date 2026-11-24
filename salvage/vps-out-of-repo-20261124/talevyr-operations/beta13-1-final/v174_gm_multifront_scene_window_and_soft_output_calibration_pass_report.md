# v174 — GM multi-front scene-window continuity, payoff-echo damping, and soft output calibration report

## Summary

This pass extends the GM regie layer so scene-window continuity can remember more than one front without flooding the next beat, already-perceived payoffs are damped before they re-enter as fake latent novelty, and visible GM output is calibrated against overload plus the table's actual information state without becoming rigid.

## What changed

### 1. Multi-front continuity memory for scene windows

The hidden GM prep runtime now exposes:
- `gmPrepRuntime.sceneWindowContinuity`
- `gmRegieMemory.sceneWindowContinuity`
- `gmRegieMemory.sceneWindowContinuitySummary`

This layer keeps a dominant front, optional support fronts, recent window keys, and a memory-first carry mode.
The visible output is meant to expose one dominant pressure while support fronts stay backstage unless they change immediate player agency.

### 2. Payoff-echo damping

The seed-selection layer now consults previously perceived payoffs before promoting latent seeds.
New surfaces:
- `gmPrepRuntime.payoffEchoDamping`
- `gmPrepRuntime.pipeline.seed.payoffEchoDamping`
- `gmRegieMemory.payoffEchoDampingSummary`

This avoids replaying a payoff the table already clearly absorbed as if it were still a fresh reveal.

### 3. Soft output calibration

The hidden prep now computes:
- `gmPrepRuntime.tableInfoStatus`
- `gmPrepRuntime.pipeline.tableOutput.outputCalibration`
- `gmRegieMemory.tableInfoStatus`
- `gmRegieMemory.outputCalibration`

The goal is not to rigidify every scene into the same mold.
The goal is to keep output tighter when the table is overloaded or informationally fogged, while allowing a little more air when the table is informed and the scene can breathe.

### 4. Prompt-kit reinforcement

`promptDossier.gmSystemPromptKit` now includes:
- `multiFrontWindowRules`
- `payoffEchoDampingRules`
- `outputCalibrationRules`

`gmHiddenPrepSystemPrompt` was also expanded so hidden prep explicitly references:
- multi-front scene-window continuity,
- damping false payoff returns,
- calibration by real table information state,
- and a contracted but still flexible visible output.

### 5. New GM cue

A new rules cue card is exposed:
- `clarity_pulse`

This cue pushes the GM toward one dominant pressure, one visible consequence, and one playable handle, while keeping support fronts backstage.

## Files changed

### Runtime / integration
- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`

### Tests
- `tests/test_v174_gm_multifront_continuity_and_soft_output.py`

### Documentation
- `docs/jdr_gm_multifront_scene_window_and_soft_output_calibration_guide.md`
- `docs/jdr_gm_scene_window_payoff_memory_and_secondary_filtering_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`

## Validation

### Compilation / syntax
Executed:
- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`
- `node --check branch_demo_static/play-assets/table.js`

Result:
- **OK**

### Targeted validation
Executed:
- `pytest -q tests/test_v174_gm_multifront_continuity_and_soft_output.py tests/test_v173_gm_scene_window_payoff_memory_and_secondary_filtering.py tests/test_v172_gm_memory_economy_and_intervention_prep.py tests/test_v171_gm_front_indexed_amorce_rotation_and_regime_contracts.py`

Result:
- **16 tests passed**
- **1 non-blocking warning** (`python_multipart`)

### Wider neighboring validation
Executed:
- `pytest -q tests/test_v170_gm_amorce_portfolio_and_load_contract.py tests/test_v169_gm_scene_type_reservoir_and_output_contract.py tests/test_v168_gm_regie_medium_term_and_continuation.py tests/test_v166_npc_coalitions_rumors_and_credibility.py tests/test_v160_lightweight_world_memory.py`

Result:
- **21 tests passed**
- **1 non-blocking warning** (`python_multipart`)

### Combined validated subset
- **37 tests passed**
- **1 non-blocking warning** (`python_multipart`)

## Honest note

The base scenario used in the regression tests does not always force a naturally visible multi-front mode by itself.
To keep the pass honest, the v174 test suite therefore validates both:
- API-driven runtime surfaces,
- and a direct helper-level multi-front continuity case.

So the feature is really present and tested, without pretending the default content pack always triggers the most complex case on every seed.
