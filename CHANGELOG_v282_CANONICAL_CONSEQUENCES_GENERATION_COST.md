# Graphwrite-RPG v282 — Canonical Consequences & Generation Cost Control

- Bumped Graphwrite-RPG to `0.2.82`.
- Added `branch_demo/canonical_consequences.py` with seven typed consequence families:
  `commitment`, `possession`, `injury`, `clue`, `relationship`, `npc_status`, `location_state`.
- Consequences write through the v281 canonical timeline/fact store and preserve version/supersession history and role-scoped visibility.
- Added deterministic hooks for resolved health/harm, inventory state and social relationship shifts; these require no model call.
- Added authoritative API support for explicit consequence commits and role-scoped reads.
- Added same-call GM consequence proposals. Structured metadata is separated from public prose before output normalization.
- Balanced/Rich profiles can auto-commit only shared, structurally valid proposals with an exact evidence phrase grounded in the current public GM response; commitments may also ground in the player's own current promise. Attempted physical actions cannot prove world-state changes. Private/scoped, ungrounded or malformed proposals remain pending.
- Added `branch_demo/generation_cost.py` with `economy`, `balanced`, `rich` and `custom` policies split between pre-game, live play and canonicalization.
- Cost controls affect provider-task availability, call ceilings, requested output-token ceilings, per-role output caps, retry ceilings, timeout scaling and same-call consequence enrichment.
- Switching a named profile during play loads that preset from a clean base while preserving already-consumed usage.
- Added launch and live-regie profile controls plus honest usage display. No monetary price or exact input-token usage is claimed.
- Added `qa/jdr_consequence_cost_probe.py` and 14 v282 tests.
- Final validation: 103 historical/security/privacy tests green; 48 v277-v282 tests green; v279-v282 probes green; real HTTP smoke green on Graphwrite-RPG `0.2.82`.
