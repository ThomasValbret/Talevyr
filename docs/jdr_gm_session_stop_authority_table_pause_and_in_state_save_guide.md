# JDR — GM session stop authority, table pause, and in-state save guide

## Goal

v191 taught hidden GM regie to distinguish:

- a scene close,
- a session stop,
- and a true adventure end.

v192–v194 then taught it to:

- reopen a soft session stop,
- keep or drop a single between-session anchor,
- and let that anchor decay cleanly.

The missing distinction was lateral rather than longitudinal:

**sometimes a session stops because the fiction naturally reached a stop point, and sometimes it stops because the table wants to stop now.**

v195 adds the bounded layer needed for that case.

Its purpose is simple:

- do not confuse a **fiction-driven stop** with a **table-driven stop**,
- do not rewrite an open scene into a fake resolution just to make the stop look cleaner,
- and keep a **save in the current state** available when the table needs to stop mid-scene.

## What the pass does not do

v195 does **not**:

- add a campaign planner,
- add a scheduling subsystem,
- build a heavy interruption ledger,
- force an autosave policy,
- or replace the v191 closure logic.

It adds a **small stop-authority layer** on top of the closure/restart/carryover chain.

## Where v195 sits in the chain

The macro chain now reads:

**session closure discipline → session stop authority → session restart contract → session carryover gate → session carryover decay**

That order matters.

The runtime should first decide:

- whether the fiction actually reached a scene/session/adventure closure,

then decide:

- whether the current stop is really a fiction stop,
- or instead a table stop because the table wants to stop now,

and only after that should it decide:

- how the next session may restart,
- what carryover exists between sessions,
- and how long that carryover stays explicit.

## The new surface: `gmPrepRuntime.sessionStopAuthority`

This is the core v195 surface.

Current bounded states are:

- `none`
- `fiction_stop`
- `table_stop`
- `fresh_scene_reset`

It also carries compact fields such as:

- `sessionStopAuthoritySource`
- `sessionStopAuthorityReason`
- `sessionStopAuthorityDirective`
- `stopPointKind`
- `tableStopRequested`
- `preserveCurrentStateAsStopPoint`
- `saveSnapshotPossible`
- `saveSnapshotRecommended`
- `saveCurrentStateAsIs`
- `saveSnapshotSlotName`
- `tableStopNeedsMinimalBookmark`
- `tableStopOverridesFictionTiming`
- `fictionCloseWasAlreadyAvailable`
- `doNotPretendSceneResolved`
- `doNotPretendAdventureClosed`
- `doNotRewriteScenarioLogicForTableStop`
- `doNotTurnTableStopIntoEpilogue`

The important point is not field count.
The important point is that v195 makes one thing inspectable:

**who decided the stop — the fiction, or the table?**

## Distinguish fiction stop from table stop

This is the main design rule of v195.

### `fiction_stop`

Use this when the fiction already reached a legitimate stop point.
Typical cases:

- `session_soft_close`
- `adventure_close`

The stop is carried by the fiction itself.
The GM may therefore:

- treat it as a true stop point,
- keep closure minimal,
- and use the normal closure / aftermath contract.

### `table_stop`

Use this when the table wants to stop now, regardless of whether the scene is fictionally resolved.
Typical reasons:

- timebox,
- fatigue,
- voluntary stop.

This is the key v195 case.
The runtime should then:

- name the stop as a **table stop**,
- preserve the **current state** as the stop point,
- keep a save possible/recommended,
- and explicitly avoid pretending the open scene was fictionally resolved if it was not.

### `fresh_scene_reset`

A scene break still exists as a reset case,
but it is not itself a session stop authority.

## Stop sources

Bounded sources include:

- `none`
- `fiction_session_soft_close`
- `fiction_adventure_close`
- `table_timebox`
- `table_fatigue`
- `table_voluntary`
- `scene_break_reset`

This keeps the layer readable while still making the stop origin inspectable.

## Save in state

v195 does not force a save operation by itself.
It adds a compact stop/save contract.

Typical fields are:

- `preserveCurrentStateAsStopPoint`
- `saveSnapshotPossible`
- `saveSnapshotRecommended`
- `saveCurrentStateAsIs`
- `saveSnapshotSlotName`

The design intent is narrow:

**if the table stops mid-scene, the runtime should prefer “pause honestly and save here” over “pretend the scene closed”.**

## How the system decides

## 1. Read fiction closure first

v195 first reuses v191.
It reads whether the fiction has already reached:

- `continue_play`
- `scene_close_only`
- `session_soft_close`
- `adventure_close`
- `fresh_scene_reset`

This prevents the stop-authority layer from inventing closure logic on its own.

## 2. Read explicit table stop signal

The runtime then reads a compact table-side signal from current state metadata.
Typical cases:

- `timebox`
- `fatigue`
- `voluntary`

If the table explicitly wants to stop, that request is authoritative for v195.

## 3. Choose one stop authority only

Then the runtime chooses exactly one bounded authority:

- fiction stop,
- table stop,
- fresh reset,
- or none.

This is important because the pass forbids the muddy in-between case where the system half-pretends the fiction naturally stopped while also half-treating it as a practical interruption.

## 4. If table stop, preserve state honestly

When the authority is `table_stop`, the runtime:

- preserves the current state as stop point,
- keeps save possible/recommended,
- marks whether fiction closure was already available,
- and adds anti-fake-resolution guards.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now exposes stop-authority signals such as:

- `sessionStopAuthorityState`
- `sessionStopAuthoritySource`
- `stopPointKind`
- `preserveCurrentStateAsStopPoint`
- `saveSnapshotRecommended`
- `saveSnapshotSlotName`
- `doNotPretendSceneResolved`
- `doNotRewriteScenarioLogicForTableStop`
- `doNotTurnTableStopIntoEpilogue`

Operationally this means:

- a table stop can soften a too-fresh pressure spike into a lighter named pause,
- but without changing the deeper fiction logic,
- and without mutating an open scene into a fake closure.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects stop authority as well.

For a `table_stop`, the contract can preserve cues such as:

- `name_this_as_a_table_stop_not_a_fictional_resolution`
- `preserve_current_state_as_the_stop_point`
- `offer_or_confirm_a_save_in_the_current_slot`
- `pause_without_claiming_the_scene_is_resolved`

and forbid cues such as:

- `pretend_the_scene_has_been_fictionally_resolved_if_it_has_not`
- `turn_a_table_stop_into_an_adventure_epilogue`
- `rewrite_open_scene_truth_just_to_make_the_stop_look_clean`
- `refuse_a_table_stop_only_because_the_scene_is_still_open`

For a `fiction_stop`, the contract preserves:

- `treat_this_stop_as_fiction_driven_not_as_a_table_pause`

## Memory reuse

v195 keeps the memory-economy rule.
It reuses the existing macro chain and adds only compact stop-authority summaries in regie memory.

The point is not to remember every interruption.
The point is to remember enough to resume honestly later without pretending a different type of stop happened.

## Why this pass matters

Without v195, the runtime makes a very specific macro mistake:

- it knows how to close fiction,
- it knows how to reopen a stopped session,
- but it cannot clearly say whether the stop itself came from the fiction or from the table.

That causes muddy failure modes:

- faking resolution when the table is merely tired,
- forcing an epilogue because the clock ran out,
- or losing the value of a simple save-in-place pause.

v195 fixes that with a bounded layer.

The result is not a campaign scheduler.
It is a **cleaner macro truth contract for stopping play**.

## Points touched by v195

- `sessionStopAuthority`
- `interventionPolicy` stop-authority fields
- `mjOutputContract` stop-authority fields and guards
- `gmRegieMemory` stop-authority summaries
- `/gm-regie` digest stop-authority exposure
- hidden GM prompt and prompt kit rules
- extraction manifest

## Points deliberately left intact

- scene posture
- continuity / hysteresis
- intervention effect
- uptake / closure / support shape
- primary-line lifecycle
- successor birth / stabilization / normalization
- residual successor memory / residual decay
- session closure logic itself
- session restart logic itself
- carryover gate and carryover decay

v195 consumes those outputs.
It does not rebalance them.
