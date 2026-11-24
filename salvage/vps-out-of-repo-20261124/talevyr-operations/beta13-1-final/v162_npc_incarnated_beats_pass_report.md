# v162 — NPC incarnated beats, richer initiative hooks, explicit MJ/table projection, and small rules-family MJ cue increment

## Summary

This pass extends the bounded NPC runtime without turning PNJ into heavyweight autonomous agents.

The new layer adds:

- **NPC-incarnated beats** (`lastNpcBeatFrame` + `history.source = npc_incarnated_beat`)
- **richer initiative hooks** on normalized NPC templates and live `npcFrame`
- **explicit projection** of NPC-carried beats into both **GM regie** and **table exposition**
- a small but explicit **rules-family MJ cue** increment for each major supported rules family
- documentation updates so the layer remains traceable rather than implicit

## What changed

### 1. `branch_demo/npc_runtime.py`

Added bounded NPC initiative machinery on top of v161:

- richer default `voiceSeed` generation
- richer default `postureSeed` generation
- normalized `initiativeHooks`
- default initiative hooks inferred from dramatic function / relation role / need / fear
- `npcBeatTracker` state
- `build_npc_beat_frame(...)`
- `maybe_emit_npc_beat(...)`
- `state.lastNpcBeatFrame`
- `npc_runtime_bundle()` now exposes `lastNpcBeatFrame`

Behavioral rule:

- one NPC can usually emit at most one embodied beat per scene,
- unless hostile escalation changes the dramatic kind.

### 2. `branch_demo/engine.py`

Integrated the new layer into the live session seams:

- GM regie now exposes:
  - `rulesFamilyCue`
  - richer `npcRegie[*]` fields:
    - `voiceSummary`
    - `postureSummary`
    - `initiativeHooks`
    - `lastBeatKind`
    - `lastBeatText`
    - `rulesCue`
- table exposition now exposes:
  - `npcBeatText`
  - `npcBeatKind`
  - `npcBeatCarrierName`
  - `npcBeatProfile`
  - `rulesFamilyCue`
- history now records:
  - `source = npc_incarnated_beat`
  - `details.messageClass = npc_incarnated_beat`
- interaction recording now appends both:
  - NPC revisit frames
  - NPC incarnated beat frames

### 3. `branch_demo/campaign_studio.py`

Upgraded scenario-time `npcTemplates` so they are no longer almost-empty placeholders.

The default generated templates now seed:

- world / intrigue anchors
- richer voice seeds
- richer posture seeds
- explicit initiative hooks
- stronger scene-bearing tags

This is the seed-quality increment requested for the pass.

### 4. `branch_demo_static/play-assets/table.js`

The table UI now renders embodied NPC initiative explicitly:

- scene exposition card can show the active NPC beat
- live mirror summary can mention when a PNJ is carrying the next pressure / opening

### 5. Rules-family MJ cue increment

Added one small explicit improvement for each supported major rules family through `promptDossier.rulesCueCards` and `rulesFamilyCue`:

- **d20** → seize position quickly; failures should still move through cost
- **d100** → do not hide the whole clue behind one roll
- **d10 pool** → victories should often keep a stain
- **d6** → resolve briskly and make the price visible
- **2d6** → mixed outcomes are structural; answer with complication, not blank negation

This was kept intentionally small and MJ-facing.

## Documentation incremented

### New document

- `docs/jdr_npc_incarnated_beats_guide.md`

### Updated documents

- `docs/jdr_npc_runtime_schemas_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_proactive_world_beats_guide.md`
- `branch_demo/generation_manifest.py`

Manifest additions:

- runtime mechanism key: `npc_incarnated_beats`
- document pointer: `npcIncarnatedBeatsGuide`

## Tests added

### New file

- `tests/test_v162_npc_incarnated_beats.py`

Covers:

- default hook/seed enrichment for normalized templates
- direct interaction -> `lastNpcBeatFrame`
- history projection via `npc_incarnated_beat`
- table exposition projection
- GM regie projection
- rules-family cue specificity
- manifest / docs / table UI exposure

## Validation

### Targeted core

Executed:

- `pytest -q tests/test_v162_npc_incarnated_beats.py tests/test_v161_npc_runtime_schemas.py tests/test_v160_lightweight_world_memory.py tests/test_v159_proactive_world_beats.py`

Result:

- **20 passed**
- **1 non-blocking warning** (`python_multipart`)

### Wider nearby non-regression

Executed:

- `pytest -q tests/test_v156_compiled_generation_plan.py tests/test_v131_rules_systems_and_actor_taxonomy.py tests/test_v132_runtime_rules_kernel.py`

Result:

- **14 passed**
- **1 non-blocking warning** (`python_multipart`)

### Syntax / import safety

Executed:

- `python -m py_compile branch_demo/engine.py branch_demo/campaign_studio.py branch_demo/npc_runtime.py tests/test_v162_npc_incarnated_beats.py`

Result:

- OK

## Honest boundary

This pass still does **not** implement:

- a full autonomous NPC scheduler,
- multi-NPC strategic planning,
- campaign-wide exhaustive NPC social simulation,
- or a full per-ruleset tactical engine.

It does, however, make NPCs much more usable as **embodied dramatic carriers** while staying bounded and table-first.

## Files touched

- `branch_demo/npc_runtime.py`
- `branch_demo/engine.py`
- `branch_demo/campaign_studio.py`
- `branch_demo/generation_manifest.py`
- `branch_demo_static/play-assets/table.js`
- `docs/jdr_npc_incarnated_beats_guide.md`
- `docs/jdr_npc_runtime_schemas_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_proactive_world_beats_guide.md`
- `tests/test_v162_npc_incarnated_beats.py`
