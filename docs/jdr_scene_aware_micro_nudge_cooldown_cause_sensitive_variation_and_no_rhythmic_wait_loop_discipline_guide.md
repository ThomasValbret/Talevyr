# JDR scene-aware micro-nudge cooldown, cause-sensitive variation, and no-rhythmic-wait-loop discipline guide

## Goal

This pass refines the **rhythm** of micro-nudges after long waits.

The branch already knew:

- when a long wait becomes visible,
- when a bounded continuity nudge might be justified,
- and how to keep that nudge short and diegetic.

What was still missing was a truthful way to avoid a repetitive wait-loop inside the **same scene**.

## What changed

### 1. A new scene-aware cooldown layer exists

The branch now exposes `microNudgeCooldownTruth`.

This layer does not decide whether waiting is real.
It does not decide whether a continuity nudge is allowed in principle.
It only decides whether the **same scene** has breathed enough for another tiny nudge.

### 2. Cause-sensitive variation is bounded

The cooldown layer now distinguishes between:

- the **same cause** repeating too soon,
- a **different cause** appearing in the same scene after enough breathing room,
- and a scene that is already accumulating too many nudges in one short window.

The bounded states are:

- `none`
- `fresh_scene_ready`
- `varied_cause_ready`
- `withheld_scene_cooldown`
- `withheld_rhythmic_loop_guard`

### 3. The shell keeps a short local history per scene

The play and table shells now retain a very small local history of recent micro-nudges:

- scene signature,
- cause key,
- line,
- timestamp.

This history is only used to suppress premature repetition.
It does not become a new pacing subsystem.

### 4. Cause-aware lines stay lightweight

The shell may now vary the line slightly according to the current cause family, for example:

- GM prep hold,
- roll-resolution hold,
- delayed reaction hold,
- scene-transition hold,
- generic long-wait hold.

This makes repetition less obvious without turning the wait surface into narration.

### 5. Anti-rhythmic-loop guard stays stronger than flavor

If the same scene already emitted too many micro-nudges in the configured short window, the branch suppresses the next one.

That means the product prefers:

- ordinary wait truth,
- silence,
- and scene breathing,

rather than a decorative pulse every few seconds.

## What this pass does not do

This pass does **not**:

- add a scheduler,
- add a hidden tempo engine,
- create a narrative filler mode,
- add fake progress telemetry,
- or make micro-nudges more frequent.

It only makes them **less repetitive** when the same scene stalls in slightly different ways.
