# v172 — GM memory economy, dynamic seeds, and intervention prep windows pass report

## Summary

This pass strengthens the hidden MJ/regie layer so it can anticipate the next beat without overloading the MJ or the LLM.

The core change is a **memory-first backstage discipline**:
- keep a strict seed budget,
- reuse remembered detail and active fronts before inventing new logic,
- generate dynamic seeds only when they actually help,
- and make the hidden preparation rhythm between interventions explicit.

## What changed

### 1. Strict seed budget in hidden prep

`gmPrepRuntime` now carries:
- `amorceBudget`

This budget controls:
- dominant primary seed count,
- reserve count,
- dynamic seed allowance,
- front density,
- and anti-spam discipline.

The design goal is to reduce pointless hidden branching.

### 2. Dynamic seeds coordinated with memory

`gmPrepRuntime` now carries:
- `dynamicAmorces`

These seeds are built from:
- medium-term regie memory,
- continuation scenarios,
- recurring threads,
- and remembered visible details.

The runtime now explicitly prefers:
1. remembered detail,
2. active front pressure,
3. recurring continuation thread,
4. only then dynamic generation.

### 3. Explicit preparation windows between interventions

`gmPrepRuntime` now carries:
- `preparationWindows`

The hidden prep rhythm is now split into bounded windows such as:
- after visible action,
- after accumulated pressure,
- before table output.

This makes “collect -> compact -> prepare” more explicit and more reusable.

### 4. Short backstage forecast

`gmPrepRuntime` now carries:
- `shortForecast`
- `pipeline.forecast`

This is a bounded anticipation layer:
- one or two likely continuation lanes,
- memory-first,
- dynamic-second.

It is not a heavy branching planner.

### 5. Regie memory summaries for budget and perceived payoff

`gmRegieMemory` now includes:
- `amorceBudgetSummary`
- `dynamicAmorceLedger`
- `playerPerceivedPayoffMemory`
- `prepWindowSummary`

This lets the runtime reuse its own memory instead of rebuilding hidden logic every turn.

### 6. Prompt kit reinforcement

`promptDossier.gmSystemPromptKit` now includes:
- `seedBudgetDiscipline`
- `dynamicSeedPolicy`
- `memoryEconomyRules`
- `interventionPrepWindows`

`promptDossier.gmHiddenPrepSystemPrompt` was also strengthened so the hidden MJ phase now explicitly states:
- strict budget,
- memory-first reuse,
- bounded dynamic generation,
- short forecast,
- reserve reduction under load.

### 7. New MJ micro-cue

`rulesCueCards` now includes:
- `prep_window`

This gives the MJ one more compact cross-rules reminder:
backstage prep should stay lean between beats.

## Files modified

### Runtime / engine
- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`

### Tests
- `tests/test_v172_gm_memory_economy_and_intervention_prep.py`

### Documentation
- `docs/jdr_gm_memory_economy_and_intervention_prep_windows_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_npc_runtime_schemas_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`

## Compatibility note

For compatibility with the existing v171 tests and runtime surfaces:
- `extensionPass` remains `v171`
- the new layer is marked separately through:
  - `memoryEconomyPass = v172`

This avoids breaking previous assertions while still exposing the new pass explicitly.

## Validation

### Syntax / compile
Passed:
- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py main.py`
- `node --check branch_demo_static/play-assets/table.js`

### Targeted regie validation
Passed:
- `tests/test_v172_gm_memory_economy_and_intervention_prep.py`
- `tests/test_v171_gm_front_indexed_amorce_rotation_and_regime_contracts.py`
- `tests/test_v170_gm_amorce_portfolio_and_load_contract.py`
- `tests/test_v169_gm_scene_type_reservoir_and_output_contract.py`
- `tests/test_v168_gm_regie_medium_term_and_continuation.py`

Result:
- **20 tests passed**
- **1 non-blocking warning** (`python_multipart`)

### Wider nearby non-regression subset
Passed:
- `tests/test_v167_npc_ruptures_contamination_and_hidden_regie.py`
- `tests/test_v166_npc_coalitions_rumors_and_credibility.py`
- `tests/test_v160_lightweight_world_memory.py`
- `tests/test_v159_proactive_world_beats.py`

Combined result:
- **37 tests passed**
- **1 non-blocking warning** (`python_multipart`)

## Honest note

This pass does **not** try to automate the whole story.
It gives the MJ layer a better hidden discipline for:
- carrying useful memory,
- anticipating minimally,
- and choosing fewer, stronger, more justified backstage seeds.

That is the intended limit.
