# v122 — multi-entry world/scenario pass

## Scope

This pass deepens the world/scenario generation stack without rebuilding it.
It focuses on three concrete needs:

- stranger-first or low-familiarity party starts by default
- multi-lane scenario openings instead of a single early path
- better world support for plausible group co-presence across genres

## What is now real

### World layer

The world foundry now produces `meetingAffordances`, i.e. reusable encounter contexts that explain why unrelated or partially related characters can plausibly share the same first scene.

Examples include:

- public house / canteen / mess hall
- transit overlap
- official contact
- contract queue
- contained crisis
- shared witness

These are adapted by genre so the classic “traveller’s tavern” logic survives in principle without forcing one medieval surface.

The world document bundle now also exposes `assemblyAtlas`.

### Campaign layer

The campaign scaffold now produces:

- `entryFrames`
- `leadWeb`
- `laneMatrix`
- `playerDiscoveryModel`

This means the opening no longer assumes that:

- the party already knows itself
- the party already trusts itself
- there is only one valid first investigative lane

The branch now prepares several early approach lanes that still feed into the same hidden architecture, fronts, beats, and contingency routes.

### Runtime preparation

`preparedScenario` now keeps:

- `entryFrames`
- `selectedEntryFrame`
- `leadWeb`
- `laneMatrix`
- `playerDiscoveryModel`

and the scenario summary now includes the active lead lanes.

### Memory

The clustered memory seed now includes:

- world meeting affordances
- campaign entry frames
- lead web
- lane matrix
- player discovery model
- GM entry sheet

## Files changed

- `branch_demo/world_studio.py`
- `branch_demo/campaign_studio.py`
- `branch_demo/engine.py`
- `branch_demo/memory_cluster.py`
- `branch_demo_static/play-assets/world-studio.js`
- `branch_demo_static/play-assets/campaign-studio.js`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_memory_connector_roadbook.md`
- `tests/test_v122_multi_entry_and_lead_web.py`

## Validation

Executed:

- Python compilation for `branch_demo/*.py` and `main.py`
- JS syntax checks for world/campaign studio assets
- pytest over the relevant JDR/world/memory/launcher/smoke suite

Result:

- 40 tests passed
- 1 non-blocking warning (`python_multipart`)

## Honest limitations

This is still not:

- a full multi-pass world critique stack with separate model instances
- a deep simulation of independent faction play over long spans of time
- a fully player-facing live table UX for private discovery of other PCs

But it is also not just naming.
The generator now materially distinguishes:

- how characters meet
- what they initially know about each other
- what players can pursue first
- how the campaign stays coherent while allowing several valid opening approaches
