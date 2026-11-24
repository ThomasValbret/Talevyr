# Changelog — Graphwrite-RPG v280

## Longitudinal Character Agency & Branch Fidelity

- Bumped product version to `0.2.80`.
- Preserve behavioral/private character fields during actor normalization (`biography`, `privateObjective`, `secret`, private briefing/handout, revelation/relationship/social fields).
- Use already-materialized per-actor companion/NPC prompt kits instead of always falling back to the generic director prompt.
- Add `actorBehaviorRuntime` containing only short public choice trajectories.
- Add default independent companion agency and diversity cues without adding critic/planner model calls.
- Allow refusal, hesitation and counter-proposal as normal AI-PC behavior.
- Disable implicit companion support / NPC pressure double-actions by default (`backgroundActorEffects=turn_owned_only`).
- Preserve old ambient effects behind `ambient_legacy`.
- Add GM branch fidelity (`follow_player_branch`) and consequence commitment (`commit_consequence`) to the one-call direct MJ pipeline.
- Harden player projection against private objective/secret copies inside derived memory/context summaries.
- Avoid over-redacting public actor/seat IDs or the viewer's own private character state.
- Add `tests/test_v280_longitudinal_character_agency.py` (8 tests).
- Add `qa/jdr_longitudinal_behavior_probe.py` and wire it into the JDR release gate.
- Preserve v279 economy invariant: one direct companion response / one direct GM generation in the representative paths.
