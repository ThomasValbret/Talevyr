# Graphwrite-RPG v295 — Open Scene Affordances & Optional Threads

## Added

- `branch_demo/scene_affordances.py`:
  - bounded live scene-affordance runtime;
  - affordances derived from prepared scene, world coherence, ambient detail, player-created consequences and prior GM narration;
  - stable detail identity when a player names or revisits an initially generic detail;
  - bounded optional-thread lifecycle;
  - same-call hidden GM disposition metadata, stripped before public display;
  - narrative-length targets by play mode and generation-cost profile.
- Reproducible three-mode QA campaign:
  - `qa/jdr_open_scene_affordance_playtest.py`;
  - `qa/jdr_open_scene_affordance_analyzer.py`;
  - `qa/render_v295_open_scene_transcripts.py`;
  - `qa/run_v295_open_scene_campaign.sh`.
- Shipped JSON evidence and readable transcripts under `qa/artifacts/v295/`.
- Eleven dedicated v295 tests.

## Changed

- Automatically generated rich games now request substantial 2–4 paragraph GM beats rather than a dominant short paragraph plus a mandatory invitation.
- GM prompts expose several compatible possibilities from:
  - the active scene;
  - world structure and institutions;
  - consequences created by player actions;
  - optional ambient or emergent details.
- The GM no longer has to close every beat with a question. A changed situation, dialogue, accessible route, unresolved detail or non-exclusive invitation can hand play back to the table.
- A noticed anomaly is not automatically a clue or side quest. It may remain texture, receive a local explanation, connect to existing preparation, be deferred, or become a bounded optional thread after repeated player attention.
- Optional-thread promotion is pacing-aware. Under pressure or at a climax, a thread may be registered as dormant rather than immediately foregrounded.
- Once promoted, subsequent deepening no longer erases the promotion provenance.
- Modern automatically generated games allow larger validated GM outputs; historical/library sessions preserve the compact v279 prompt and validation behavior unless explicitly opted in.
- Version bumped to `0.2.95`.

## Fixed

- Explicit player attention could bind to a generic high-frequency consequence record instead of the concrete scene detail being named.
- Repeated attention to an ambient detail could create a second consequence record instead of preserving the original detail identity.
- A promoted detail could later be downgraded to `deepened` while its optional thread still existed.
- The opportunity directive contract was appended to legacy prompts even when the scene-affordance policy was disabled.
- Rich GM output could be rejected by historical hard limits and fall through to a short fallback.
- GM paragraph normalization could collapse intentional paragraph breaks.
- Structured AI action-protocol boilerplate could be mistaken for repeated player interest and promote a detail without genuine table attention.

## QA snapshot

- v295 dedicated: **11 passed**.
- v277–v295 modern block: **193 passed**.
- historical supported block: **102 passed, 1 previously quarantined helper deselected**.
- scripted open-scene campaign: **36 turns, 36 GM beats, 0 stalls**.
- mean scripted GM beat: **227.0 words** versus **117.4** in the v294 fixtures (**1.93×**).
- details represented: **109**;
- details promoted to optional threads: **3**;
- details deliberately left unpromoted: **106**;
- hidden directive leaks: **0**.

## Proof boundary

The long playtests use a scripted, instrumented provider. They verify runtime contracts, prompt routing, bounded optional-thread behavior and non-regression. They do not claim that an arbitrary real model will produce equally strong prose or good human play without further model-specific and human evaluation.
