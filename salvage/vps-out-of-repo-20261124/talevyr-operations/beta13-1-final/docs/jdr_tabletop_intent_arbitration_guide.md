# JDR runtime — tabletop intent arbitration guide

This pass turns the former “action legality” seam into a broader **paper-compatible arbitration layer**.

The target loop is now:

1. a player states intent in free text,
2. the runtime builds a structured `playerIntent`,
3. the runtime produces an `arbitrationDecision`,
4. the table either resolves immediately or receives a `rollRequest`,
5. a clicked roll becomes a `rollResult`,
6. the runtime completes a `resolutionOutcome`.

## Why this exists

A paper-style table should not force the player to browse a command palette before speaking.

The player’s primary act remains:

- describing what the character tries to do,
- not selecting a CRPG action menu first.

The structured action catalog still exists, but it now behaves as a **secondary runtime aid** rather than as the only meaningful input path.

## Core objects

### `playerIntent`

A compact statement of what the player just tried to do.

Current fields include:

- `actorId`
- `actorName`
- `text`
- `declaredActionId`
- `resolvedActionId`
- `semanticHint`
- `targetActorId`
- `targetActorName`
- `hasExplicitRoll`
- `submittedAt`

### `arbitrationDecision`

A bounded runtime-facing mediation object.

Current fields include:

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

This is intentionally richer than a plain legal/illegal boolean.

### `rollRequest`

When the declaration cannot yet be settled cleanly, the runtime creates a pending roll request.

The request can now carry not only formula and visibility, but also:

- the originating `playerIntent`
- the originating `arbitrationDecision`
- a small `pendingAction` context so resolution can resume after the click

### `rollResult`

When the requested roll is clicked and resolved by the backend, the resulting roll is preserved in the final action resolution payload.

### `resolutionOutcome`

The final outcome object summarizes the scene-facing consequences after the deferred resolution completes.

## Decision statuses

### `can`

The runtime can settle the declaration directly.

Typical cases:

- low-uncertainty free narration,
- already-structured actions,
- explicit quick-roll submission already bundled in the request.

### `cannot`

The runtime has enough information to refuse the declaration cleanly.

Typical reasons:

- blocked by current status,
- target missing or invalid,
- no remaining budget,
- wrong phase.

### `requires_resolution`

The declaration is plausible, but the concrete outcome is still uncertain enough that a bounded roll should settle it.

This is the main paper-compatible deferred path.

### `error`

The runtime cannot arbitrate the declaration reliably.

The goal is to keep the failure surface stable and explicit rather than crash into opaque behavior.

## Determinism note

The decision object now exposes a small determinism explanation.

This does **not** claim formal proof-level determinism.
It simply makes explicit whether the runtime:

- can resolve directly with no extra randomization,
- or prefers to funnel uncertainty into one authoritative backend roll.

## Deferred resolution path

When a free declaration is judged uncertain enough to need a roll:

- the declaration is still logged to transcript,
- the runtime creates a pending `rollRequest`,
- the turn is **not** fully resolved yet,
- clicking the requested roll completes the actual action resolution,
- the final `lastResolution` now includes `playerIntent`, `arbitrationDecision`, `rollRequest`, `rollResult`, and `resolutionOutcome`.

## Frontend implication

The play surface now treats the free-text intent box as the primary path.

The structured action selector remains visible, but it is explicitly presented as an optional aid.
Pending public roll requests remain clickable in the dice tray column.

## Scope of this pass

This pass does **not** claim:

- full natural-language semantic parsing,
- full tactical fiction-position modelling,
- authentication-grade seat permissions,
- a finished human-GM arbitration workstation,
- exhaustive ruleset-specific check inference.

It adds a stable object model and a real deferred intent→roll→resolution seam, while keeping the canonical runtime poor and reusable.

## Free rolls and binding

Public dice visible on the tray now matter as settled table truth.

The backend still authoritatively generates the roll, but once the tray settles, the visible result becomes the public reference used for bound action resolution.

A free public roll can now remain visible yet **unbound** until a matching request exists.
If the dice are wrong, the roll remains visible but does not settle the requested test.

## Public action broadcast

When a player declaration is captured, the table now also receives a lightweight GM-facing broadcast such as:

- a specific action summary when the intent is understood well enough
- or a generic “X attempts an action” line otherwise

This lets the action exist socially at the table before the dice outcome is known.
