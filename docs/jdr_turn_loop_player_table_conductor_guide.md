# JDR v259 — Turn loop player-table conductor

v259 continues the live game logic after the table handoff repair. The goal is not to build a full tactical engine; it is to make the current tabletop loop legible and operable from `/table`.

## Principle

The live table must always show:

- who currently holds the turn;
- whether the table is waiting for an action, a reaction, a pending roll, or a closed scene;
- whether the current seat can act or react;
- whether an AI/NPC step can be advanced without reopening the cockpit;
- whether the current player can explicitly pass their turn.

The turn loop remains paper-first: players can still speak and coordinate, but the mechanical handoff is visible.

## Backend contract

`branch_demo.engine` now builds a `turnLoop` frame with version:

```text
turn_loop_v1
```

It is exposed through:

- `GET /api/play/sessions/{session_id}/view`
- `GET /api/play/sessions/{session_id}/sync`

Core fields:

- `round`
- `turnCursor`
- `phase`
- `sceneStatus`
- `activeActorId`
- `activeActorName`
- `activeActorKind`
- `activeActorBucket`
- `viewerIsActive`
- `viewerCanAct`
- `viewerCanReact`
- `pendingRollCount`
- `viewerPendingRollCount`
- `reactionOpen`
- `requiredNext`
- `hint`
- `canAdvanceAiNow`
- `canSkipViewerTurn`
- `canSkipViewerReaction`
- `turnOrder`

## New explicit skip endpoint

A new route exists:

```text
POST /api/play/sessions/{session_id}/turn/skip
```

Payload:

```json
{
  "actorId": "actor_id",
  "reason": "passe son tour et garde sa position."
}
```

Rules:

- only works in `in_play`;
- only works while the scene is active;
- refuses to skip while a reaction window is open;
- refuses to skip while a pending roll request exists;
- refuses if a non-active actor tries to skip the current turn;
- advances the runtime turn explicitly;
- logs a visible table event rather than silently moving the cursor.

## Frontend surface

`/table` now contains a **Tour de jeu** card with:

- current round and phase;
- active actor / active display name;
- next required step;
- turn order strip;
- button `Faire avancer IA/PNJ`;
- button `Passer mon tour`;
- button `Passer la réaction`.

The buttons are disabled unless the backend `turnLoop` says the action is valid.

## What this does not do yet

- It does not implement a full combat UI.
- It does not stream live turn events through SSE.
- It does not yet provide a human GM override panel on `/table`.
- It does not force strict silence outside a player turn; it only makes mechanical turn ownership explicit.

## Files touched

- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo_static/table.html`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v259_turn_loop_player_table_conductor.py`
- `docs/jdr_lab_notebook.md`
