# v121 — world critique lane, audience documents, and bounded temporal pressure

## What this pass adds

This pass deepens the **world-generation mega-pass** without rewriting the existing branch architecture.
It adds three concrete layers:

1. a **world critique lane**
2. a **campaign critique lane**
3. stronger **audience-separated document bundles** and **state vectors**

The goal is to reduce two failure modes:

- impressive-sounding but hollow world generation
- fragile scenario structure that collapses when players leave the obvious lane

## New world outputs

`branch_demo.world_studio.generate_world_frame(...)` now produces, in addition to prior structures:

- `worldStateVectors`
- `worldCritique`
- richer `documentBundle` fields:
  - `tableSituation`
  - `contradictionSheet`
  - `gmEscalationSheet`

### World critique lane includes

- strengths
- risks
- contradiction risks
- salvage moves
- review questions
- confidence
- world load advice

## New campaign outputs

`branch_demo.campaign_studio.generate_campaign_frame(...)` now produces, in addition to prior structures:

- `campaignStateVectors`
- `campaignCritique`
- richer `documentBundle` fields:
  - `tableSituation`
  - `contradictionSheet`
  - `gmRescueSheet`

### Campaign critique lane includes

- strengths
- risks
- contradiction risks
- rescue moves
- confidence
- twist budget echo

## Runtime integration

`branch_demo.engine._prepare_scenario_state(...)` now keeps these review layers in the prepared scenario state:

- `worldCritique`
- `worldStateVectors`
- `campaignCritique`
- `campaignStateVectors`
- `worldDocuments`
- `campaignDocuments`

This means the AI GM stack can use:

- contradiction awareness,
- bounded recovery paths,
- audience-specific documents,
- and tempo/state information,

instead of relying only on summary text and fronts.

## Memory integration

`branch_demo.memory_cluster.seed_project_memory(...)` now stores more than world/campaign summaries.
It also seeds memory with:

- world critique lane
- world state vectors
- world contradiction sheet
- world escalation sheet
- campaign critique lane
- campaign state vectors
- campaign contradiction sheet
- campaign rescue sheet

This improves future retrieval and prepares a cleaner bridge toward a richer MemoryHub.

## UI preview improvements

The studio previews now expose the new structures:

- world studio:
  - state vectors
  - critique lane
  - document bundle excerpts
- campaign studio:
  - campaign state vectors
  - critique lane
  - document bundle excerpts

## Documentation updated

Updated docs:

- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_memory_connector_roadbook.md`

The world/scenario guide now explains the critique lanes, audience documents, runtime preparation, temporal layer, and memory seeding in both technical and natural language.

The memory roadbook now explains how the current clustered memory is already used by world/campaign generation, while keeping the connector count explicit.

## Validation

Validated with:

- Python compilation
- JS syntax checks for world/campaign studio assets
- targeted pytest suite over v121 + v120/v119/v118/v117/v116/v115/v114/v103/v94 + backend smoke

Result:

- 36 tests passed
- 1 non-blocking warning (`python_multipart`)

## Limits

This is still **not** the final multi-instance world-critique architecture.
What exists now is a real bounded critique/review layer, not yet a full autonomous critique society.

Likewise, the temporal layer is still intentionally bounded:

- enough to create continuity and pressure
- not a full historical simulation engine

## Why this pass matters

This pass turns world generation into something more operational for actual play:

- stronger coherence
- clearer separation of player/table/GM material
- better recovery when the table deviates
- richer memory seeding for future retrieval and hub integration
