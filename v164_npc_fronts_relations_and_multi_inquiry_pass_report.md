# v164 — NPC fronts, relation propagation, and multi-witness inquiry pass report

## Summary

This pass extends the bounded NPC runtime in three linked directions:

1. **front / faction beats embodied by NPCs**,
2. **light relation propagation between linked NPCs**,
3. **multi-witness / multi-false-lead investigation scenes**.

As requested, the pass also includes a **small rules-layer increment** for each new lot of play, integrated into the GM post through new rule-family micro-cues and prompt-dossier cue cards.

## What changed

### 1. NPC runtime

`branch_demo/npc_runtime.py` now adds:

- `frontProfile` inside `npcFrame`
- `relationWeb` inside `npcFrame`
- dynamic relation-web refresh across NPCs using shared place / faction / front bases
- `lastNpcFactionBeatFrame`
- `lastNpcRelationPropagationFrame`
- `lastNpcInvestigationSceneFrame`

The runtime can now:

- make a live NPC carry a front or faction push,
- propagate a compact indirect awareness signal to linked NPCs,
- detect when an inquiry scene has become multi-carrier rather than single-witness.

### 2. Engine integration

`branch_demo/engine.py` now:

- appends new history events for:
  - `npc_front_pressure`
  - `npc_relation_propagation`
  - `npc_investigation_scene`
- projects the new layers into `/sync` table exposition
- projects the new layers into GM regie
- adds new rules micro-cues and cue cards for:
  - `npc_front_pressure`
  - `npc_relation_propagation`
  - `npc_investigation_scene`

### 3. Campaign-side seeds

`branch_demo/campaign_studio.py` now incrementally enriches prepared NPC templates with:

- `frontProfileSeed`
- `relationWebSeed`
- slightly richer linkage between faction shape, scene pressure, and investigation/scarcity usage

This keeps the scenario foundry connected to the runtime without introducing a heavy pre-simulation step.

### 4. Table projection

`branch_demo_static/play-assets/table.js` now exposes additional table-facing hints:

- `npcFrontText`
- `npcPropagationText`
- `npcInvestigationSceneText`

So the table can perceive when:
- a faction now has a face,
- social consequences are spreading,
- the inquiry now depends on several witnesses / false leads.

### 5. Documentation incremented

New guide:
- `docs/jdr_npc_fronts_relations_and_multi_inquiry_guide.md`

Updated guides:
- `docs/jdr_npc_runtime_schemas_guide.md`
- `docs/jdr_npc_promotion_investigation_and_groups_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_proactive_world_beats_guide.md`

Manifest updated:
- `branch_demo/generation_manifest.py`

### 6. Tests added

New test file:
- `tests/test_v164_npc_fronts_relations_and_multi_inquiry.py`

Coverage of this file includes:
- template seed normalization for front/relation layers
- embodied front beat projection
- relation propagation between linked NPCs
- multi-witness inquiry scene emission
- rule cue card presence for the new surfaces
- manifest / docs / engine / frontend exposure

## Validation

### Compilation / syntax

Passed:
- `python -m py_compile branch_demo/npc_runtime.py branch_demo/engine.py branch_demo/campaign_studio.py branch_demo/generation_manifest.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`
- `python -m py_compile tests/test_v164_npc_fronts_relations_and_multi_inquiry.py`
- `node --check branch_demo_static/play-assets/table.js`

### Targeted runtime / non-regression tests

Passed:
- `tests/test_v164_npc_fronts_relations_and_multi_inquiry.py` → **6 passed**
- `tests/test_v163_npc_promotion_investigation_and_groups.py` → **6 passed**
- `tests/test_v162_npc_incarnated_beats.py` → **5 passed**
- `tests/test_v161_npc_runtime_schemas.py` → **7 passed**
- `tests/test_v160_lightweight_world_memory.py` → **4 passed**
- `tests/test_v159_proactive_world_beats.py` → **4 passed**

Subtotal: **32 passed**

### Adjacent table / exposition checks

Passed:
- `tests/test_v158_actor_driven_table_exposition.py` → **3 passed**
- `tests/test_v147_player_portal_transcript_clarity.py` → **4 passed**

Subtotal: **7 passed**

### Total checked in this pass

**39 tests passed**

### Warning state

One non-blocking warning remains in the environment:
- `PendingDeprecationWarning` related to `python_multipart`

## Design note

The runtime version string remains `v161` inside the low-level NPC schema surfaces for compatibility with the already-stabilized branch. The pass itself is functionally **v164** and documented as such.

## Honest note

This pass does not introduce:
- a full faction simulator,
- a full social graph engine,
- or a complete detective-state database.

It intentionally keeps the NPC layer **bounded, legible, and table-first** while making factions, propagation, and multi-carrier inquiry much easier for the GM to run.
