# v137 — visible roll binding, public action broadcast, and scene flow modes

## Goal

This pass continues the paper-RPG alignment after v135 roll requests and v136 intent arbitration.

The target was **not** a human MJ override console.
The target was to make the live table loop feel more like a real paper table:

- players still declare freely,
- public dice remain visible and meaningful,
- wrong dice do not settle the test,
- the table hears that someone is attempting something before the outcome is known,
- and strict round logic stops contaminating every non-combat scene.

This stays consistent with the earlier v135 roll-request groundwork and the local project convention that LangSuite RPG remains a vertical demo rather than a fresh doctrinal base. 

## What changed

### 1. Public visible rolls can now stay **unbound** until they match a request

`rollArbitration` now keeps:

- `unboundPublicRolls`
- `lastBoundRequestId`

When a player throws public dice freely:

- the result is still rendered on the visible tray,
- the result is still stored as a settled public roll,
- but if no matching request exists yet, the roll is kept as **unbound**.

This means the frontend-visible public result can exist without prematurely resolving the action.

### 2. Automatic roll binding now works in both useful directions

#### A. free roll first, request later

If a player throws the right visible dice first and the runtime later creates the matching request:

- the request can automatically consume the already-visible roll,
- the final action resolution uses that visible tray result as the public reference.

#### B. request first, free roll later

If a request exists and the player throws public dice without clicking the specific pending-request button:

- the backend now tries to match that free roll to the pending request by actor + canonical formula,
- and binds it automatically if it matches.

If the player used the wrong dice:

- the roll remains visible,
- but it does **not** settle the request,
- and the request stays pending.

### 3. Public visible result is now marked as the table reference

For public bound resolutions, `lastResolution.rollResult` is now enriched with:

- `reference: "visible_tray_result"`
- `settledPublicResult`
- `trayEntryId`

This makes the truth contract clearer:

- backend authoritative generation still exists,
- but the **settled visible tray result** is the public reference for the bound resolution.

### 4. Immediate public broadcast of the attempted action

When a declaration is captured, the table now receives a lightweight GM-facing broadcast before full resolution.

The new flow stores and surfaces:

- `tableSync.lastIntentBroadcast`
- `lastResolution.publicActionBroadcast`

The broadcast is:

- **specific** when the semantic hint is understood well enough,
- otherwise **generic** (“X attempts an action”).

This gives the table a social/event layer before the dice outcome is known.

### 5. Scene flow modes now distinguish free play from strict rounds

A first runtime-facing scene-time contract was added:

- `free`
- `structured`
- `round_strict`

Stored on scene state:

- `scene.flowMode`
- `scene.flowLabel`

Mirrored into table sync:

- `tableSync.sceneFlowMode`
- `tableSync.sceneFlowLabel`

Current behavior:

- **free** is the default for normal scenes,
- **structured** is available for pressure scenes such as infiltration/heist-like tags,
- **round_strict** remains for combat-like tags.

The practical runtime effect in this pass is modest but real:

- out-of-order hard warnings are no longer emitted the same way outside strict round scenes,
- the UI can now present focus/turn information without implying that nobody else may speak.

### 6. Frontend `/play` alignment

The play surface was updated to reflect the new truth:

- the declaration button now says **Send declaration** instead of **Send turn**,
- the form includes an `action-turn-indicator`,
- the declaration box changes state depending on scene mode and whether the selected actor currently holds focus,
- table sync now shows:
  - scene flow mode,
  - latest table declaration broadcast,
- the initiative area now shows a scene-flow banner in free/structured play,
- the dice tray hint now explicitly states that wrong visible dice remain visible but unbound.

This keeps the product closer to a paper table and less like a command-menu CRPG shell.

## Files changed

### Backend
- `branch_demo/engine.py`

### Frontend
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/play.css`

### Docs / manifest
- `branch_demo/generation_manifest.py`
- `docs/jdr_scene_flow_modes_guide.md` (new)
- `docs/jdr_generation_mechanism_reference.md`
- `docs/jdr_tabletop_intent_arbitration_guide.md`
- `readme.md`

### Tests
- `tests/test_v137_intent_roll_binding_and_scene_modes.py` (new)

## What is now real

After this pass, the branch really has:

- public roll candidates that can stay visible without immediately counting,
- automatic binding between visible public rolls and matching pending requests,
- visible wrong-dice behavior that does not settle the request,
- immediate table broadcast of the attempted action,
- a first explicit free / structured / strict scene-time distinction,
- a frontend signal that the selected actor may be in focus without locking down table speech.

## What remains intentionally partial

This pass does **not** claim to deliver:

- a full speech-vs-action classifier separating table talk / RP / mechanical intent perfectly,
- authenticated per-seat enforcement for who is allowed to resolve which public request,
- a fully editable scene-mode director,
- advanced opposition math or multi-party contested-roll orchestration,
- a final multiplayer portal with hardened secrecy and anti-cheat semantics.

The current binding logic is also intentionally conservative:

- it matches on actor + canonical formula,
- not yet on richer semantic equivalence or rule-family-aware roll families beyond the current bounded scope.

## Validation executed

### Syntax / static checks
- `python -m py_compile branch_demo/engine.py branch_demo/router.py branch_demo/runtime_kernel.py`
- `node --check branch_demo_static/play-assets/play.js`

### Focused runtime subset
- `tests/test_v133_runtime_turn_flow.py`
- `tests/test_v134_runtime_action_legality.py`
- `tests/test_v135_roll_requests_and_secret_gm_rolls.py`
- `tests/test_v136_tabletop_intent_arbitration.py`
- `tests/test_v137_intent_roll_binding_and_scene_modes.py`

Result:
- **20 passed**
- **1 warning non-blocking** (`python_multipart`)

### Wider branch subset
- `tests/test_v118_world_foundry_and_campaign_scaffold.py`
- `tests/test_v119_world_axes_and_story_architecture.py`
- `tests/test_v120_world_complexity_and_docs.py`
- `tests/test_v121_world_critique_and_documents.py`
- `tests/test_v122_multi_entry_and_lead_web.py`
- `tests/test_v123_generation_docs_and_reference.py`
- `tests/test_v124_character_structure_and_retention.py`
- `tests/test_v125_secret_briefings_and_relationship_arcs.py`
- `tests/test_v126_style_sensitive_character_pressure.py`
- `tests/test_v127_character_governance_and_adversity.py`
- `tests/test_v128_server_instance_and_installer.py`
- `tests/test_v129_ai_routing_and_actor_rag.py`
- `tests/test_v130_scene_speaker_router.py`
- `tests/test_v131_rules_systems_and_actor_taxonomy.py`
- `tests/test_v132_runtime_rules_kernel.py`
- `tests/test_v133_runtime_turn_flow.py`
- `tests/test_v134_runtime_action_legality.py`
- `tests/test_v135_roll_requests_and_secret_gm_rolls.py`
- `tests/test_v136_tabletop_intent_arbitration.py`
- `tests/test_v137_intent_roll_binding_and_scene_modes.py`

Result:
- **77 passed**
- **1 warning non-blocking** (`python_multipart`)
