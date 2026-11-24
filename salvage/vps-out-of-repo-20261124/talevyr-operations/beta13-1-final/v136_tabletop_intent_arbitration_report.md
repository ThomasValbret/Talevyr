# v136 — tabletop intent arbitration report

## Goal

This pass shifts the live play loop closer to paper RPG mediation:

- the player states intent freely,
- the runtime builds a structured arbitration object,
- the runtime can accept, refuse, or defer,
- if deferred, a clickable roll request is created,
- the clicked roll completes the actual runtime resolution.

The intent was **not** to replace the existing canonical runtime kernel.
The kernel remains poor and generic.
The new layer sits above it.

## What was actually implemented

### 1. Structured intent/arbitration objects

A new intent-first runtime seam now exists in `branch_demo/engine.py`:

- `playerIntent`
- `arbitrationDecision`
- `rollRequest`
- `rollResult`
- `resolutionOutcome`

The decision object is richer than `legal / illegal`.
It now exposes at least:

- `status` (`can`, `cannot`, `requires_resolution`, `error`)
- `costPreview`
- `rollRequired`
- `determinismMode`
- `determinismEconomy`
- `dependsOn`
- `notYetSettledBecause`
- `blockedBy`
- `stableErrorCode`
- `mediation`
- `actionLegality`
- `suggestedRoll`

### 2. Preview arbitration endpoint

New endpoint:

- `POST /api/play/sessions/{session_id}/arbitrate-intent`

It returns a structured `playerIntent` + `arbitrationDecision` without mutating the live state.

### 3. Deferred freeform resolution path

`submit_action(...)` now does more than raw legality checking.

For a free declaration, it can now:

- accept directly,
- refuse cleanly,
- or defer resolution into a pending roll request.

When deferred:

- the declaration is still logged to transcript,
- an intent-linked public roll request is created,
- `lastResolution.phase` becomes `arbitration`,
- the actual runtime action is not yet finalized.

### 4. Roll-click completes deferred action

`POST /api/play/sessions/{session_id}/roll`

now does more than tray resolution when the request is intent-linked.

If the pending request contains deferred action context, the clicked roll now:

- resolves the backend-authoritative roll,
- resumes the pending action,
- applies runtime costs/effects,
- updates turn flow,
- writes a final action `lastResolution` containing:
  - `playerIntent`
  - `arbitrationDecision`
  - `rollRequest`
  - `rollResult`
  - `resolutionOutcome`

### 5. Frontend intent-first alignment

`branch_demo_static/play.html` and `play.js` were adjusted so that:

- the free-text box is labelled **Intent**,
- the structured action selector is labelled **Structured aid (optional)**,
- the default selected action aid now prefers `freeform`,
- the pending public roll request block shows intent-linked requests more clearly,
- the dice tray remains the clickable public roll surface.

This does not remove structured action tags.
It demotes them to a secondary aid.

### 6. Docs / manifest update

Added:

- `docs/jdr_tabletop_intent_arbitration_guide.md`

Updated:

- `docs/jdr_runtime_action_legality_guide.md`
- `docs/jdr_table_roll_arbitration_guide.md`
- `branch_demo/generation_manifest.py`

The manifest now exposes:

- runtime mechanism `intent_arbitration`
- document `tabletopIntentArbitrationGuide`

## What was intentionally preserved

- the canonical runtime kernel remains stable and poor;
- v134 legality still exists and still powers structured action validation;
- v135 public/secret roll request behavior still exists;
- existing action-tag-driven tests were preserved;
- reaction windows and turn flow still function.

## What remains partial / intentionally not overclaimed

This pass does **not** claim to have finished full paper-GM arbitration.

Still partial or deferred:

- deeper semantic understanding of arbitrary free text;
- a full fiction-position model;
- authenticated seat-bound permission enforcement for who may click which public request;
- robust GM-only UI for editing/overriding arbitration decisions before issuance;
- exhaustive ruleset-specific inference of best stat / skill / DC;
- strong secret-roll linkage from freeform player declarations (current freeform deferral uses public requests).

The current heuristic is deliberately bounded.
It is sufficient to create a real intent → arbitration → roll request → clicked roll → resolution seam, but it is not a final natural-language GM brain.

## Files changed

- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo/generation_manifest.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `docs/jdr_runtime_action_legality_guide.md`
- `docs/jdr_table_roll_arbitration_guide.md`
- `docs/jdr_tabletop_intent_arbitration_guide.md`
- `tests/test_v136_tabletop_intent_arbitration.py`

## Validation actually executed

### Syntax / static checks

- `python -m py_compile branch_demo/engine.py branch_demo/router.py branch_demo/generation_manifest.py`
- `node --check branch_demo_static/play-assets/play.js`

### Focused tests

- `pytest -q tests/test_v133_runtime_turn_flow.py tests/test_v134_runtime_action_legality.py tests/test_v135_roll_requests_and_secret_gm_rolls.py tests/test_v136_tabletop_intent_arbitration.py`

Result:

- **16 passed**
- **1 non-blocking warning** (`python_multipart`)

### Wider runtime/JDR subset

- `pytest -q tests/test_v106_table_dice_voice_and_sketches.py tests/test_v129_ai_routing_and_actor_rag.py tests/test_v130_scene_speaker_router.py tests/test_v131_rules_systems_and_actor_taxonomy.py tests/test_v132_runtime_rules_kernel.py tests/test_v133_runtime_turn_flow.py tests/test_v134_runtime_action_legality.py tests/test_v135_roll_requests_and_secret_gm_rolls.py tests/test_v136_tabletop_intent_arbitration.py`

Result:

- **37 passed**
- **1 non-blocking warning** (`python_multipart`)
