# JDR — GM session restart, minimal resume, and light recap contract guide

## Goal

v191 taught hidden GM regie to close a scene, a session, or an adventure without collapsing those macro endings into the same gesture.

v192 adds the next missing macro layer:

**when a previous beat ended in `session_soft_close`, the next session should be able to reopen cleanly from that stop point without replaying the whole previous session and without reinventing saved state.**

The goal is deliberately small.
This pass does **not** create a campaign planner, a persistent recap generator, or a large “previously on” subsystem.
It only adds a **bounded restart contract**.

## What v192 changes

### New surface: `gmPrepRuntime.sessionRestartContract`

This surface decides whether the current moment carries a restart duty inherited from a recent `session_soft_close`.

Current bounded states are:

- `none`
- `resume_from_stop_point`
- `resume_with_light_recap`
- `fresh_start_after_adventure_close`
- `fresh_scene_reset`

The important distinction is simple:

- sometimes the next session can **resume directly** from the last clear stop point,
- sometimes it needs **one light recap anchor**,
- and sometimes a previous `adventure_close` means the runtime must **not pretend this is merely a paused session**.

### New contract cues

v192 threads bounded restart cues through:

- `interventionPolicy`
- `mjOutputContract`
- pipeline compact / table output
- medium-term regie memory
- `/gm-regie` digest
- the hidden prep prompt
- `gmSystemPromptKit.sessionRestartRules`

The main cues are:

- `resumeHandleHint`
- `resumeHandleSource`
- `recapMustStayLight`
- `recapShouldNameStopPoint`
- `recapShouldNameSingleOpenThread`
- `recallOneRecentCost`
- `restartFromStopPoint`
- `restartOpensAtNextDecision`
- `restartOverridesFreshPressure`
- `doNotReplayWholeSession`
- `doNotReinventState`
- `doNotPretendAdventureStillOpen`

## How the system decides

## 1. Reuse closure state first

v192 does **not** infer restart from scratch.
It first reuses:

- current `sessionClosureDiscipline` when the closure is still present,
- otherwise the recent `sessionClosureDiscipline` kept in `gmRegieMemory` / previous prep,
- current open objectives,
- current short forecast,
- and the degradation-side `resumeTrigger`.

This keeps the pass aligned with the project’s memory-economy rule.

## 2. Distinguish restart from closure

v191 answers:

- *what kind of ending was legitimate?*

v192 answers:

- *how should the next session reopen after that ending?*

That separation matters.
A `session_soft_close` is not itself the restart contract.
It is only the prior condition that may justify one.

## 3. Decide whether the stop point is already usable

If the previous macro state was `session_soft_close`, the runtime checks whether the next playable handle is already narrow enough.

### `resume_from_stop_point`

Use this when the session left:

- a clear stop point,
- and only one small resume handle.

The GM may then resume directly, with at most:

- the stop point,
- one open thread,
- one recent cost,
- and a quick hand-back to the next decision.

### `resume_with_light_recap`

Use this when the soft stop left:

- more than one live handle,
- or a slightly blurred restart picture.

Even then, the recap must remain very light.
The pass explicitly refuses:

- full session replay,
- state reinvention,
- and decorative “previously on” exposition.

### `fresh_start_after_adventure_close`

If the remembered macro closure was `adventure_close`, v192 does **not** fake a simple session resume.
It requires a fresh start instead of pretending a closed adventure is merely paused.

### `fresh_scene_reset`

A plain scene break without a recent session stop does not automatically justify a restart contract.

## Restart is not a new macro planner

This pass does **not**:

- choose the whole next episode,
- summarize every unresolved thread,
- decide campaign arcs,
- or create a session-opening planner.

It only decides whether the GM should:

- resume directly,
- give one light restart anchor,
- or refuse a fake resume.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now exposes restart-oriented fields.

The most operational consequence is small but useful:

- when `sessionRestartState = resume_with_light_recap`,
- and the hidden policy would otherwise spike fresh pressure immediately,
- v192 can soften that spike into a lighter clarifying restart move.

This keeps restart readable.
The table should not feel as if the GM forgot there was a stop point.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now adds restart-facing constraints such as:

- preserve the last clear stop point,
- name only one open thread or resume handle,
- recall at most one recent cost,
- hand back quickly to the next decision,
- forbid replaying the whole previous session,
- forbid reinventing already saved state,
- forbid presenting a closed adventure as only paused.

The important design rule is:

**restart cues are bounded table-facing constraints, not a full recap script.**

## Points affected in v192

Modified:

- `sessionRestartContract`
- `interventionPolicy` exposure of restart cues
- `mjOutputContract` exposure of restart cues
- pipeline compact / table-output summaries
- medium-term regie memory snapshots
- hidden prep prompt
- `gmSystemPromptKit.sessionRestartRules`
- manifest entry + guide reference

Explicitly left intact:

- scene posture
- continuity / hysteresis
- intervention effect / uptake
- support-shape discipline
- line arbitration
- primary-line lifecycle
- successor birth / stabilization / normalization
- successor residual memory / residual decay
- session closure criteria and aftermath logic from v191

v192 only **consumes** those layers.
It does not rebalance them.

## Why the pass matters

Without v192, the branch can close a session more cleanly than it can reopen one.
That leaves a familiar awkwardness:

- either too much recap,
- or too little anchoring,
- or a false impression that a closed adventure was only paused,
- or a fresh pressure spike that forgets the last stop point.

v192 fixes that with a very small layer.
The result is not a planner.
It is a **cleaner minimal restart contract for hidden GM regie**.
