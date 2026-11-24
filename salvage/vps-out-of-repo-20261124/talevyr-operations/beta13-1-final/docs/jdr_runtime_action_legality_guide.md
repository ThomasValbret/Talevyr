# JDR runtime action legality guide

This guide explains the legality / cost / targeting layer added on top of the runtime turn flow.

## Why this layer exists

The project now treats the live runtime as a stable kernel that should not break when a new rules module adds a speed boost, a hunger cost, a perk, or a new power.

That means the runtime cannot rely on ad-hoc Python branches such as:

- if vampire power X then change turn logic
- if D20 feat Y then special-case movement
- if horror resource Z then hardcode a new action path

Instead, the runtime validates actions through a canonical layer that only cares about:

- who is acting
- which action tag they are invoking
- which budgets that action spends
- whether a target is required
- whether a status currently blocks it
- whether the actor still has the right budget to pay for it

## Core concepts

### `actionCatalog`
Each actor row inside `runtimeTurnState` now exposes a bounded action catalog.

Each action entry can carry:

- `actionId`
- `label`
- `legal`
- `reasons`
- `costs`
- `targetPolicy`
- `targetPolicyLabel`
- `allowedTargetIds`
- `requiresTarget`
- `requiresText`

This makes the legality of an action visible to both backend logic and frontend controls.

### `currentLegalActionIds`
A compact list of action tags that are legal **right now** for a given actor.

This is useful for:

- UI selectors
- AI turn choice
- debugging
- GM regie

### `lastResolution.actionLegality`
When an action is accepted, the last resolution now preserves the legality payload used to validate it.

This keeps the runtime honest: the table can inspect not only what happened, but also why the action was allowed in the first place.

## Canonical action rules

The legality layer does **not** try to reproduce an exhaustive rules engine for every family.

It instead uses a bounded catalog of canonical action semantics such as:

- `move`
- `attack`
- `search`
- `parley`
- `assist`
- `protect`
- `recover`
- `cast_power`
- `feed`
- `resist`
- `freeform`

Each canonical action declares:

- budget costs (`actions`, `reactions`, `movement`)
- target policy
- whether plain descriptive text is still required

New fiction-rich or system-rich actions can still map into these tags without forcing the runtime to learn a brand new engine.

## Targeting model

The current legality layer supports bounded target policies such as:

- no target
- optional target
- another actor
- self or none
- self or another actor
- any actor or scene

This keeps the action form and the backend aligned without pretending to solve full tactical positioning yet.

## Status blocking

Statuses can now block classes of action without special-casing every ruleset in the turn engine.

Examples:

- `incapacitated` blocks action entirely
- `stunned` blocks action entirely
- `immobilized` blocks movement-heavy actions
- `silenced` blocks speech-heavy actions

This is intentionally bounded and can grow later.

## Why this helps future rules work

If a future power grants extra speed, the rules layer should compile that into:

- extra `movement` budget
- or a temporary status / modifier

If a future feature grants a bonus action, the rules layer should compile that into:

- extra `actions` budget
- or a temporary unlocked action tag

So the runtime does not have to be rewritten whenever a new system or optional module appears.

## Arbitration relationship

The legality layer now sits **under** the broader tabletop intent arbitration layer.

That means:

- legality is still the canonical bounded runtime check,
- but free declarations can now be mediated through `playerIntent` and `arbitrationDecision` before the live turn is finally resolved.

Structured action tags remain useful, but they are no longer treated as the only serious path into runtime play.

## Frontend truth

The `/play` surface now exposes:

- actor selector
- action-tag selector
- target selector
- legality hint / refusal reasons

This gives the runtime a real player-facing seam for action legality without forcing the player to abandon descriptive text.

## Scope of this pass

This pass does **not** implement:

- full tactical positioning
- deep opportunity-attack style logic
- exhaustive equipment legality
- per-system combat sub-engines

It establishes a stable legality layer so richer rule profiles can be added later without breaking the turn flow.
