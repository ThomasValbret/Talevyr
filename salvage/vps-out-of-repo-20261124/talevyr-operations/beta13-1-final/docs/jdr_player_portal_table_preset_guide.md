# JDR player portal table preset guide

This pass keeps `/table` paper-first while making the live player mirror feel more like a shared table.

## Goal

The player portal should remain light, but it should still look and feel like:

- a table surface,
- a visible public dice reference,
- and a bounded mirror of play rather than a debug pane.

## What changed

The `/table` surface now applies a small table preset when the portal is in live play:

- a more table-like visual shell,
- a dedicated visible roll section,
- and animated public dice faces in the player mirror.

The last visible public roll is now rendered through the same tabletop dice language already present on `/play`:

- dice faces stay visible,
- the animation stays present,
- and the public result remains the concrete table reference.

## Important constraint

This pass does **not** add a second dice runtime.

The portal still reads the canonical shared `diceTray.lastRoll` already produced by the real play loop.
It only renders that shared truth with a stronger table-facing preset.

## Why this remains paper-first

A paper table does not hide the dice result in a text line.
Players see the dice, remember the dice, and use the visible outcome as the shared public reference.

The portal therefore keeps the surface minimal but gives the visible roll more weight.

## Scope

This pass is intentionally bounded:

- no launcher removal,
- no archive slimming,
- no new GM console,
- no separate portal roll engine,
- no command-heavy player UI.

It is a visual and reading-layer improvement over the existing complete archive.
