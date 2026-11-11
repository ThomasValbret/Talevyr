# Changelog — v289 Tactical Cooperation

- Added `branch_demo/tactical_cooperation.py` and `tactical_cooperation_v1` runtime.
- Added bounded one-shot tactical edges with provenance and round expiry.
- `Assist` now grants a real +2 next-check benefit to its target in Graphwrite Adventure.
- `Protect` grants a targeted defensive/resist edge rather than a generic passive bonus.
- Successful/failed `Maneuver` and `Sneak` can create favorable/exposed position.
- Combined tactical modifiers are capped at ±3.
- Existing edges are folded into the current roll proposal and GM narrative/ruling prompt.
- Edges are consumed by the next relevant check; `waive` does not consume them.
- Added canonical `tactical_cooperation` events for resolved support/position effects.
- Player/private views now expose current tactical edges; GM regie summary exposes active-actor edges.
- Structured AI action prompts now include current own/ally edges and coordination guidance in the same model call.
- Graphwrite Freeform explicitly keeps cooperation fiction-first.
- Added 9 v289 tests and `qa/jdr_tactical_cooperation_probe.py`.
- Updated release gate with v289 contracts/probe.
- Version bumped to `0.2.89`.
