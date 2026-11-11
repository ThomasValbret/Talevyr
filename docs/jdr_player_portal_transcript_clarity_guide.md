# JDR player portal transcript clarity guide

This pass keeps the `/table` surface small while making the live transcript easier to read as a tabletop sequence rather than as a raw debug log.

## Goal

Players should be able to distinguish, at a glance:

- table speech,
- in-fiction speech,
- a declared attempt,
- MJ arbitration,
- the visible public roll,
- and the resulting world or rules response.

The goal is **not** to invent a second runtime. The portal still reads the existing shared history produced by the canonical play loop.

## What changed

The live player transcript now derives a lightweight reading layer from the existing history rows.

Each visible line is translated into a bounded tabletop category:

- `Parole de table`
- `Parole en jeu`
- `Déclaration`
- `Tentative annoncée`
- `Arbitrage MJ`
- `Jet visible`
- `Résolution`
- `Réponse du monde`

These labels are player-facing reading aids. They do not replace the underlying runtime truth.

## Important constraint

This pass does **not** hide the real chronology. It only makes the chronology more readable.

The portal still reflects the same shared history already used by the play surface:

1. speech or declaration,
2. possible MJ action broadcast,
3. arbitration,
4. roll request / visible roll,
5. resolution,
6. world response.

## Why this remains paper-first

A real tabletop session is readable because participants instinctively know whether a line is:

- just someone speaking,
- someone attempting something,
- the GM asking for a roll,
- the dice result,
- or the fiction answering back.

The portal must preserve that feel without exposing regie clutter.

## Scope

This pass is intentionally narrow:

- no new GM console,
- no new player command grammar,
- no extra transcript authoring channel,
- no launcher changes,
- no separate runtime event bus.

It is a reading-layer polish on top of the existing complete archive.
