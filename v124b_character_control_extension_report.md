# LangSuite JDR branch — v124 continuation report

## Scope of this continuation

This continuation deepens the earlier v124 world/scenario pass with a more explicit **player-facing character control layer**.
The focus is on table structures where:

- characters may be **pregenerated**,
- those pregenerated sheets may be **imposed**,
- PCs may already **know each other** before the scenario,
- PCs may carry **hidden objectives**,
- and those parameters remain a **choice surface** rather than a forced mode.

The implementation keeps the existing split between:

- world generation,
- campaign generation,
- character generation,
- runtime lobby/session control,
- and classified memory.

## What changed

### 1. Campaign-level character control model

`branch_demo/campaign_studio.py` now produces an explicit player-facing structure:

- `playerCharacterFrame`
- `partyRetentionModel`

The character frame models:

- `characterProvisionMode`
  - `player_selected`
  - `pregenerated_offered`
  - `pregenerated_imposed`
- `characterAuthorshipMode`
  - `player_authored_only`
  - `ai_assisted_partial`
  - `ai_assisted_background_only`
  - `ai_full_biography`
  - `hybrid_prompted`
- `partyKnowledgeMode`
  - from strangers to imposed prior ties
- `secretObjectiveMode`
  - none / optional / curated private
- `parameterAuthorityMode`
  - manager choice / player vote / random table draw

These values are reflected in the campaign preview and the document bundle, rather than being hidden as internal flags.

### 2. Pregenerated / imposed PC support

`branch_demo/characters.py` now supports applying a structured player frame onto live player rows.
This includes:

- biography payload generation even when players choose their own stats,
- suggested or imposed background material,
- prior links between PCs,
- private motives and revealable secrets,
- sheet-policy messaging for table use.

The generator distinguishes PCs from NPCs semantically:

- PCs preserve agency, secrecy, partial authorship, and reveal timing,
- NPCs privilege world coherence, scenario entanglement, and GM mediation value.

### 3. Prior ties and hidden objectives

The player biography system now supports:

- pre-existing PC-PC ties,
- starting relational texture,
- hidden or private objectives,
- reasons to enter and remain in the scenario,
- and group cohesion that is not limited to the opening hook.

This is particularly useful for horror / mythic investigation play, where pre-attached PCs and asymmetrical knowledge often create stronger roleplay.

### 4. Runtime lobby governance

`branch_demo/engine.py` and `branch_demo/router.py` were extended so staged sessions can expose and resolve votes for:

- `characterProvisionMode`
- `characterAuthorshipMode`
- `partyKnowledgeMode`
- `secretObjectiveMode`
- `parameterAuthorityMode`

This means the table can decide whether character control is:

- imposed by the manager / GM,
- chosen by players,
- or derived from a vote-based setup.

The selected result is then re-applied to live human actor rows before play starts.

### 5. NPC dossier continuity

NPC generation remains enriched with world-dependent dossier material and is now kept compatible with the new biography persistence rules.

### 6. Classified memory persistence

`branch_demo/memory_cluster.py` was corrected so biography persistence is routed by actor kind:

- player biographies -> `player_biography`
- NPC biographies -> `npc_notes`

This avoids collapsing all biographies into one player-only memory channel.

### 7. Manifest and documentation truth

`branch_demo/generation_manifest.py` and the JDR docs were extended to describe:

- the player character frame,
- runtime character-control selection,
- pregenerated/imposed character regimes,
- and party retention as an explicit model.

## Files changed in this continuation

- `branch_demo/characters.py`
- `branch_demo/campaign_studio.py`
- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo/memory_cluster.py`
- `branch_demo/generation_manifest.py`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_generation_mechanism_reference.md`
- `docs/jdr_memory_connector_roadbook.md`
- `tests/test_v124_character_structure_and_retention.py`

## Validation

### Compilation

Validated with Python compilation on the touched modules.

### Focused tests

- `tests/test_v124_character_structure_and_retention.py`

Result:

- **4 passed**

### Broader regression subset

Validated with:

- `tests/test_v118_world_foundry_and_campaign_scaffold.py`
- `tests/test_v119_world_axes_and_story_architecture.py`
- `tests/test_v120_world_complexity_and_docs.py`
- `tests/test_v121_world_critique_and_documents.py`
- `tests/test_v122_multi_entry_and_lead_web.py`
- `tests/test_v123_generation_docs_and_reference.py`
- `tests/test_v124_character_structure_and_retention.py`

Result:

- **26 passed**
- **1 non-blocking warning** (`python_multipart` pending deprecation warning)

## What remains intentionally deferred

This continuation does **not** yet attempt to build:

- a full dramatic scene planner for secret revelation timing,
- per-player hidden briefing delivery UX beyond existing runtime/state surfaces,
- or a full long-horizon interpersonal evolution simulator.

The current pass establishes the right structural hooks so those can be added later without rewriting the generation stack.
