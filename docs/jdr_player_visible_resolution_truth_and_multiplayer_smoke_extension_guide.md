# JDR player-visible resolution truth and multiplayer smoke extension guide

## Goal

This pass keeps the cockpit frozen and moves the next useful work to the ordinary multiplayer table.

The player-facing problem is simple:

- free dice may be thrown for fun and stay non-consequential,
- requested MJ/AI dice are consequence-bearing,
- after a requested roll is answered, every player needs a small visible truth that says the roll was actually taken into account.

The table should not need the cockpit to understand this.

## What changed

### 1. Player-facing resolution truth

The backend now builds a compact `tableResolutionTruth` object from `lastResolution`.

It is exposed in:

- `GET /api/play/sessions/{session_id}/view`
- `GET /api/play/sessions/{session_id}/sync`

This object is deliberately table-facing. It is not a cockpit surface and does not expose secret GM roll details.

It distinguishes, among other cases:

- no resolution yet,
- free visible roll with no consequence,
- requested roll resolved,
- action/reaction resolved,
- secret GM resolution hidden from the player surface.

### 2. Roll resolution now mutates table sync

A resolved requested roll now touches table sync with:

- `lastMutation.kind = roll_resolution`

A free unbound public roll touches table sync with:

- `lastMutation.kind = free_roll_candidate`

A manual public roll with no request touches table sync with:

- `lastMutation.kind = manual_table_roll`

This makes the multiplayer surface less dependent on stale local refresh assumptions.

### 3. Player surface renders a resolution card

The `/table` and `/player` client now contains a small section:

- `Dernière résolution visible`

It says whether the latest visible event is:

- only decorative / free,
- or actually consequence-bearing and tied to a MJ/AI request.

The card stays on the table surface. It does not add cockpit controls.

### 4. Smoke client now checks the full visible seam

The stdlib smoke client now checks more than request disappearance.

After the first player answers a public requested roll, it verifies:

- the request disappears for both players,
- free dice unlock,
- `tableResolutionTruth` marks the result as consequence-bearing,
- `/sync` exposes the same resolution truth,
- `lastMutation.kind == roll_resolution`,
- `diceTray.lastRoll.requestId` matches the request,
- visible history contains the resolved requested roll.

## Boundaries

This pass does **not**:

- add cockpit features,
- add hosted multiplayer security,
- add account management,
- turn free dice into mechanical dice,
- add autonomous campaign intelligence,
- or change the one-game rule.

## Product rule preserved

There is one game:

> a multiplayer paper-style RPG table where the MJ, NPCs, and possibly some PCs are AI-mediated.

The cockpit is support infrastructure only and remains secondary.
