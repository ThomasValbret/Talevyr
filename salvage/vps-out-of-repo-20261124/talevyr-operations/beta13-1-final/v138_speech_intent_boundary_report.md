# v138 — speech / intent boundary report

## Goal

This pass continues the tabletop-first branch after v137.

The target was to make the text/vocal loop feel more like a paper RPG by separating:

- free table talk,
- spoken roleplay lines,
- and true mechanical intent.

The purpose was **not** to add a human GM control console.
The purpose was to stop the runtime from treating every player line as if it were already a mechanical action.

## What changed

### 1. Structured expression classification

`branch_demo/engine.py` now classifies a player submission into one of three classes:

- `table_talk`
- `roleplay_utterance`
- `declared_intent`

This classification is attached to `playerIntent` as:

- `expressionClass`
- `mechanicalIntent`
- `deliveryMode`

### 2. Non-mechanical speech path

When a line is classified as `table_talk` or `roleplay_utterance`, the backend now:

- accepts it,
- shares it immediately in public history,
- updates `tableSync.lastVisibleExpression`,
- records a `lastResolution.phase = "utterance"`,
- and does **not** spend action budgets or advance the turn.

This means speaking and acting are no longer forced into the same bucket.

### 3. Mechanical intent remains routed through arbitration

`declared_intent` still goes through the existing tabletop mediation path:

- `playerIntent`
- `arbitrationDecision`
- optional roll request
- visible tray binding if the correct public roll already exists
- action resolution

So the pass refines the boundary without discarding the v136/v137 work.

### 4. Reaction-window safety fixed for speech

A meaningful bug was corrected during this pass:

- previously, a simple speech line could still be blocked when a reaction window was open,
- because the guard ran before classification.

This pass moves the logic so that the reaction-window block only applies to **mechanical intent**, not to ordinary speech.

### 5. Table sync now exposes visible expression state

`tableSync` now carries `lastVisibleExpression`.

This is distinct from `lastIntentBroadcast`:

- `lastIntentBroadcast` stays focused on mechanical declarations,
- `lastVisibleExpression` can reflect speech or action declarations.

### 6. Frontend composer hint

The play shell now gives a lightweight local hint in the declaration box:

- detected as table talk,
- detected as spoken roleplay,
- detected as declaration.

This is **not** authoritative runtime truth.
It is only a UX aid so the user understands what the backend is likely to do.

The submit button text also adapts accordingly:

- `Send table talk`
- `Speak line`
- `Send declaration`

### 7. Documentation / manifest

Added:

- `docs/jdr_speech_intent_boundary_guide.md`

Updated:

- `branch_demo/generation_manifest.py`

The generation/docs manifest now exposes:

- `speech_intent_boundary`
- `speechIntentBoundaryGuide`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/play.css`
- `docs/jdr_speech_intent_boundary_guide.md`
- `tests/test_v138_speech_intent_boundary.py`

## What is now real

After this pass, the runtime can honestly distinguish:

- a player coordinating out of character,
- a player speaking in character,
- and a player actually attempting something the rules should resolve.

That keeps the product closer to paper play and reduces CRPG drift.

## What remains intentionally partial

This pass does **not** claim to solve:

- perfect understanding of all natural-language speech acts,
- all social actions that drift from “speech only” into “mechanical pressure”,
- authenticated multiplayer seat routing,
- or a full voice-native protocol.

The classification is deliberately conservative.
If the line looks like a real attempt, the system still treats it as `declared_intent`.

## Validation executed

### Static checks

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/router.py branch_demo/generation_manifest.py`
- `node --check branch_demo_static/play-assets/play.js`

### Targeted runtime subset

Passed:

- `tests/test_v133_runtime_turn_flow.py`
- `tests/test_v134_runtime_action_legality.py`
- `tests/test_v135_roll_requests_and_secret_gm_rolls.py`
- `tests/test_v136_tabletop_intent_arbitration.py`
- `tests/test_v137_intent_roll_binding_and_scene_modes.py`
- `tests/test_v138_speech_intent_boundary.py`

Result:

- **24 passed**
- **1 warning non-blocking** (`python_multipart`)
