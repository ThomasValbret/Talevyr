# v120 — world complexity levels, temporal scaffolding, and memory roadbook

## What changed

This pass deepens the world/campaign generation path without rewriting the branch.

### World generation
- Added `complexityLevel` to the world foundry with five levels:
  - `minimal`
  - `basic`
  - `medium`
  - `major`
  - `extended`
- Complexity now changes the actual density of generated material:
  - regions
  - factions
  - adventure seeds
  - story engines
  - coherence tests
  - improv lanes
  - timeline anchors
  - world clockworks
- Added bounded temporal scaffolding:
  - `worldTimeline`
  - `worldClockworks`

### Campaign generation
- Added `complexityLevel` to the campaign scaffold with inheritance from the selected/generated world frame when omitted.
- Complexity now changes:
  - number of fronts
  - number of beats
  - number of routes
  - number of scene templates
  - number of NPC templates
- Added:
  - `revealSchedule`
  - `pressureForecast`

### Memory connector manifest
- Added `connectorTypeCounts`
- Added `roadbook` paths in the manifest so an external MemoryHub can discover branch docs.

### Documentation
- Added `docs/jdr_memory_connector_roadbook.md`
- Added `docs/jdr_world_and_scenario_generation_guide.md`

## Why this pass matters

The branch now exposes a real complexity dial that can be matched to model budget.
Small local models can stay on `minimal` or `basic`; heavier models can use `major` or `extended`.

The world pipeline also stops being purely static: it now carries a bounded temporal layer without pretending to be a full history simulator.

## Validation

Executed:

```bash
PYTHONPATH=. pytest -q \
  tests/test_v120_world_complexity_and_docs.py \
  tests/test_v119_world_axes_and_story_architecture.py \
  tests/test_v118_world_foundry_and_campaign_scaffold.py \
  tests/test_v117_memory_clusters_and_rag_seed.py \
  tests/test_v116_staged_player_lobby_flow.py \
  tests/test_v115_simple_mode_and_language.py \
  tests/test_v114_jdr_launcher_integration.py \
  tests/test_v103_jdr_demo_branch.py \
  tests/test_v94_branch_seam_and_installer.py \
  tests/backend_session_workspace_smoke.py
```

Result:
- 32 tests passed
- 1 non-blocking warning (`python_multipart`)

## Current memory connector surface

Current total: **9 connectors**.

### By type
- `http_read`: 1
- `http_write`: 1
- `http_query`: 1
- `python_provision`: 1
- `python_ingest`: 1
- `python_search`: 1
- `python_context`: 1
- `python_seed`: 1
- `python_upsert`: 1

## Honest limits

- This is not yet a full multi-lane critique/generation world stack.
- Temporal scaffolding is bounded and supportive, not a full historical simulation.
- Memory remains lexical/tag-based rather than vector-based.
- The docs are now explicit, but later passes can still refine the natural-language explanations and integration contracts.
