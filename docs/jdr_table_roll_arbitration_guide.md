# JDR runtime — table roll arbitration guide

## Purpose

This layer keeps the project closer to a paper tabletop flow:

1. the player describes what the character attempts,
2. the GM decides whether a roll is needed,
3. the backend resolves the dice authoritatively,
4. the result is rendered either on the public table tray or inside the GM-only secret roll log.

The action-tag catalog still exists as a bounded runtime aid, but it is no longer the only meaningful path. The roll-request layer restores a more convivial and participatory loop.

## Main concepts

### Free declaration stays primary

Players can still type what they do in natural language. The runtime does not force the interaction into a CRPG-style button grid.

### Roll requests

The GM-facing shell can now create a roll request with:

- actor
- formula
- label
- visibility (`public` or `secret_gm`)
- optional reason
- optional difficulty / stat / skill hints

A public roll request is visible in the selected actor view and can be resolved by clicking the dedicated roll button.

### Public vs secret rolls

Public rolls:

- go to the visible dice tray,
- can be added to visible history,
- support a convivial “the player clicks to roll” loop.

Secret GM rolls:

- do **not** appear on the public tray,
- do **not** add a public history line,
- are stored in GM regie only (`rollArbitration.secretHistory`).

This is useful for antagonist perception checks, hidden awareness, concealed resistance, and other classic paper-RPG secret checks.

## Runtime data

The session now carries a dedicated `rollArbitration` structure:

- `pendingRequests`
- `secretHistory`
- `lastPublicRequestId`
- `lastSecretRequestId`

## API surfaces

### Create a roll request

`POST /api/play/sessions/{session_id}/roll-request`

### Resolve a public or secret request

`POST /api/play/sessions/{session_id}/roll`

This endpoint can still accept a direct manual roll, but it can now also resolve a stored request through `requestId`.

## Frontend surfaces

The play shell now exposes:

- a visibility selector on the dice block,
- a **Request roll** button,
- a pending public roll-request list,
- the existing animated dice tray for visible table rolls.

## Intent-linked requests

Public roll requests can now be born directly from a free player declaration.

When that happens, the pending request may carry:

- the originating `playerIntent`,
- the originating `arbitrationDecision`,
- the deferred action context that the runtime must resume after the roll is clicked.

This is what lets the project keep a tabletop declaration-first loop without abandoning backend-authoritative dice.

## Current limits

This pass intentionally opens the pipeline without claiming a final arbitration engine.

What already exists:

- visible player-triggered public rolls,
- GM-requested secret rolls,
- backend-authoritative resolution,
- distinct public and secret presentation paths.

What remains for later:

- a richer GM arbitration decision object,
- seat/auth-bound permission checks,
- optional “request clarification” or “roll not required” flows,
- stronger integration with intent-first narration.
