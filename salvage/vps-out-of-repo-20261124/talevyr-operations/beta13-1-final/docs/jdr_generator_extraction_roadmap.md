# JDR generator extraction roadmap

This document explains how the current world/scenario generator could later be extracted from the JDR branch without losing proximity to the live runtime too early.

---

## 1. Why extraction is deferred for now

The generator is still evolving in lockstep with:

- session bootstrap
- preparedScenario structure
- memory seeding
- lobby/entry logic
- AI GM runtime assumptions

Extracting it too early would increase indirection before the generator stabilizes.

So the current rule is:

- keep it **co-located** while it is still changing quickly
- make the seams **explicit now** so later extraction is easier

---

## 2. Current extraction seams

Primary functions/modules already acting like extraction seams:

- `branch_demo.world_studio.generate_world_frame`
- `branch_demo.campaign_studio.generate_campaign_frame`
- `branch_demo.memory_cluster.seed_project_memory`
- `branch_demo.engine.create_game_session`
- `branch_demo.generation_manifest.generation_docs_manifest`

These are the functions to preserve if the generator becomes a more independent package later.

---

## 3. Minimum extraction target

A first extraction could reasonably contain:

- world axes normalization
- complexity profiles
- genre blueprints
- world frame generation
- campaign frame generation
- mechanism manifest generation
- memory seeding adapters

It should **not** immediately try to own:

- the whole live session engine
- the whole UI shell
- the full AI GM orchestration layer

---

## 4. What should remain outside the extracted generator

At first, these should stay branch-local or runtime-local:

- live table state
- action submission
- dice tray
- seat views
- GM regie UI
- NPC live control
- launcher integration

The extracted generator should remain a **pre-play and prep-time subsystem** first.

---

## 5. MemoryHub relevance

For a future MemoryHub, the most important current bridge points are:

- memory connector manifest
- generation docs manifest
- project memory provisioning
- ingest/search/context/seed surfaces

This is why the branch now keeps explicit documentation and manifests instead of hiding the generator behind opaque session state.

---

## 6. Recommended future extraction order

1. extract manifests + docs helpers
2. extract world generation
3. extract campaign generation
4. extract memory seed adapter
5. keep runtime session glue local until stable

That order keeps the extraction pragmatic rather than doctrinal.
