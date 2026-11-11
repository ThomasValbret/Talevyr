# JDR — actor-driven table exposition guide

This layer keeps the table aligned with a simple hierarchy:

- players speak and act;
- the GM describes what the world does in answer;
- transitions and consequences stay readable without swallowing the player impulse that caused them.

## Goal

The purpose is not to suppress GM narration.
The purpose is to keep the narration visibly anchored to player initiative.

A strong table-facing frame should therefore separate:

- the **player impulse** that just entered the fiction;
- the **world response** that follows;
- the **scene transition** when the rhythm or center of gravity really shifts.

## Runtime shape

`tableExposition` now exposes:

- `actionAnchorText`
- `actionAnchorSpeaker`
- `actionAnchorKind`
- `worldResponseText`
- `worldResponseSource`

`lastSceneTransitionFrame` now also records:

- `originActorName`
- `originActionText`

This means the portal can show, in one glance:

1. what the players just pushed into the scene,
2. what the world answered with,
3. whether the scene rhythm actually changed.

## Design rule

Do not present the table as if the GM were acting instead of the players.
The GM may announce events, complications, arrivals, closures, and consequences,
but these should read as **answers of the world** rather than as a competing source of initiative.

## UI consequence

The player portal should therefore expose:

- **Impulsion des joueurs**
- **Réponse du monde**
- scene frame / pressure / rhythm

instead of only showing a rolling stream of GM-facing exposition.

## Why this matters

Without this layer, a richer MJ can accidentally dominate the visible table transcript.
With it, the fiction stays readable in the intended order:

**players act -> world answers -> scene shifts if needed**
