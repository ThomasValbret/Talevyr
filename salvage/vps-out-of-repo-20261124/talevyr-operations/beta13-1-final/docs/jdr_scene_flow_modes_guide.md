# JDR runtime — scene flow modes guide

This pass stops the live runtime from treating every scene like combat.

## The three modes

### `free`
Default for most social play, exploration, and ordinary table talk.

- players can keep speaking freely
- declared actions are still captured deterministically
- the active actor remains a **focus hint**, not an exclusive speaking lock
- out-of-turn actions are not rejected just because initiative says somebody else was nominally first

### `structured`
For pressure scenes such as infiltration, heists, chases, or alarm sequences.

- conversation remains open
- timing pressure matters more
- the runtime can still keep a focus actor and a sequence
- the table is not yet forced into a full combat loop

### `round_strict`
For combat or other heavily constrained sequences.

- initiative matters strictly
- reaction windows remain canonical
- out-of-turn actions can be flagged as such

## Why it matters

A paper RPG is not usually lived as a global round engine.

The branch now exposes `scene.flowMode` and mirrors it into `tableSync` so the frontend can:

- show a clear current focus
- color the declaration box when the selected actor currently holds focus
- keep speech open outside strict combat

## What this pass does not claim

This is not yet a full scene-mode director.

It is a truthful first step:

- free scenes are now first-class
- structured scenes are acknowledged
- strict rounds are localized instead of universal
