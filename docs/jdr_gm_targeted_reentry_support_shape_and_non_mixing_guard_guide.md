# JDR — GM targeted re-entry, support-shape discipline, and non-mixing guard guide

## Goal

v182 made hidden GM regie better at recognizing whether a recent line was:

- still active,
- already carried by the table,
- only partially taken up,
- misdirected,
- abandoned,
- or overtaken.

v183 adds the next missing distinction:

**when a GM re-entry becomes legitimate, the regie should not only know that it may intervene again; it should know what _single minimal shape_ of support is appropriate now, and which mixed gesture would be excessive or confusing.**

The practical goal is to answer questions such as:

- why is a re-entry not legitimate yet?
- why is a light reanchor enough here?
- why should the regie compact briefly and then return the floor instead of taking the scene back?
- why is pressure already sufficient and therefore should not be restacked?
- why would a stronger re-entry be disproportionate?
- why should an overtaken line not be resurrected?

## What the pass does not do

v183 does **not**:

- create a planner of GM strategies,
- simulate detailed player psychology,
- introduce a large ledger of “open GM issues”,
- or replace posture / continuity / effect / uptake with another subsystem.

It adds a **small targeted re-entry discipline** on top of them.

## Where v183 sits in the chain

The hidden chain now reads:

**calibration → posture → intervention policy → MJ output contract**

then temporally:

**scene transition → posture continuity → light hysteresis → intervention effect state**

then operationally:

**table uptake → closure / release → optional single reframe**

then, only if a re-entry is again legitimate:

**reason for re-entry → minimal support shape → single-purpose guard → floor restitution when needed**

This order matters.
The runtime should not choose a support shape before it has already decided:

- whether the scene truly continues,
- whether the previous nudge is still active,
- whether the table is already carrying the line,
- and whether the line should simply be left alone.

## The new surface: `gmPrepRuntime.interventionSupportShape`

This is the v183 core surface.
It does not replace `interventionUptakeState`.
It reads the **minimal visible support form** that is now appropriate.

Current fields include:

- `supportInferenceMode`
- `reentryLegitimate`
- `reentryReason`
- `supportShape`
- `preferredSupportShape`
- `supportDirective`
- `reentryShouldStaySinglePurpose`
- `doNotMixClarifyAndPressure`
- `lightReanchorPreferred`
- `compactThenReturnFloor`
- `handoffRelayPreferred`
- `pressureAlreadySufficient`
- `supportWouldBeExcessive`
- `freshMoveOnlyIfLineTrulySpent`
- `doNotResurrectOvertakenLine`
- `returnFloorAfterSupport`
- `avoidSupportShapes`

The important point is not the field count.
The important point is that v183 keeps two planes separate:

1. **why** the line is not yet properly carried,
2. **what minimal support shape** is now allowed.

## Distinguish re-entry reason from support shape

This is the main design rule of v183.

Examples:

- a line may be **misdirected** but only require a **light reanchor**,
- a compaction may be **not yet taken up** and require **compact then return the floor**,
- a handoff may be weakly carried and require a **handoff relay**,
- a pressure line may feel unfinished while **pressure is already sufficient**,
- an overtaken line may look unresolved but still require **no re-entry at all**.

So v183 refuses to equate:

- diagnostic weakness,
- and visible GM gesture.

## Re-entry reasons

Current bounded reasons include cases such as:

- `no_recent_line`
- `players_already_carrying`
- `partial_uptake_still_productive`
- `question_still_landing`
- `handoff_still_live`
- `pressure_already_sufficient`
- `line_needs_light_reanchor`
- `line_needs_targeted_compaction`
- `handoff_needs_relay`
- `line_truly_dropped_under_pressure`
- `line_overtaken`

These reasons stay short on purpose.
They are not “mini theories of the table”.
They are just enough to explain the next bounded choice.

## Support shapes

Current bounded support shapes are:

- `no_reentry`
- `keep_breathing`
- `light_reanchor`
- `compact_then_return_floor`
- `handoff_relay`
- `pressure_already_sufficient`
- `firm_reentry`

### `no_reentry`

The line should not be re-entered.
Typical cases:

- the table already carries it,
- the line was overtaken,
- or there is no recent line meaningful enough to protect.

### `keep_breathing`

The line still deserves room, but not a fresh visible move.
Typical cases:

- partial uptake is still useful,
- the question is still landing,
- the handoff is still alive,
- or the scene is still digesting the previous move.

### `light_reanchor`

The line should be gently recentered without adding a new dramatic push.
Typical cases:

- the table answered sideways,
- the ownership blurred,
- or the line stayed weakly carried after its first landing window.

### `compact_then_return_floor`

The regie may compact or reframe briefly, but must then give the floor back.
This is the main “tight little support move” of v183.

### `handoff_relay`

The GM does not retake the scene.
It simply re-activates or names the handoff more cleanly.

### `pressure_already_sufficient`

Pressure exists already.
The correct choice is not “push harder”, but “do not add extra pressure now”.

### `firm_reentry`

A clearer re-entry is now legitimate.
But even here, v183 still keeps a single-purpose discipline.
This is not permission to clarify, compact, and pressure all at once.

## The single-purpose guard

This is the second design rule of v183.

When re-entry becomes legitimate, the runtime now asks:

- is the gesture supposed to **reanchor**,
- **compact**,
- **relay a handoff**,
- or **re-enter more firmly**?

Then it tries to prevent mixed gestures such as:

- clarify + pressure,
- compact + hold the floor,
- reopen + inject new unrelated elements,
- handoff + reclaim the scene,
- restack pressure while also pretending to merely clarify.

This is what fields such as:

- `reentryShouldStaySinglePurpose`
- `doNotMixClarifyAndPressure`
- `avoidSupportShapes`

are for.

## How the system decides

## 1. Reuse recent regie state first

v183 continues the memory-economy rule.
It first reuses existing recent surfaces:

- `scenePosture`
- `sceneTransitionDiscipline`
- `scenePostureContinuity`
- `interventionEffectState`
- `interventionUptakeState`
- medium-term regie memory

It does **not** create a second persistent social tracker.

## 2. Confirm that re-entry is even thinkable

Before choosing a support shape, the runtime reuses v180–v182:

- same scene or break?
- previous nudge still active or not?
- players already carrying the line or not?
- overtaken line or still relevant line?

This filters out many false re-entries.

## 3. Read the short reason for non-carriage

Only then does the runtime ask **why** the line is still not properly carried.
Examples:

- partial uptake still productive,
- misdirection,
- abandonment,
- weak handoff,
- pressure already sufficient,
- overtaken line.

This becomes `reentryReason`.

## 4. Map that reason to one minimal support shape

Only after the reason is known does the runtime select the support shape:

- no re-entry,
- keep breathing,
- light reanchor,
- compact then return floor,
- handoff relay,
- pressure already sufficient,
- or firm re-entry.

This becomes `supportShape`.

## 5. Apply the non-mixing guard

If the support shape is actionable, the runtime adds a small visible discipline:

- keep the gesture single-purpose,
- forbid clarify+pressure blends,
- avoid compact+floor-reclaim blends,
- return the floor when the chosen support shape implies it.

## Rich mode versus simple mode

v183 keeps graceful degradation honest.

### Rich mode

When capability is high enough, the runtime can more clearly distinguish:

- light reanchor vs compact-return,
- handoff relay vs firmer re-entry,
- pressure already sufficient vs real need to push again,
- and overtaken line vs merely weak uptake.

### Simple mode

Under weaker budget, the runtime falls back to a smaller rule:

- if the line is still active or already carried, do not pile on,
- if it is weakly carried, choose one light support shape only,
- if the scene has clearly moved on, do not resurrect it.

This is what `supportInferenceMode = simple` is for.
The system stays honest:

- less nuance,
- no fake strategic brilliance,
- but still a clearer one-purpose discipline.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries re-entry-shape signals such as:

- `reentryLegitimate`
- `reentryReason`
- `supportShape`
- `supportDirective`
- `reentryShouldStaySinglePurpose`
- `doNotMixClarifyAndPressure`
- `lightReanchorPreferred`
- `compactThenReturnFloor`
- `pressureAlreadySufficient`
- `supportWouldBeExcessive`
- `doNotResurrectOvertakenLine`

Operationally this means:

- a misdirected line can become `clarify_lightly` again for reanchor purposes **without** becoming a fresh dramatic push,
- a compacting re-entry can stay `compact_and_reframe` **with explicit floor restitution**,
- a pressure posture can collapse back to silence because pressure is already sufficient,
- a strong line drop can justify a firmer re-entry **without** allowing a mixed gesture.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects support shape as well.
This allows the table-facing contract to encode cues such as:

- prefer a light reanchor over a new push,
- compact briefly then return the floor,
- relay the handoff without retaking the scene,
- do not mix clarification and pressure,
- do not resurrect a line the scene has already overtaken,
- fresh move only if the line is truly spent.

This matters because the contract is the last hidden step before visible MJ delivery.

## Regie memory reuse

v183 reuses the existing medium-term regie memory rather than introducing another store.
The next beat can therefore remember compactly:

- why the last line was still weakly carried,
- what support shape was preferred,
- whether the line should stay single-purpose,
- whether compaction should return the floor,
- whether a line should not be resurrected.

This stays aligned with the main rule:

**reuse state, do not recreate logic from scratch.**

## Why this pass matters

Without v183, the regie may know that a re-entry is legitimate but still choose a muddy move:

- clarify while also pushing,
- compact while also reclaiming the scene,
- add pressure where pressure was already sufficient,
- reopen a line that was already overtaken,
- or repeat a line that players almost carried on their own.

v183 fixes that with a small bounded layer.
The result is not a smarter-looking but heavier game.
It is a **cleaner targeted re-entry discipline for hidden GM regie**.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_posture_continuity_hysteresis_and_scene_transition_discipline_guide.md`
- `docs/jdr_gm_intervention_effect_persistence_active_nudge_and_decay_discipline_guide.md`
- `docs/jdr_gm_intervention_uptake_closure_and_release_discipline_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`

because v183 is not a standalone subsystem.
It is a **small targeted re-entry layer** added on top of the existing hidden regie chain.
