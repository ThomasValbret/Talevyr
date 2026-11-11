# JDR v252 — Async preparation worker guide

## Purpose

v252 changes the waiting-room preparation from a purely player-driven corridor into a server-side preparation loop.

The core rule is now:

```text
Player movement validates and orients the table; it is not the only clock that advances preparation under the hood.
```

## Backend contract

Each staged session now stores:

```json
"asyncPreparation": {
  "version": "async_preparation_v1",
  "mode": "time_driven_server_tick",
  "status": "running",
  "enabled": true,
  "worker": "background_thread_plus_lobby_tick",
  "tasks": {
    "world_context": { "status": "running", "progress": 0.42 },
    "rules_context": { "status": "done", "progress": 1.0 }
  }
}
```

`lobby.launchCorridor.asyncPreparation` exposes the compact summary:

```json
{
  "version": "async_preparation_summary_v1",
  "enabled": true,
  "status": "running",
  "percent": 37,
  "doneCount": 2,
  "runningCount": 1,
  "queuedCount": 3,
  "blockingCount": 4
}
```

## Tasks currently driven by the async preparation loop

The worker/tick model tracks these preparation jobs:

- `world_context` — creation / confirmation of the world context;
- `rules_context` — loading / confirmation of the rules context;
- `scenario_plan` — story/beat/front compilation;
- `npc_and_cast` — cast and NPC dressing;
- `memory_seed` — poor/vector memory seed indexing;
- `opening_frame` — first scene framing and beat handoff.

Some tasks have dependencies. For example, `scenario_plan` waits for world and rules context; `opening_frame` waits for scenario/cast/memory readiness.

## How it advances

There are two advancement mechanisms:

1. A background daemon thread launched after staged session creation.
2. A safe server tick whenever the lobby/session is read.

This makes progress observable even when no player is performing game actions. The lobby can refresh and see under-the-hood preparation move forward.

## Scene handoff gate

Opening the first scene now checks `asyncPreparation.blockingCount`.

If blocking async tasks remain, `/lobby/advance` to `in_play` returns a 422 with a concrete message such as:

```text
Préparation asynchrone encore en cours avant la première scène: Création du monde, Règles chargées.
```

The host can still advance ordinary lobby phases. Only the handoff to the first playable scene is blocked by incomplete blocking preparation.

## Frontend behavior

The launch room now:

- auto-refreshes while the table is still in preparation;
- displays server preparation status, percent, running count, queued count and blocking count;
- disables the first-scene button while blocking async preparation remains;
- keeps the theatrical/ambience labels as copy, but keeps the percent tied to backend task state.

## Test/compatibility control

`PlayBootstrapRequest` accepts:

```json
"asyncPreparationSpeed": "visible"
```

Supported values:

- `instant` — all async prep tasks are marked done at bootstrap;
- `test` — very fast but still uses the async contract;
- `fast` — useful for smoke testing;
- `visible` / `normal` — default visible waiting-room preparation;
- `slow` — longer visible preparation.

The endpoint below is available for QA and deterministic tests:

```text
POST /api/play/sessions/{session_id}/preparation/tick
```

with:

```json
{ "forceComplete": true }
```

## Limits

This is not yet a real distributed job queue and does not stream token-level model progress. The current implementation is a deterministic server-side preparation worker/tick scaffold. It is designed so real long-running world generation, provider calls, vector indexing, or scenario polishing can later be attached without changing the frontend contract.
