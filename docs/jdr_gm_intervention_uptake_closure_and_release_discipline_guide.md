# JDR — GM intervention uptake, closure, and release discipline guide

## Goal

v181 made hidden GM regie more patient by recognizing that a recent intervention may still be active for a beat or two.

v182 adds the next missing distinction:

**a nudge can still be active without the table really carrying it yet, and a line can already be carried by the table even though the previous effect has not fully dissipated.**

The practical goal is to answer questions such as:

- are the players already carrying the clarification that was just launched?
- is the line only partially taken up and worth leaving open a little longer?
- has the nudge been misread or diverted?
- did it fall flat without real uptake?
- has scene evolution already overtaken it?
- is one light reframe still legitimate, or should the GM release the line now?

## What the pass does not do

v182 does **not**:

- simulate player psychology,
- estimate hidden emotions,
- create a ledger of all open questions,
- build a social-planning subsystem,
- or replace posture / continuity / effect persistence.

It only adds a **small operational reception discipline**.

## Where v182 sits in the chain

The chain now reads:

**calibration → posture → intervention policy → MJ output contract**

then temporally:

**scene transition → posture continuity → light hysteresis → intervention effect state**

then operationally:

**table uptake → closure / release → optional single reframe**

That order matters.
The runtime should first ask whether the scene is continuous and whether the previous nudge is still active.
Only then should it ask whether the table has already taken over the line, whether space should be left open, or whether support should be reopened.

## The new surface: `gmPrepRuntime.interventionUptakeState`

This is the v182 core surface.
It does not replace `interventionEffectState`.
It reads the **table-side operational fate** of the recent line.

Current fields include:

- `recentNudgeType`
- `transitionKind`
- `continuityState`
- `effectState`
- `tableRelay`
- `relayCount`
- `uptakeInferenceMode`
- `uptakeState`
- `closureState`
- `uptakeDirective`
- `playersAlreadyCarryingIt`
- `doNotRestateTakenUpQuestion`
- `partialUptakeKeepSpace`
- `allowSingleReframe`
- `closureLikely`
- `uptakeStillInsufficient`
- `reframeCount`
- `tableResponseShapes`

The important point is not the field count.
The important point is that every field stays **bounded, readable, and decision-oriented**.

## Distinguish effect from uptake

This is the main design rule of v182.

A recent line may still be active while uptake remains weak.
Conversely, players may already be carrying the line while the previous effect is technically still landing.

Examples:

- a clarification question may still be active, but the table has not yet answered it in a usable way,
- a handoff may still be active, but the table is already clearly carrying the next move,
- a pressure line may still be active, yet scene evolution has already overtaken the original push,
- a compaction may have been partially absorbed, leaving room rather than requiring repetition.

This is why v182 treats **effect state** and **uptake state** as separate compact surfaces.

## Uptake states

Current bounded uptake states are:

- `none`
- `not_taken_up`
- `partially_taken_up`
- `taken_up`
- `misdirected`
- `abandoned`
- `overtaken`

### `none`

There is no recent line meaningful enough to constrain the next beat.

### `not_taken_up`

The recent line is still alive enough to matter, but the table has not yet visibly picked it up.
This usually means: be patient first, then consider a limited follow-up if needed.

### `partially_taken_up`

The table is engaging with the line, but not yet in a fully decisive way.
This is where the runtime should often **leave room rather than restack**.

### `taken_up`

The table is now clearly carrying the line.
This is the core “players already carrying it” case.
The GM should usually release the line rather than repeat it.

### `misdirected`

The table responded, but on a trajectory that does not really pick up the intended clarification / handoff line.
This is the main case where **one light reframe** can be legitimate.

### `abandoned`

The line is no longer really active and was not taken up enough to justify clean release.
A cautious reopening may become legitimate.

### `overtaken`

The scene changed enough that the line should be treated as surpassed rather than merely unfinished.

## Closure states

v182 also adds a small closure reading:

- `no_line`
- `open`
- `keep_space`
- `ready_to_release`
- `reframe_window_open`
- `reopen_support`
- `closed_as_overtaken`

This does not create a ticketing system.
It simply tells the regie whether the line should now be:

- left alone,
- given a bit more room,
- released,
- lightly reframed once,
- or cautiously reopened.

## How the system decides

## 1. Reuse recent regie state first

v182 follows the same memory-economy rule as earlier passes.
It first reuses:

- recent `scenePosture`,
- recent `interventionPolicy`,
- recent `sceneTransitionDiscipline`,
- recent `scenePostureContinuity`,
- recent `interventionEffectState`,
- recent medium-term regie memory.

It does **not** create a second long-lived tracker.

## 2. Read scene continuity and effect first

Before deciding uptake, the runtime reuses v180 and v181:

- are we still in the same scene?
- is posture still continuous?
- is the previous nudge still propagating or landing?
- was it contradicted or reset by a real scene break?

This prevents v182 from inventing continuity or effect on its own.

## 3. Inspect compact visible table response shapes

The runtime looks only at the recent exchange after the last visible GM line.
It uses a deliberately light reading of table rows, such as whether the table:

- gives a decisive declared step,
- asks another question back,
- or only produces ambient / non-committal motion.

This yields compact cues like:

- `relayCount`
- `tableResponseShapes`
- `decisiveRelayCount`
- `questionBackCount`

The point is not to infer minds.
It is to avoid **bad timing in regie follow-up**.

## 4. Decide uptake state

The runtime then decides whether the current line is:

- not yet taken up,
- partially taken up,
- genuinely carried,
- misdirected,
- abandoned,
- or overtaken.

This state feeds both:

- `interventionPolicy`,
- and `mjOutputContract`.

## 5. Decide release, closure, or one light reframe

Once uptake is known, the runtime decides whether to:

- release the line,
- keep space,
- reopen support,
- or allow **at most one** light reframe.

The one-shot discipline matters.
It avoids turning a useful follow-up into repetitive re-asking.

## Rich mode versus simple mode

v182 keeps graceful degradation honest.

### Rich mode

When capability is good enough, the runtime may more clearly distinguish:

- partial vs genuine uptake,
- misdirected relay,
- overtaking by scene evolution,
- and the one-shot reframe window.

### Simple mode

Under weaker budget, v182 falls back to a smaller rule:

- recent line still active or not,
- same scene or not,
- a few visible signs that the table is carrying it or not,
- therefore avoid repeating too early and release once uptake seems sufficient.

This is what `uptakeInferenceMode = simple` is for.
The system stays honest:

- less nuance,
- no fake social insight,
- but still better release discipline.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries uptake-oriented fields such as:

- `uptakeState`
- `closureState`
- `uptakeDirective`
- `playersAlreadyCarryingIt`
- `doNotRestateTakenUpQuestion`
- `partialUptakeKeepSpace`
- `allowSingleReframe`
- `closureLikely`
- `uptakeStillInsufficient`

Operationally, this means:

- a clarification already taken up can collapse back to silence,
- a partial response can be given room instead of being restated,
- a weak or misdirected line can authorize one light reframe,
- an overtaken line can be closed instead of protected.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now also reflects uptake and closure.
This allows the table-facing contract to encode cues such as:

- let players carry the line,
- do not restate a question already taken up,
- leave room for partial uptake,
- allow at most one light reframe,
- reopen support only if uptake remains weak or misdirected.

This is especially useful because the contract is the last hidden step before visible MJ delivery.

## Small production cues

The pass also adds compact cues meant to be readable in digests and tests, such as:

- `playersAlreadyCarryingIt`
- `doNotRestateTakenUpQuestion`
- `partialUptakeKeepSpace`
- `allowSingleReframe`
- `closureLikely`
- `uptakeStillInsufficient`

These are not decorative.
They are meant to keep runtime decisions inspectable.

## Regie memory reuse

v182 reuses the existing medium-term regie memory rather than introducing another store.
The next beat can therefore remember compactly:

- what the recent line was,
- whether the table took it up,
- whether closure is likely,
- whether one reframe has already been spent,
- whether the line was overtaken.

This remains aligned with the main rule:

**reuse state, do not recreate logic from scratch.**

## Why this pass matters

Without v182, the regie can become clumsy in a different way from pre-v181 impatience.
It may know that a recent line is still active, yet still fail to recognize that the table is already carrying it — or that the line was never really picked up.

That causes familiar failure modes:

- repeating a clarification already being answered,
- reclaiming a handoff players are already using,
- crowding a partial but useful answer,
- missing the one moment where a light reframe would help,
- or giving up on a line that merely needed one more beat.

v182 fixes that with a small, bounded layer.
The result is not a heavier game.
It is a **better release discipline for hidden GM regie**.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_posture_continuity_hysteresis_and_scene_transition_discipline_guide.md`
- `docs/jdr_gm_intervention_effect_persistence_active_nudge_and_decay_discipline_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`

because v182 is not a standalone subsystem.
It is a **small uptake / closure / release discipline** added on top of the existing hidden regie chain.
