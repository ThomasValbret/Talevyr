# Changelog — Graphwrite-RPG v279 Behavioral Economy & Pacing

## Added

- `branch_demo/behavior_policy.py` with explicit direct/legacy gameplay orchestration policies.
- Hybrid single-pass clarification mode with conservative local triage.
- Structured semantic clarity parser using speaker-visible/shared context only.
- Direct addressed-character conversation route.
- Conversation-specific output validator that permits natural questions without granting rules/world authority.
- Compact GM hidden-prep projection.
- Deterministic model-call economy probe: `qa/jdr_behavior_economy_probe.py`.
- Seven v279 regression/behavior tests.

## Changed

- Default clarification is now `hybrid_single_pass` instead of the v276 two-stage chain.
- Clear utterances skip clarification provider calls.
- Obviously unusable deictic utterances ask for repetition without a provider call or turn spend.
- Short context-dependent references use at most one semantic clarity generation (plus an optional format-repair attempt only if malformed).
- Explicitly addressed AI PCs/NPCs answer without an automatic GM echo.
- Ambient, non-addressed roleplay no longer selects an arbitrary AI character as an additional responder.
- Normal GM action resolution uses one composite GM presenter generation by default.
- Full stale `scenarioFrame` is no longer copied into every live GM user prompt; current prep is projected compactly.
- Frontend launch defaults expose the new policies.
- Historical behavior-specific tests explicitly request legacy policy rather than constraining current defaults.
- Version bumped to `0.2.79`.

## Preserved

- `legacy_two_stage` clarification.
- `layered_legacy` GM pipeline.
- `gm_then_responder_legacy` conversation mode.
- Manual GM overlay/recovery behavior.
- v277 authority and OCC semantics.
- v278 durable provider effect semantics.
- All deterministic rules and canonical state transitions.

## Deferred deliberately

- Automatic AI-turn progression until a server-authoritative automation owner/lease exists.
- Removal of large runtime policy builders: measured local CPU cost is small relative to model latency.
- Long-term memory redesign and deeper character-agent policies.
