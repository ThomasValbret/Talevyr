# v171 — GM front-indexed seed portfolio, shown/latent payoff rotation, and regime-specific scene contracts

## Summary

This pass extends the hidden GM/regie layer so seed handling is no longer only medium-term and wear-based.

The MJ can now:
- index the backstage seed portfolio by **active front + scene type**,
- rotate **shown** payoffs faster than **latent** ones,
- and apply a stricter **scene-regime contract** for inquiry, conflict, social pressure, and survival.

The pass also adds one extra MJ-facing cue outside the strict theme:
- `question_lock`

Its purpose is to keep the visible GM output pointed and playable by ending on one strong question instead of a menu.

## What changed

### 1. Front-indexed seed portfolio

`gmPrepRuntime` now exposes:
- `frontScenePortfolioIndex`

`gmPrepRuntime.amorcePortfolio` now also carries:
- `frontSceneIndex`
- `shownSeeds`
- `latentSeeds`

This means a seed is no longer tracked only as “used recently” or “worn”, but also by:
- which front it serves,
- and in which scene regime it belongs.

### 2. Shown vs latent payoff rotation

`gmPrepRuntime.payoffRotation` and `pipeline.portfolio.payoffRotation` now expose compact rotation signals such as:
- `primaryPayoffState`
- `primaryPayoffReason`
- `preferLatentNow`
- `avoidShownNow`

The rotation logic is now asymmetrical:
- seeds with payoff already visible at the table cool down faster,
- latent seeds remain available longer.

### 3. Regime-specific scene contracts

`gmPrepRuntime.currentSceneTypeContract` now carries the current contract selected from:
- inquiry
- conflict
- social_pressure
- survival

`pipeline.tableOutput` now includes:
- `sceneTypeContract`
- an enriched `contract` with:
  - `questionShape`
  - `frontSceneKey`
  - `primaryPayoffState`
  - merged preserve/forbid terms

### 4. Prompt kit reinforcement

`promptDossier.gmSystemPromptKit` now includes:
- `sceneTypeContracts`
- `payoffRotationPolicy`

`promptDossier.gmHiddenPrepSystemPrompt` now explicitly mentions:
- front+scene indexing,
- shown-vs-latent rotation,
- and regime-specific contraction.

### 5. Regie digest reinforcement

The GM regie endpoint now exposes additional compact digest lines:
- `npcRegieDigest.portfolioIndex`
- `npcRegieDigest.payoffRotation`
- `npcRegieDigest.sceneContract`

This keeps the new v171 layer readable without dumping the whole hidden prep structure on the MJ.

### 6. Extra MJ feature

The rules cue layer now includes:
- `question_lock`

And `gm-regie` now exposes:
- `rulesQuestionLockCue`

## Files modified

### Runtime / integration
- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`

### Documentation
- `docs/jdr_gm_front_indexed_amorce_rotation_and_regime_contracts_guide.md`
- `docs/jdr_gm_amorce_portfolio_and_load_contract_guide.md`
- `docs/jdr_gm_scene_type_reservoir_and_contracted_output_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`

### Tests
- `tests/test_v171_gm_front_indexed_amorce_rotation_and_regime_contracts.py`

## Validation

Executed:
- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py main.py`
- `node --check branch_demo_static/play-assets/table.js`
- targeted non-regression subset including:
  - `tests/test_v171_gm_front_indexed_amorce_rotation_and_regime_contracts.py`
  - `tests/test_v170_gm_amorce_portfolio_and_load_contract.py`
  - `tests/test_v169_gm_scene_type_reservoir_and_output_contract.py`
  - `tests/test_v168_gm_regie_medium_term_and_continuation.py`
  - `tests/test_v167_npc_ruptures_contamination_and_hidden_regie.py`
  - `tests/test_v166_npc_coalitions_rumors_and_credibility.py`
  - `tests/test_v165_npc_competing_fronts_and_contradictions.py`
  - `tests/test_v160_lightweight_world_memory.py`
  - `tests/test_v159_proactive_world_beats.py`

Result:
- **38 tests passed**
- **1 non-blocking warning** (`python_multipart`)

## Important implementation note

The runtime refresh order now rebuilds:
1. `gmPrepRuntime`
2. then `gmRegieMemory`

This ensures the regie memory reflects the **current** hidden prep layer rather than a one-step-behind snapshot.

## Honest note

This pass does not attempt a full dramaturgical planner.
It remains a bounded regie improvement whose main value is:
- better indexing,
- better rotation,
- better contraction,
- and less prompt waste for the MJ/LLM layer.
