# JDR real multiplayer smoke, player client alias, and server-side dice lock guide

## Goal

This pass turns the previous table-first correction into a more concrete multiplayer smoke path.

The product rule is now explicit:

- the ordinary product is one multiplayer paper-style RPG table,
- `/play` remains the host/preparation/operator surface,
- `/player` and `/table` are normal player/table entry surfaces,
- the AI cockpit remains frozen and secondary,
- free dice are decorative unless the MJ/AI has asked for a roll,
- when a public requested roll is pending, consequence dice take priority.

## What changed

### 1. `/player` is now a first-class alias for the table client

The app now serves the same player table client at:

- `/table`
- `/player`

This is intentionally not a new product mode. It is the same multiplayer table surface with a clearer name for sharing with players.

### 2. Player links are generated as product-level access objects

`tablePortalAccess` now exposes:

- `tableUrl`
- `tableUrlWithCode`
- `playerUrl`
- `playerUrlWithCode`

The host summary prefers the player client link when available.

### 3. Join identity is less fragile

`join_lobby_player` no longer tries to rediscover the joined player by matching the display name.

Instead it:

- derives a stable slug from the chosen player name,
- makes it unique when needed,
- passes that exact `seatId` into the table claim,
- and returns that exact `joinedSeatId` to the browser.

This avoids failures when two players use similar names or when an old local browser seat exists.

### 4. Direct player links can auto-join for QA/demo use

The player table now understands optional query parameters:

- `seatName=` or `name=`
- `actorId=`
- `seatId=`
- `autoJoin=1`

Example:

```text
/player?session=<SESSION_ID>&joinCode=<CODE>&seatName=Mara&autoJoin=1
```

This is useful for local smoke testing and quick demos. It does not create a new auth model.

### 5. Server-side free dice lock

The frontend already blocks free decorative dice while a public MJ/AI roll request is pending.

This pass adds a backend guard too:

- normal free dice shares are rejected while consequence dice are pending,
- requested-roll frontend candidates remain allowed,
- the requested roll endpoint remains the authoritative resolution path.

This keeps the player rule coherent even if a stale browser or manual API call tries to share a free roll during a consequence window.

### 6. Stdlib multiplayer smoke client

Added:

- `qa/jdr_multiplayer_smoke_client.py`

It exercises the real HTTP path:

1. bootstrap a session,
2. join two players,
3. create a public open MJ/AI roll request,
4. verify both players can see it,
5. resolve it as the first responder,
6. verify the request disappears and free dice unlock.

Run it after starting the backend:

```bash
python qa/jdr_multiplayer_smoke_client.py --base http://127.0.0.1:8000
```

## Boundaries

This pass does **not**:

- add cockpit features,
- add production-hosted multiplayer security,
- add account management,
- make free decorative dice consequence-bearing,
- or verify real browser rendering in this container.

## Product rule preserved

There is one game:

> a multiplayer paper-style RPG table where the MJ, NPCs, and eventually some PCs may be AI-mediated.

The cockpit is support infrastructure only.
