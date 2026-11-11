# JDR v251 — Real launch preparation progress guide

## Purpose

v250 added a theatrical waiting-room progress rail. v251 keeps the ambience, but prevents the rail from becoming fake telemetry.

The progress bar now answers a concrete question:

```text
What is already generated, what is merely awaiting table validation, and what still blocks the first scene?
```

## Backend contract

`lobby.launchCorridor` keeps the previous `launch_corridor_v2` version for compatibility, but now adds a truth layer:

```json
"progressTruth": {
  "version": "launch_preparation_truth_v1",
  "percent": 72,
  "completedCount": 8,
  "totalCount": 12,
  "remainingCount": 4,
  "blockingRemainingCount": 1,
  "generationDoneCount": 6,
  "generationRemainingCount": 0,
  "canOpenScene": false
}
```

The visible steps are no longer only phase labels. They are task rows, with:

- `id` — stable task identifier;
- `kind` — `technical_gate`, `generation`, `table_gate`, or `handoff`;
- `status` — `done`, `active`, `pending`, or `skipped`;
- `blocksOpening` — whether this item prevents the first scene if still incomplete;
- `facts` — compact runtime evidence;
- `remainingDetail` — what is actually missing.

## Real tracked tasks

The launch corridor now tracks at least:

- provider route / MJ IA gate;
- world context availability;
- ruleset availability;
- compiled scenario plan;
- generated cast / NPCs;
- memory seed / embedding fallback readiness;
- opening scene frame and beat seed kit;
- world vote / validation;
- rules vote / validation;
- player join and character finalization;
- ready check;
- scene handoff.

## Ambience remains, but as decoration

The rail still shows thematic wording adapted to scenario tone, such as:

- création du monde;
- polissage de l’histoire;
- habillage des PNJ;
- noyautage du gouvernement;
- entraînement des troupes auxiliaires;
- recharge des réservoirs de la navette.

But those labels decorate real task rows. The actual progress percent is computed from task completion, not from a hard-coded phase percentage.

## Frontend behavior

The launch room now displays:

- percent ready;
- completed task count;
- generation remaining count;
- blocking items before scene;
- a short list of what remains;
- per-step status and whether the step blocks scene opening.

The host can still click phase steps to advance the corridor, but the visual meaning is now tied to backend state.

## Limits

This is not a true async generation queue. In the current branch, most world/scenario/cast preparation is still synchronous during `/api/play/bootstrap`. v251 makes that reality visible instead of pretending that the waiting-room rail is measuring hidden model work.

Future work can attach actual async jobs to the same `progressTruth` contract without changing the frontend semantics.

## Validation

Covered by:

- `tests/test_v251_launch_progress_real_generation_truth.py`
- previous corridor tests v245, v246, v247, v249, v250
