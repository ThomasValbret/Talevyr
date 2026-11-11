# v161 — NPC runtime schemas, helpers, tests, and docs report

## Scope

This pass implements the v161 NPC runtime layer for the JDR demo branch:

- exact runtime helpers for NPC normalization and live state
- light relational memory
- NPC revisit framing
- NPC promotion logging
- engine integration points
- dedicated tests
- documentation increments

## Added

### Runtime module

- `branch_demo/npc_runtime.py`

Provides:

- template normalization (`npcTemplate`)
- live frame construction (`npcFrame`)
- revisit emission (`npcRevisitFrame`)
- promotion logging (`npcPromotionLog`)
- light relation memory updates
- runtime bundle summary for debug

### Tests

- `tests/test_v161_npc_runtime_schemas.py`

Covers:

- legacy template normalization
- bootstrap attachment of normalized templates and NPC frames
- relation-memory update on addressed interaction
- revisit-frame emission across scene changes
- promotion from `figure` to `secondary` to `major`
- live NPC patch/frame sync in regie
- manifest/debug/docs exposure

### Documentation

- `docs/jdr_npc_runtime_schemas_guide.md`

Incremented:

- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `branch_demo/generation_manifest.py`

## Engine integrations

Integrated in `branch_demo/engine.py`:

- session bootstrap now ensures NPC runtime state
- GM regie exposes frame-derived NPC runtime fields
- table exposition can surface `npcMemoryText` / `npcMemoryKind`
- live NPC patch keeps `npcFrame` synchronized
- interactions addressed to NPCs update relation memory even when the utterance is socially gated and deferred to arbitration
- debug endpoint exposes `npcRuntime`

## Validation

### Syntax

Passed:

- `python -m py_compile branch_demo/npc_runtime.py branch_demo/engine.py branch_demo/generation_manifest.py tests/test_v161_npc_runtime_schemas.py`

### Targeted tests

Passed:

- `pytest -q tests/test_v161_npc_runtime_schemas.py`

Result:

- `7 passed`
- `1 warning` (`python_multipart` pending deprecation warning upstream)

### Nearby regression subset

Passed:

- `pytest -q tests/test_v160_lightweight_world_memory.py tests/test_v159_proactive_world_beats.py`

Result:

- `8 passed`
- `1 warning` (`python_multipart`)

## Notes

Two design choices were made explicit during implementation:

1. An addressed utterance can still require social arbitration.
   The runtime now updates NPC relation memory on that contact anyway, because the NPC has been re-engaged in fiction even if the mechanical outcome is deferred.

2. Promotion must survive frame rebuilds.
   The runtime preserves promoted simulation tiers when the engine refreshes `npcFrame` from actor + template state.
