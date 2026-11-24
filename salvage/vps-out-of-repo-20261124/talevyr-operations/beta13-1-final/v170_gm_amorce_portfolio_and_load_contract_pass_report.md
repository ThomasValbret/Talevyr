# v170 — GM seed portfolio, rotation wear, and load-shaped output contract report

## Summary

This pass extends the hidden MJ/regie layer with a bounded **medium-term seed portfolio** so the runtime can:

- remember which backstage seeds were used recently,
- rotate worn seeds before they become repetitive,
- and contract visible table output more aggressively depending on **scene mode** and **table load**.

The pass also adds one small transversal MJ cue outside the core seed-portfolio theme:

- `pressure_trim`

Its role is to remind the presenter to cut secondary explanation when the table is crowded or under pressure.

## What changed

### 1. Medium-term seed portfolio

`gmPrepRuntime` now carries:

- `sceneMode`
- `tableLoadBand`
- `amorcePortfolio`
- `pipeline.portfolio`

The portfolio keeps a bounded list of seed entries with lightweight metadata such as:

- text,
- slot,
- scene type,
- front name,
- use count,
- wear label,
- repetition penalty,
- last turn.

### 2. Rotation / anti-repetition discipline

The hidden prep runtime now:

- remembers recent primary seed keys,
- marks seeds as `fresh`, `warm`, or `worn`,
- produces a `rotationPlan` with:
  - `avoidNow`
  - `preferNow`
  - `rotationPressure`

Seed selection also now factors in:

- scene mode fit,
- table-load trim,
- and repetition penalty.

### 3. Load-shaped output contract

`gmPrepRuntime.pipeline.tableOutput.contract` is now stricter and more contextual.

It now varies with:

- `sceneMode`
- `tableLoadBand`
- scene family

Important contract fields now include:

- `mustNameNextActor`
- `forbid`
- scene-family specific `mustPreserve`

This lets the runtime tell the MJ not only what to keep, but also what to cut.

### 4. GM system prompt kit reinforcement

`promptDossier.gmSystemPromptKit` now includes:

- `portfolioDiscipline`
- `sceneModeContracts`
- `tableLoadContracts`

`promptDossier.gmHiddenPrepSystemPrompt` now explicitly mentions:

- scene type,
- scene mode,
- table load,
- seed portfolio rotation,
- and stronger trimming when the table is crowded.

### 5. Regie memory enrichment

`gmRegieMemory` now includes:

- `sceneMode`
- `tableLoadBand`
- `amorcePortfolioSummary`
- `recentPrimaryAmorces`
- `rotationPressure`

This means medium-term regie memory now remembers not only pressure and fronts, but also which seeds are starting to wear out.

### 6. Additional MJ cue

A new cross-family rules cue card was added:

- `pressure_trim`

Its role is to help the MJ cut secondary branches and keep one dominant pressure lane when the table is overloaded.

## Files changed

### Runtime / integration

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`

### Tests

- `tests/test_v170_gm_amorce_portfolio_and_load_contract.py`

### Documentation added

- `docs/jdr_gm_amorce_portfolio_and_load_contract_guide.md`

### Documentation incremented

- `docs/jdr_gm_scene_type_reservoir_and_contracted_output_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_npc_runtime_schemas_guide.md`

## Validation

### Syntax / static checks

Executed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`
- `node --check branch_demo_static/play-assets/table.js`

Result:

- **OK**

### Targeted and adjacent runtime tests

Executed:

- `tests/test_v170_gm_amorce_portfolio_and_load_contract.py`
- `tests/test_v169_gm_scene_type_reservoir_and_output_contract.py`
- `tests/test_v168_gm_regie_medium_term_and_continuation.py`
- `tests/test_v167_npc_ruptures_contamination_and_hidden_regie.py`
- `tests/test_v166_npc_coalitions_rumors_and_credibility.py`
- `tests/test_v165_npc_competing_fronts_and_contradictions.py`
- `tests/test_v164_npc_fronts_relations_and_multi_inquiry.py`
- `tests/test_v163_npc_promotion_investigation_and_groups.py`
- `tests/test_v162_npc_incarnated_beats.py`
- `tests/test_v161_npc_runtime_schemas.py`
- `tests/test_v160_lightweight_world_memory.py`
- `tests/test_v159_proactive_world_beats.py`

Result:

- **58 tests passed**
- **1 non-blocking warning** (`python_multipart`)

### Archive integrity

ZIP integrity check after packaging:

- `testzip = None`

## Design boundary

This pass does **not** introduce:

- a long-term authoring brain,
- unconstrained seed learning,
- fully automatic scenario continuation writing,
- or a narrative planner that replaces MJ judgment.

It remains a bounded backstage preparation layer.
Its purpose is to keep the MJ output:

- less repetitive,
- more compact under load,
- and easier for the LLM to use without reconstructing the whole hidden state every turn.
