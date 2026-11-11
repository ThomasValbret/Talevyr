# v166 — NPC coalitions, rumor channels, and credibility arbitration pass report

## Summary

This pass adds three new bounded runtime surfaces for NPC-heavy play:

- temporary coalitions between embodied NPC fronts,
- rumor propagation split between institutional and local channels,
- inquiry arbitration through a witness credibility hierarchy.

The pass also adds one small transversal MJ feature:

- a `scene_entry` rules cue so openings stay playable and compressed.

A specific design goal of this pass was to keep the **GM regie compact** rather than dumping more raw social state into the LLM prompt.
To support that, the regie now also exposes:

- `npcRegieDigest.coalition`
- `npcRegieDigest.rumor`
- `npcRegieDigest.credibility`

These are short compressed summaries intended to reduce prompt load.

## Runtime additions

### New `npcFrame` blocks

- `coalitionProfile`
- `rumorProfile`
- `credibilityProfile`

### New state frames

- `lastNpcCoalitionFrame`
- `lastNpcRumorFrame`
- `lastNpcCredibilityFrame`

### New history sources

- `npc_coalition`
- `npc_rumor`
- `npc_credibility`

### New table exposition fields

- `npcCoalitionText`
- `npcRumorText`
- `npcRumorScope`
- `npcCredibilityText`
- `npcCredibilityTopWitnessName`
- `npcCredibilityTopWitnessBand`

### New GM regie fields

- `rulesNpcCoalitionCue`
- `rulesNpcRumorCue`
- `rulesNpcCredibilityCue`
- `rulesSceneEntryCue`
- `lastNpcCoalitionFrame`
- `lastNpcRumorFrame`
- `lastNpcCredibilityFrame`
- `npcRegieDigest`

## Files changed

### Runtime / engine

- `branch_demo/npc_runtime.py`
- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `branch_demo_static/play-assets/table.js`

### Tests

- `tests/test_v166_npc_coalitions_rumors_and_credibility.py`

### Documentation

- `docs/jdr_npc_coalitions_rumors_and_credibility_guide.md`
- `docs/jdr_npc_runtime_schemas_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`

## Design notes

### Coalitions

The runtime now allows two fronts or faces to close ranks temporarily.
The frame stays bounded:

- carrier,
- partner,
- mode,
- basis,
- duration hint,
- publicity.

This is meant to help the MJ play “they lock arms for now” without introducing heavy faction simulation.

### Rumor channels

The runtime now distinguishes:

- `institutional` rumor spread,
- `local` rumor spread.

This matters because these two channels change who reacts and how the scene escalates.
The frame is intentionally compact and names:

- scope,
- channel,
- affected names,
- publicity.

### Credibility arbitration

The runtime now builds a witness ranking when enough inquiry carriers are active in the same scene.
It does **not** erase contradiction.
It only compresses the contradiction into a playable arbitration surface:

- top witness,
- top credibility band,
- ranked witnesses,
- arbitration mode,
- current contradiction level.

## Additional MJ-side increment

This pass also adds `scene_entry` micro-cues to the rules cue cards and the regie.
The intent is simple:

- open the scene with pressure,
- make the first actionable lane visible,
- reduce dead-air openings.

## Validation

### Syntax / compile

Executed:

- `python -m py_compile branch_demo/npc_runtime.py branch_demo/engine.py branch_demo/generation_manifest.py main.py`
- `node --check branch_demo_static/play-assets/table.js`

Result:

- OK

### Targeted and neighboring tests

Executed:

- `tests/test_v166_npc_coalitions_rumors_and_credibility.py`
- `tests/test_v165_npc_competing_fronts_and_contradictions.py`
- `tests/test_v164_npc_fronts_relations_and_multi_inquiry.py`
- `tests/test_v163_npc_promotion_investigation_and_groups.py`
- `tests/test_v162_npc_incarnated_beats.py`
- `tests/test_v161_npc_runtime_schemas.py`
- `tests/test_v160_lightweight_world_memory.py`
- `tests/test_v159_proactive_world_beats.py`

Result:

- **42 tests passed**
- **1 non-blocking warning** (`python_multipart`)

## Honest note

This pass still does not attempt:

- full institution simulation,
- rumor economy across the whole campaign,
- or probabilistic truth modeling for every witness.

It only adds bounded runtime seams that help the MJ and regie run denser NPC scenes without turning the branch into a heavy simulation engine.
