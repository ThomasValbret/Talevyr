# JDR branch memory connector roadbook

This roadbook describes the current memory connector surfaces exposed by the LangSuite JDR branch.
It also explains, in natural language, **why** the branch stores world and scenario data the way it does.

---

## 1. Connector count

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

So the current bridge surface is:

- **3 HTTP connectors**
- **6 Python connectors**
- **9 connectors total**

---

## 2. Why the memory is clustered

The memory layer is intentionally classified so that biographies, world lore, campaign frames, rules, NPC notes, external source material, and GM notes do **not** collapse into a single undifferentiated store.

In natural language, this protects the future system from mistakes such as:

- mixing a player’s biography with the hidden truth of the campaign,
- mixing a cosmology note with a house rule,
- mixing a ship architecture note with a mythic prophecy,
- or mixing player-facing information with GM rescue notes.

---

## 3. Collections

### `player_biography`
Used for:
- player biographies
- motives
- private notes
- staged pre-game bio notes

### `world_lore`
Used for:
- cosmology
- setting truths
- factions
- social constraints
- era assumptions
- meeting affordances
- world state vectors
- world critique lane

### `campaign_frame`
Used for:
- hooks
- fronts
- hidden truths
- narrative beats
- hidden architecture
- entry frames
- lead web
- lane matrix
- player discovery model
- campaign critique lane

### `rules_reference`
Used for:
- mechanics
- consequences
- clocks
- harm model
- procedures
- house rules

### `npc_notes`
Used for:
- agendas
- voices
- faction notes
- mediation-facing NPC material

### `source_material`
Used for:
- imported owned sourcebooks
- excerpts
- inspirations
- user notes
- external setting materials that should not be mistaken for generated canon without tags

### `gm_notes`
Used for:
- human GM preparation
- AI prep notes
- bridge notes
- rescue notes
- contradiction-handling notes

---

## 4. HTTP connectors

### 4.1 `GET /api/play/sessions/{session_id}/memory`
**Type:** `http_read`

**Natural language**
Returns the current memory picture for a running session.
This is the easiest way for an external tool or UI to inspect what the branch currently knows and what it last retrieved.

**Technical role**
Returns:
- cluster summary
- collection counts
- last retrieved memory context
- connector manifest

### 4.2 `POST /api/play/sessions/{session_id}/memory/ingest`
**Type:** `http_write`

**Natural language**
Used to add classified text to one chosen collection.
For example:
- a player biography,
- an owned SF sourcebook excerpt,
- a GM note,
- a worldbuilding memo,
- or a campaign draft.

**Technical role**
Performs chunking, tagging, and entry creation in the selected project collection.

### 4.3 `POST /api/play/sessions/{session_id}/memory/search`
**Type:** `http_query`

**Natural language**
Used to search the project memory without reloading or re-generating the whole branch state.

**Technical role**
Runs lexical and tag-based retrieval over one or more chosen collections.

---

## 5. Python connectors

### 5.1 `ensure_default_memory_collections(project_id)`
**Type:** `python_provision`

Creates the classified collection cluster for a project if it does not already exist.

### 5.2 `ingest_memory_text(...)`
**Type:** `python_ingest`

Chunked ingest with tags, source kind, and source label.
This is the core write path beneath the HTTP ingest surface.

### 5.3 `search_memory(...)`
**Type:** `python_search`

Project-local retrieval across selected collections and tags.

### 5.4 `build_memory_context(...)`
**Type:** `python_context`

Builds a compact context payload for GM or director prompts.
This is one of the most important connectors for future runtime integration.

### 5.5 `seed_project_memory(...)`
**Type:** `python_seed`

Seeds world, campaign, rules, cast, prompt, and actor data into memory when a session is created.
This is the connector that turns generation output into classified stored context.

### 5.6 `upsert_actor_biography(...)`
**Type:** `python_upsert`

Upserts a biography entry keyed by actor id into `player_biography`.

---

## 6. Current bridge pattern

The current connector set is enough for a first bridge in pull/push mode:

1. provision a project cluster
2. ingest classified text into a chosen collection
3. query selected collections by lexical terms and tags
4. request a compact play-context bundle for GM/runtime use

This means a future MemoryHub can already treat the JDR branch as a minimal memory-aware consumer.

---

## 7. How world and campaign generation use memory now

The current generation stack already seeds memory with more than shallow summaries.
It stores, at minimum:

### World-side material
- world frame summary
- story engines
- scenario affinities
- world critique lane
- world state vectors
- world contradiction sheet
- world escalation sheet
- meeting affordances

### Campaign-side material
- campaign frame summary
- narrative beats
- hidden architecture
- campaign critique lane
- campaign state vectors
- campaign contradiction sheet
- campaign rescue sheet
- entry frames
- lead web
- lane matrix
- player discovery model

This means a future MemoryHub does not need to guess where these concepts live.
The branch already stores them in a classified way.

---

## 8. What the branch expects from future MemoryHub integration

The current branch would benefit from a future hub that can later add:

- richer ingest pipelines
- document/file aware ingestion
- retrieval policy by role
- role-specific quotas or trust levels
- vector search
- federation across projects

But the branch does **not** require all of that today to remain useful.

The current minimal bridge is already real.

---

## 9. Current limitations

What is not here yet:

- embedding/vector retrieval
- file/document native ingestion pipelines
- cross-project federation
- streaming connector protocols
- role-specific retrieval contracts with separate quota policies

So the current memory layer is intentionally modest, but not fake.

---

## 10. Documentation and manifest surfaces

The current branch also exposes:

- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_generation_mechanism_reference.md`
- `docs/jdr_generator_extraction_roadmap.md`
- `/api/play/memory/connectors`
- `/api/play/generation/docs`

These are the best current discovery surfaces for external integration work.

## NPC dossiers and player-facing character structure

`upsert_actor_biography(...)` no longer has to mean only player biography.
In practice the bridge now routes:

- PC / allied player-facing biographies toward `player_biography`,
- NPC dossiers toward `npc_notes`.

This matters because the generator now carries richer actor payloads:

- per-PC biography frames,
- relationship seeds,
- hidden personal objectives,
- per-NPC world-bound dossiers.

Keeping those materials separated preserves both retrieval quality and privacy discipline.
A hidden personal objective should not be mixed blindly with setting lore, and an NPC’s secret should not be treated like a player note by default.


## New memory implications: private briefings and staged secret disclosure

The memory layer now has to handle more than biographies. In practice, a generated player can now carry:

- biography text,
- player-facing summary,
- private briefing summary,
- hidden objective,
- and a secret-revelation dramatic question.

These do **not** belong in `world_lore`. They remain attached to `player_biography`.

Likewise, campaign-level memory seeding now includes:

- `secretRevelationModel`,
- `relationshipDramaModel`,
- and their audience-facing traces in the campaign documents.

This matters because a later retrieval step can now distinguish:

- world truths,
- scenario pressure,
- NPC dossiers,
- player private handouts,
- and GM-only reveal logic.

That separation is what allows the branch to support rich player secrecy without flattening all memory into one generic note bucket.


## Additional memory implication: table style profile

The campaign memory seed now also stores `tableStyleProfile`. This matters because later retrieval should be able to distinguish between:

- a campaign where dense private asymmetry is an intentional dramatic engine,
- and a campaign where secrets are intentionally light and player-authored openness is the norm.

In practice, this helps memory retrieval avoid re-injecting the wrong assumptions when the GM stack asks for character pressure, private briefing summaries, or retention logic later in play.


## Additional campaign-memory content for player-side governance

The campaign memory seed now also stores:

- `personalHistoryModel`
- `partyAdversityModel`

This matters because later retrieval should be able to distinguish between campaigns where:

- backstory is mostly disabled and present-pressure matters most,
- backstory is heavy and should keep shaping secret or obligation play,
- adversity between PCs is absent,
- adversity is mild and mostly about conflict of interest,
- or adversity is intentionally severe.

Likewise, `player_biography` can now preserve not only biography text, but also enough context to recover the selected biography-submission rule and the player-facing private pressure attached to that actor.

The design rule stays the same: public world truth, campaign hidden structure, player-private asymmetry, and NPC mediation notes should not collapse into one store.


---

## 7. Actor retrieval policy (v129)

The memory bridge now also has a clearer **runtime consumer policy** for AI actors.

This is not a new connector count. It is a new rule about **which collections are searched for which kind of actor**.

### AI PCs

By default, AI player retrieval may use:

- `player_biography`
- `campaign_frame`
- `world_lore`
- `rules_reference`
- `source_material`

This helps long-form AI PCs keep:

- identity continuity,
- private motives,
- relationship memory,
- and personal stakes.

### NPCs

By default, NPC retrieval may use:

- `npc_notes`
- `campaign_frame`
- `world_lore`
- `source_material`

This keeps NPC-specific agenda and mediation material distinct from player-private biography material.

### Why the split matters

The branch now supports separate runtime switches for:

- AI PC retrieval,
- NPC retrieval,
- both,
- or neither.

That matters because the storage/retrieval cost of giving every NPC deeper memory is not necessarily worth it for every table.
The branch now exposes that trade-off honestly instead of hiding it behind one global memory toggle.

## Character rules metadata and memory

The new actor taxonomy and rules-sheet layer do not automatically dump every rule detail into long-term memory.
That is deliberate.

Current rule:

- actor rows carry `rulesProfile`, `rulesSheet`, and `resources` in runtime/session state,
- biography-oriented memory remains focused on `player_biography` and `npc_notes`,
- future passes may selectively persist deeper rule-state or progression state once the character runtime core is more mature.

This keeps memory useful without turning it into an indiscriminate copy of the sheet.
## Runtime-state note

The memory layer is still not the same thing as the runtime compiler.

The branch now also stores a canonical runtime projection in session state (`runtimeRulesKernel`, `actorRuntimeState`). That projection is **not** the deep memory itself. It is a bounded live-state compilation from sheets and current actor state.

This distinction matters:

- memory preserves continuity and retrievable context,
- the runtime kernel preserves safe executable state.

Keeping those layers separate helps avoid a future design mistake where long-form memory, hidden lore, and immediate turn-state all collapse into one opaque blob.


## Runtime turn state note

The new `runtimeTurnState` is not a deep long-term memory layer. It is a short-lived scene runtime surface that can later be summarized into memory when needed, but it should not be confused with the world/campaign/player biography collections.


## Runtime legality trace

The branch now preserves `lastResolution.actionLegality` inside the live session state. This is not a long-term memory collection by itself, but it creates a truthful inspection seam between declared runtime rules and what the table was actually allowed to do at a given moment.

## 8. Poor embedding fallback (v249)

When no embedding provider is configured or when the declared provider is not wired, the memory connector does not block the game.

The active backend is:

```text
poor_embedding_summary_grep_v1
```

It provides:

- classified chunk summaries;
- collection-derived categories;
- keyword indexes;
- grep-style line matches;
- lexical/tag scoring over SQLite entries.

This fallback is not a vector store. It is a transparent degraded mode for low-resource sessions and troubleshooting.

The runtime contract is exposed as `memoryRuntime`, and search results expose `retrieval` plus `fallbackIndex` so the GM/debug UI can explain why something was retrieved.
