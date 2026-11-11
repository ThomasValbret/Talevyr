# JDR — lightweight world memory guide

## Goal

Keep world continuity credible without turning the JDR branch into a heavy simulation engine.

The target is simple:
- when players return to a place, it should feel like the **same place**,
- unless a concrete event changed it,
- and if it changed, the MJ should know **what changed and why**.

## Design rule

The memory layer is:
- **per session**,
- **selective**,
- **cheap**,
- **narrative-first**,
- and **disposable** after the session unless the table wants to harvest reusable seeds.

This is not a full persistence engine for every object in the world.

## Core model

The place model follows a **baseline + delta** logic.

### Baseline
What the place is supposed to be when nothing special has altered it.

### Delta
What changed because of:
- player action,
- world initiative,
- social fallout,
- scene transition,
- or another explicit narrated event.

### Revisit
When the place comes back into focus, the runtime reconstructs:
- what still anchors the place,
- what differs,
- and which prior event caused that difference.

## What is stored

The runtime stores only selected world-facing facts, mainly from:
- opening scene framing,
- physical world exposition,
- social world exposition,
- proactive world beats,
- location revisit framing.

It does **not** try to store every table utterance.

## Runtime surfaces

### `worldMemory`
Session-scoped continuity store.

Contains:
- `policy`
- `currentSceneNo`
- `entries`
- `locations`
- `lastRevisitFrame`
- `harvestedSeeds`

### `location_revisit_frame`
A GM-facing frame emitted when the table returns to a previously known place.

It should tell the table either:
- that the place still holds,
- or that it is recognizably altered by a concrete prior event.

### `tableExposition.locationMemoryText`
Player-facing continuity hint exposed through `/table`.

## Policies

### `session_ephemeral`
Memory is meant for the current session and can be dropped afterward.

### `campaign_persistent`
Memory is kept as part of campaign continuity.

### `harvest`
Detailed memory can be cleared later while preserving a short list of reusable harvested seeds.

## Reframing scenes

The route `POST /api/play/sessions/{session_id}/scene/reframe` can move the current live scene to another location or objective.

When the table returns to a known location, the runtime may emit a revisit frame so the MJ can describe:
- the stable anchor,
- the visible change,
- the cause.

## Clearing memory

The route `POST /api/play/sessions/{session_id}/world-memory/clear` clears detailed continuity state.

If seed preservation is enabled, the runtime keeps a small harvested set that can later inform future generation work.

## What this layer is not

It is not:
- a forensic transcript of the whole table,
- a total simulation of every object,
- a requirement to keep every session forever.

It is a compact continuity aid for a narrated world.
