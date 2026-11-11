# JDR shared wait-texture reset on scene break, continuity boundary detection, and no-carryover-wait-voice discipline guide

## Goal

After v222, `/play` and `/table` already shared the same wait-texture policy.
What was still missing was a shared **reset rule** so an old wait voice would stop speaking when a real scene boundary had been crossed.

This pass adds a bounded reset layer.
It does not create a scene-transition machine.

## What changed

### 1. Shared wait-texture reset truth

A compact `waitTextureResetTruth` layer now exists with these states:

- `none`
- `scene_break_reset`
- `continuity_boundary_reset`
- `carryover_wait_voice_blocked`

### 2. Real scene breaks can clear scene-scoped wait history

A genuine scene break may now:

- clear the old wait voice,
- reset scene-scoped wait history,
- and let the next scene start without inheriting the previous cadence.

### 3. Lighter continuity boundaries only dissolve the old voice

Not every boundary is a hard reset.
A lighter continuity boundary can:

- dissolve the previous wait voice,
- avoid broad purge,
- and preserve the rest of the scene/runtime context.

### 4. `/table` now follows the same shared texture logic as `/play`

The table view no longer builds its own layered wait chatter independently.
It consumes the same shared wait-texture snapshot discipline.

## What this pass does not do

This pass does **not**:

- add scene telemetry,
- introduce a tempo manager,
- or redesign how waits are surfaced.

It only answers: **when should the old wait voice stop carrying over?**
