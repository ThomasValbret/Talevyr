# Graphwrite-RPG v296 — Inter-Scene World Persistence

## Added

- `branch_demo/world_continuity.py` with:
  - canonical campaign clock;
  - scene ledger and stable scene sequence;
  - location persistence and revisit reconstruction;
  - persistent/lingering/transient scene-element lifetimes;
  - optional-thread survival across scenes;
  - NPC location, presence and bounded off-screen action;
  - prepared-front bounded off-screen progression;
  - world-memory influence ingestion and expiry;
  - public-safe and GM continuity projections.
- Authoritative scene-transition API:
  - `POST /api/play/sessions/{session_id}/scene/transition`;
  - capability, command-ID and expected-revision enforcement;
  - `GET /api/play/sessions/{session_id}/world-continuity` safe projection.
- GM-regie transition controls for location, elapsed minutes, objective, danger and reason.
- Live table continuity display for clock, scene number, present NPCs, persistent elements and last transition.
- Transcript classification for `inter_scene_transition_frame`.
- Reproducible multi-scene QA:
  - `qa/jdr_inter_scene_persistence_playtest.py`;
  - `qa/jdr_inter_scene_persistence_analyzer.py`;
  - `qa/render_v296_inter_scene_transcripts.py`;
  - `qa/run_v296_inter_scene_campaign.sh`;
  - artifacts and transcripts under `qa/artifacts/v296/`.
- Thirteen dedicated v296 tests.

## Changed

- GM prompts receive a bounded inter-scene continuity frame only after a real scene boundary.
- Scene transitions archive the prior scene, advance game time, perform bounded background activity and reconstruct the destination before resetting the turn loop.
- Player-caused location/world changes can survive and influence later scenes.
- Revisited places reuse canonical location state instead of defaulting to stable/accessible.
- Current NPC presence derives from continuity location state rather than treating every NPC as globally available.
- Same-location elapsed-time transitions are described as scene continuation, not as a false departure/return.
- Public location-state narration uses human-facing descriptions rather than internal `condition=` / `accessible=` fragments.
- Version bumped to `0.2.96`.

## Fixed

- Persistent v295 details and optional threads were not reliably reconstructed after leaving and returning to a place.
- Ambient details could remain indefinitely because no game-time expiry contract existed.
- A revisit could implicitly overwrite a prior canonical destroyed/sealed/inaccessible location state with default values.
- Scene changes had no single durable campaign clock or archived-scene ledger.
- NPCs and fronts had no bounded off-screen transition seam.
- Hidden front drives/background events could have been conflated with public transition text; projections now separate public and GM material.
- A same-location scene shift incorrectly incremented revisit/visit metrics and could say “you return” without leaving.
- Adding continuity to the normal GM prompt initially exceeded the v279 prompt budget in the opening scene; the frame is now omitted until continuity has actually begun.

## QA snapshot

```text
v296 dedicated                  13 passed
v277–v286 modern block         103 passed
v287–v296 modern block         103 passed
historical supported block       102 passed, 1 known helper deselected
multi-scene QA                   3/3 cases ok
all retained v279–v296 probes      ok
real HTTP smoke                    ok on Graphwrite-RPG 0.2.96
```

Campaign artifacts cover:

```text
15 scenes
12 transitions
4500 aggregate game minutes
24 bounded front advances
14 bounded NPC off-screen actions
3/3 returns to origin
0 extra provider calls
```

## Proof boundary

The multi-scene campaigns are deterministic structural fixtures. They prove the continuity contracts and privacy boundary, not subjective narrative quality, model-specific world simulation or human preference.
