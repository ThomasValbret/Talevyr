# v163 — NPC dramatic promotion from table, embodied investigation beats, and group pressure report

## Summary

This pass extends the existing lightweight NPC runtime with three bounded but explicit layers:

1. **dramatic promotion from table attention**;
2. **embodied investigation beats** carried by NPCs;
3. **group / swarm / survivor-cluster pressure** for mass-combat and survival-adjacent scenes.

The goal was not to build a heavy social or tactical simulator.
The goal was to make NPCs more useful to the MJ and more legible to the table in exactly the regimes where they matter most.

A small **rules-family MJ increment** was also added in the same pass, as requested.

## What changed

### 1. Runtime NPC layer (`branch_demo/npc_runtime.py`)

Added / extended:

- compact relation-memory focus tracking:
  - `actorFocusCounts`
  - `dominantActorId`
  - `dominantActorName`
  - `dominantActorCount`
- `npcFrame.investigationProfile`
- `npcFrame.groupProfile`
- `state.lastNpcInvestigationFrame`
- `state.lastNpcGroupFrame`
- promotion logic driven by:
  - `player_attachment`
  - `investigation_dependency`
  - `combat_escalation`
  - `survival_dependency`
- new emission helpers:
  - investigation frame emission
  - group-pressure frame emission

Compatibility note:
for non-breaking continuity with the earlier v161 runtime tests, the runtime surface version string remains **`v161`** even though this is a **v163 pass**.

### 2. Engine integration (`branch_demo/engine.py`)

Integrated into the live session flow:

- history appenders for:
  - `npc_investigation_beat`
  - `npc_group_frame`
- `_record_npc_runtime_interaction(...)` now propagates:
  - revisit frames
  - incarnated beats
  - investigation beats
  - group-pressure frames
- GM regie now exposes:
  - `dominantAudience`
  - `investigationSummary`
  - `groupSummary`
  - `promotionSummary`
  - `lastInvestigationText`
  - `lastGroupText`
  - top-level `lastNpcInvestigationFrame`
  - top-level `lastNpcGroupFrame`
  - top-level `rulesNpcInvestigationCue`
  - top-level `rulesNpcGroupCue`
- table exposition now exposes:
  - `npcInvestigationText`
  - `npcInvestigationCarrierName`
  - `npcInvestigationClueVector`
  - `npcGroupText`
  - `npcGroupCarrierName`
  - `npcGroupSizeBand`

### 3. Frontend table projection (`branch_demo_static/play-assets/table.js`)

Added lightweight table-facing projection for:

- embodied investigation cues;
- group-pressure cues.

This keeps the table aware that:

- a person is carrying the clue;
- a group is carrying the pressure.

### 4. Campaign seed enrichment (`branch_demo/campaign_studio.py`)

Incremented scenario-time NPC templates with richer seeds, including:

- `investigationSeed`
- `groupProfileSeed`

Applied to several existing campaign-foundry NPC templates such as:

- witness-type figures;
- pressure/gatekeeping figures;
- fixer / institutional pressure figures;
- broker / resource figures.

This improves seed richness without turning scenario generation into a heavyweight authoring tool.

### 5. Rules-family MJ increment

Extended cue-card generation with two additional MJ-facing micro-cues:

- `when = npc_investigation`
- `when = npc_group_pressure`

These now vary by major supported rules family:

- **d20**
- **d100**
- **d10_pool**
- **d6**
- **2d6**

This satisfies the requested “small viable rules pass in each rules lot”, integrated into the MJ-facing layer.

### 6. Documentation

Added:

- `docs/jdr_npc_promotion_investigation_and_groups_guide.md`

Incremented:

- `docs/jdr_npc_runtime_schemas_guide.md`
- `docs/jdr_npc_incarnated_beats_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `branch_demo/generation_manifest.py`

### 7. Tests

Added:

- `tests/test_v163_npc_promotion_investigation_and_groups.py`

Coverage added for:

- v163 seed normalization,
- embodied investigation beats,
- promotion through table attachment,
- group-pressure emission,
- family-specific cue-card presence,
- manifest / docs / frontend exposure.

## Validation

### Syntax / static checks

Executed:

- `python -m py_compile branch_demo/npc_runtime.py branch_demo/engine.py branch_demo/campaign_studio.py main.py`
- `node --check branch_demo_static/play-assets/table.js`

Result:

- passed

### Targeted gameplay/runtime subset

Executed:

- `tests/test_v163_npc_promotion_investigation_and_groups.py`
- `tests/test_v162_npc_incarnated_beats.py`
- `tests/test_v161_npc_runtime_schemas.py`
- `tests/test_v160_lightweight_world_memory.py`
- `tests/test_v159_proactive_world_beats.py`

Result:

- **26 tests passed**
- **1 non-blocking warning** (`python_multipart`)

### Nearby non-regression subset

Executed:

- `tests/test_v149_frontend_free_dice_tray.py`
- `tests/test_v158_actor_driven_table_exposition.py`

Result:

- **6 tests passed**
- **1 non-blocking warning** (`python_multipart`)

## Main design gain

After this pass, the branch can now support all three of the following more explicitly:

- an NPC becoming important because the **table** keeps making them important;
- an inquiry moving through a **face** rather than a detached clue dump;
- a squad / crowd / survivor knot becoming a **readable pressure source** without demanding a full tactical engine.

## Honest note

This still does **not** implement:

- a full mass-combat subsystem,
- a fully modeled detective graph,
- or a comprehensive long-term social simulation.

The layer remains deliberately bounded and MJ-first.
It is meant to sharpen playability, not to bury the branch under simulation cost.
