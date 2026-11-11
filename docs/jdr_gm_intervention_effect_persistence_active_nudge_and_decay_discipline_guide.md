# JDR — GM intervention-effect persistence, active nudge, and decay discipline guide

## Goal

v180 made hidden GM regie steadier over time through:

**scene posture → scene-transition discipline → posture continuity → light hysteresis**

v181 adds the next missing piece:

**a recent intervention may still be doing work across the next beat or two.**

This pass does **not** create a psychological simulation.
It adds a **small operational patience layer** so the regie can avoid reacting as if every nudge had either fully succeeded or fully failed immediately.

The practical goal is to answer questions such as:

- is the last clarification question still landing?
- is pressure already in play?
- is a handoff to players still alive?
- has the previous nudge dissipated enough to justify a new move?
- has a real scene break reset the question entirely?

## What the pass does not do

v181 does **not**:

- simulate player emotions,
- estimate hidden inner states,
- create a narrative physics engine,
- turn regie into a long-memory social tracker,
- or replace the existing posture/contract chain.

It only adds a short-lived, bounded reading of **recent intervention effect**.

## Where v181 sits in the chain

The chain now reads:

**calibration → posture → intervention policy → MJ output contract**

then temporally:

**scene transition → posture continuity → light hysteresis → intervention effect state**

then operationally:

**wait / maintain / refrain / reassess / allow a fresh gesture**

That order matters.

The system should first decide:

- are we still in the same scene?
- is posture still substantially continuous?
- is repetition already risky?

Only then should it decide whether the **previous nudge is still active**, merely unresolved, genuinely spent, contradicted, or reset.

## The new surface: `gmPrepRuntime.interventionEffectState`

This is the core v181 surface.
It does not replace posture continuity.
It reads the **short operational afterlife** of the recent intervention.

Current fields include:

- `recentPrimaryAction`
- `recentNudgeType`
- `currentNudgeType`
- `transitionKind`
- `continuityState`
- `effectInferenceMode`
- `effectState`
- `tableRelay`
- `relayCount`
- `responseWindowOpen`
- `recentEffectStillRunning`
- `activeNudge`
- `activeNudgeWarning`
- `doNotRestackSameNudge`
- `letQuestionLand`
- `pressureAlreadyInPlay`
- `letHandoffBreathe`
- `allowFreshNudge`
- `effectDirective`

The important point is not the field count.
The important point is that each field stays **short, bounded, and decision-oriented**.

## Nudge families

v181 does not try to model every possible GM move.
It collapses recent intervention into a few **operational families**:

- `clarify`
- `pressure`
- `compaction`
- `handoff`
- `silent`

This keeps the layer usable.

Examples:

- `clarify_lightly` → `clarify`
- `inject_pressure` or `accelerate` → `pressure`
- `compact_and_reframe` → `compaction`
- `handoff_to_players` → `handoff`
- `stay_silent` → `silent`

The purpose is not taxonomic purity.
It is to decide whether the system is about to **re-stack the same nudge family too early**.

## Effect states

Current bounded effect states are:

- `inactive`
- `propagating`
- `landing`
- `dissipated`
- `contradicted`
- `reset_by_scene_break`

### `inactive`

There is no meaningful recent intervention to protect.
Either the recent line was effectively silent, or nothing recent should constrain the next move.

### `propagating`

The previous nudge is still plausibly in play.
The system should not behave as if lack of instant closure meant failure.

Typical examples:

- a push has been launched and the fiction is still carrying it,
- a handoff was given and players are still using it,
- the same-scene continuity is strong enough that the previous push should be allowed to breathe.

### `landing`

The table has started to relay the intervention.
This is especially useful for clarification and handoff.

Typical examples:

- the GM asked a question and the players are now answering it,
- the handoff was explicitly given and players have begun to take the floor.

This is where **“do not interrupt the effect that is currently landing”** becomes most important.

### `dissipated`

The recent intervention is no longer treated as active enough to constrain the next move.
A new gesture may now be legitimate.

### `contradicted`

The previous line has not merely faded.
It has been overtaken, contradicted, or rendered locally obsolete by what the table or the scene did.

This does **not** mean failure in a dramatic sense.
It means the system should **reassess** rather than keep protecting the old line.

### `reset_by_scene_break`

A real scene break legitimately resets the operational persistence of the recent nudge.
This is different from local failure or local dissipation.

## Table relay

v181 also distinguishes how much the table has actually picked up the intervention.
The bounded relay states are:

- `none`
- `pending`
- `relayed`
- `not_relayed`
- `overtaken`
- `reset`

This allows the system to distinguish:

- no visible relay yet,
- effect still pending,
- effect already picked up,
- effect not picked up and now probably spent,
- effect overtaken by the scene,
- effect reset by a real break.

This is crucial because **“no immediate resolution” is not the same as “no effect.”**

## How the system decides

## 1. Reuse recent regie state first

The pass follows the memory-economy rule.
It first reuses existing surfaces:

- recent `scenePosture`
- recent `interventionPolicy`
- recent `sceneTransitionDiscipline`
- recent `scenePostureContinuity`
- recent medium-term regie memory

It does **not** build a separate big state machine.

## 2. Collapse the recent move into a nudge family

The runtime reads the recent intervention and reduces it to one of the bounded families:

- clarify,
- pressure,
- compaction,
- handoff,
- silent.

That bounded family is enough to detect most redundant restacking.

## 3. Read scene continuity first

Before reading effect persistence, v181 reuses v180:

- `transitionKind`
- `continuityState`
- `repeatGuard`

This prevents effect persistence from inventing continuity on its own.

## 4. Inspect whether the table has started to relay the nudge

The runtime looks at recent history in a deliberately light way:

- was there a recent GM line?
- have one or more table/player rows followed it?
- are we still in the same scene?
- is the same nudge family still being protected by continuity?

This yields `relayCount`, `tableRelay`, and sometimes `responseWindowOpen`.

The logic is intentionally approximate.
It is not trying to infer minds.
It is trying to avoid **impatient regie repetition**.

## 5. Decide effect state

The runtime then decides whether the recent nudge is:

- still propagating,
- currently landing,
- dissipated,
- contradicted,
- or reset by scene break.

This state is then threaded into:

- `interventionPolicy`
- `mjOutputContract`
- pipeline compact/table-output surfaces
- regie memory
- `/gm-regie` digest

## Rich mode versus simple mode

v181 keeps graceful degradation honest.

### Rich mode

When capability is good enough, the runtime can use a slightly more nuanced reading:

- distinguish propagation from landing,
- notice table relay,
- notice overtaking/contradiction,
- preserve a handoff that is still alive.

### Simple mode

Under weaker budget, v181 falls back to a smaller rule:

- same recent intervention family,
- same-scene continuity still strong,
- therefore do **not** stack the same nudge too quickly.

This is what `effectInferenceMode = simple` means.

The system remains honest:

- it does not pretend to read subtle social effect,
- but it still avoids obvious impatience.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries effect-oriented fields such as:

- `effectState`
- `effectDirective`
- `recentEffectStillRunning`
- `activeNudge`
- `activeNudgeWarning`
- `doNotRestackSameNudge`
- `letQuestionLand`
- `pressureAlreadyInPlay`
- `letHandoffBreathe`

Operationally, this means:

- a fresh clarification can collapse to silence because the previous question is still landing,
- a new pressure push can be withheld because pressure is already in play,
- a compaction can be withheld because the previous compaction is still being absorbed,
- a handoff can be preserved without another visible reclaiming move.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` is now enriched with effect-state fields as well.

This allows the table-facing contract to encode cues such as:

- let the question land,
- do not re-stack the same pressure,
- let the handoff breathe,
- effect dissipated, fresh gesture allowed,
- effect reset on scene break.

This is especially useful because the contract is the last hidden step before visible MJ delivery.

## Warnings and micro-cues

The pass also adds compact operational warnings such as:

- `recentEffectStillRunning`
- `activeNudgeWarning`
- `doNotRestackSameNudge`
- `letQuestionLand`
- `pressureAlreadyInPlay`
- `letHandoffBreathe`

These are meant for **production readability**.
They are small enough to inspect in digests and tests.

## Relation to v180 repeat guards

v181 does **not** replace the v180 repeat guard.

v180 answers:

- should the same type of visible move be repeated too quickly?

v181 answers:

- is the previous move still doing work right now, and in what way?

So the relation is:

- repeat guard = coarse anti-jitter anti-repetition signal,
- intervention effect state = short-lived operational reading of the recent nudge.

They work together.

## Regie memory reuse

v181 reuses the existing medium-term regie memory rather than introducing another store.

`gmRegieMemory` now keeps compact effect-oriented summaries so the next beat can reuse:

- the recent nudge family,
- whether it is still running,
- whether it was relayed,
- whether it dissipated,
- whether a real scene break reset it.

This stays aligned with the rule:

**reuse state, do not recreate logic from scratch.**

## Why this pass matters

Without v181, the regie can become impatient.
It may treat every beat as if the previous nudge were already over.

That causes familiar failure modes:

- re-clarifying too early,
- stacking pressure while pressure is already active,
- repeating a handoff that players are already using,
- or misreading “not yet resolved” as “did nothing.”

v181 fixes that with a small, bounded layer.

The result is not a heavier game.
It is a **more patient and more credible regie**.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_posture_continuity_hysteresis_and_scene_transition_discipline_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`

because v181 is not a standalone subsystem.
It is a **small patience discipline** added on top of the already existing hidden regie chain.
