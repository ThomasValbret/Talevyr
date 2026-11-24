# JDR — table narration and exposition guide

## Purpose

This layer keeps the **table-facing narration** readable and dramatic without turning the game into a proof log.

The table should always understand:
- where the scene is,
- what pressure is visible,
- what just changed in the world,
- and what now calls for a player answer.

## What is now exposed

### 1. Scene exposition frame

`/view` and `/sync` now expose `tableExposition`.

It carries a bounded, table-facing scene frame:
- title
- location
- status
- pressure text
- invitation text
- recap text
- source

This is not a GM regie dump.
It is a lightweight narrative frame for the table.

### 2. World exposition after resolution

When a physical or social resolution lands, the engine can now append a GM-facing history row with:
- `source='physical_world_exposition'`
- or `source='social_world_exposition'`

These rows do not replace the explicit mechanical outcome.
They translate the consequence back into playable scene narration.

### 3. Player portal rendering

`/table` now gives visible space to:
- the current scene frame,
- the latest narrative rebound,
- and the invitation to act.

The goal is to keep the table oriented inside the fiction, not just inside event categories.

## Design rule

The game is first a story told by the GM and lived through by the players.
Therefore:
- mechanics must clarify;
- exposition must situate;
- the table must feel the world answering back.

## Non-goals

This guide does **not** turn the system into:
- a literary generator for every line,
- a full dramaturgical planner,
- or a co-narrative system where players author the world directly.

The GM still carries the world.
This seam only makes that world easier to expose cleanly at the table.
