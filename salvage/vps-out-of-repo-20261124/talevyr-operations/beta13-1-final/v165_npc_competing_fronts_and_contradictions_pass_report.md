# v165 — competing embodied fronts, asymmetric propagation, and graded witness contradictions

## Summary

This pass extends the bounded NPC runtime with three new scene-facing layers:

- competing embodied fronts carried by NPCs,
- asymmetric relation propagation depending on publicity / secrecy / relative NPC status,
- graded contradiction framing for multi-carrier investigation scenes.

It also adds one small MJ-facing rule improvement outside the strict NPC theme:

- family-specific `scene_exit` cue cards and GM-regie guidance.

## What changed

### 1. Competing front conflict frame

Added runtime support for a scene where two different NPCs carry incompatible front pressure.

New runtime surface:
- `state.lastNpcFrontConflictFrame`

New history event:
- `source = npc_front_conflict`

### 2. Asymmetric relation propagation

NPC propagation is no longer flat.
It now distinguishes between:
- public interaction,
- private interaction,
- unclear publicity,

and uses lightweight heuristics based on:
- shared faction / front / place,
- simulation tier,
- relation-web visibility.

The frame now exposes:
- `publicity`
- `visibilityMode`
- `affectedNpcIds`
- `affectedNpcNames`
- `suppressedNpcNames`

### 3. Witness contradiction frame

Added a bounded investigation-contradiction layer.
The runtime now grades divergence between active investigation carriers in the current scene.

New runtime surface:
- `state.lastNpcWitnessContradictionFrame`

New history event:
- `source = npc_witness_contradiction`

Stored outputs include:
- `carrierCount`
- `contradictionCount`
- `contradictionLevel`
- `falseLeadCount`

### 4. Table projection

`tableExposition` now also carries:
- `npcFrontConflictText`
- `npcFrontConflictCarrierNames`
- `npcWitnessContradictionText`
- `npcWitnessContradictionLevel`

### 5. GM regie projection

GM regie now also carries:
- `rulesNpcFrontConflictCue`
- `rulesNpcContradictionCue`
- `rulesSceneExitCue`
- `lastNpcFrontConflictFrame`
- `lastNpcWitnessContradictionFrame`

Per-NPC regie rows now also expose:
- `frontConflictSummary`
- `witnessContradictionSummary`

### 6. Scenario-time seed increment

Campaign-side NPC templates were slightly enriched so the branch keeps improving seed quality instead of relying only on runtime improvisation.

Added or expanded seed semantics include:
- competing front hints,
- publicity sensitivity,
- status-biased spread hints.

### 7. MJ-facing rule increment outside strict theme

Added family-specific `scene_exit` cue cards.

Purpose:
- help the MJ cut scenes once the changed situation is already legible,
- reduce overlong aftermath loops,
- keep pacing cleaner across rule families.

## Files modified

### Runtime / engine
- `branch_demo/npc_runtime.py`
- `branch_demo/engine.py`
- `branch_demo/campaign_studio.py`
- `branch_demo/generation_manifest.py`

### Frontend / table projection
- `branch_demo_static/play-assets/table.js`

### Tests
- `tests/test_v165_npc_competing_fronts_and_contradictions.py`

### Documentation
- `docs/jdr_npc_competing_fronts_and_contradictions_guide.md`
- `docs/jdr_npc_runtime_schemas_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_proactive_world_beats_guide.md`

## Validation

### Compilation / syntax
Passed:
- `python -m py_compile branch_demo/npc_runtime.py branch_demo/engine.py branch_demo/campaign_studio.py branch_demo/generation_manifest.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`
- `node --check branch_demo_static/play-assets/table.js`

### Targeted regression subset
Passed:
- `tests/test_v165_npc_competing_fronts_and_contradictions.py`
- `tests/test_v164_npc_fronts_relations_and_multi_inquiry.py`
- `tests/test_v163_npc_promotion_investigation_and_groups.py`
- `tests/test_v162_npc_incarnated_beats.py`
- `tests/test_v161_npc_runtime_schemas.py`
- `tests/test_v160_lightweight_world_memory.py`
- `tests/test_v159_proactive_world_beats.py`

Result:
- **37 tests passed**
- **1 non-blocking warning** (`python_multipart`)

## Important implementation note

The branch still keeps `NPC_RUNTIME_VERSION = 'v161'` for compatibility with the already-stabilized runtime contract.
This pass is functionally **v165**, but it does not break the earlier schema identity expected by nearby tests and tools.

## Honest note

This pass still does **not** attempt to become:
- a full faction engine,
- a deep secrecy simulator,
- or a truth-reconstruction system.

It remains a bounded scene runtime.
Its job is to make NPC pressure more situated, more contested, and more useful to the MJ at the table.
