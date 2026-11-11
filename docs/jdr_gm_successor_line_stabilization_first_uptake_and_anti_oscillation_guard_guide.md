# JDR — GM successor-line stabilization, first uptake, and anti-oscillation guard guide

## Goal

v186 made hidden GM regie better at deciding whether a successor line may be born at all.

v187 adds the next missing distinction:

**once a successor line has just been born, the regie should not treat it as automatically stable. It should know whether that successor is still fragile, already in first uptake, already stable enough, or at risk of oscillation because the GM would relay it twice, bounce back to the retired primary line, or open a competing successor too early.**

The practical goal is to answer questions such as:

- was the successor only just named and therefore should now breathe?
- has the table started carrying that successor enough that the first uptake should simply land?
- is the successor now stable enough to stop special handling?
- would another relay create oscillation rather than useful support?
- should the runtime refuse to bounce back toward the retired primary line?

## What the pass does not do

v187 does **not**:

- create a successor scheduler,
- build a queue of future relays,
- simulate hidden player psychology,
- or replace posture / effect / uptake / line arbitration / lifecycle / succession.

It adds a **small stabilization layer** on top of them.

## Where v187 sits in the chain

The hidden chain now reads:

**calibration → posture → intervention policy → MJ output contract**

then temporally:

**scene transition → posture continuity → effect state → uptake / closure → support shape → line arbitration → primary-line lifecycle → successor birth**

then, only when a successor has just been born:

**fresh-successor stabilization → first uptake / anti-oscillation guard**

That order matters.
The runtime should not try to stabilize a successor before it has already decided:

- whether the previous primary line is truly spent,
- whether succession is even legitimate,
- whether the successor is table-borne or relay-borne,
- and whether a real scene break resets the picture entirely.

## The new surface: `gmPrepRuntime.interventionSuccessorStabilization`

This is the v187 core surface.
It does not replace `interventionLineSuccession`.
It reads the **first operational afterlife** of a fresh successor line.

Current fields include:

- `successorStabilizationInferenceMode`
- `successorBirthState`
- `successorStabilizationState`
- `successorStabilizationReason`
- `successorStabilizationDirective`
- `letFreshSuccessorBreathe`
- `letFirstSuccessorUptakeLand`
- `doNotRelayFreshSuccessorTwice`
- `doNotBounceBackToRetiredPrimary`
- `doNotOpenCompetingSuccessor`
- `antiOscillationGuard`
- `successorNowStable`

The important point is not the field count.
The important point is that v187 keeps two planes separate:

1. **how the successor was born**,
2. **how that fresh successor should now be stabilized**.

## Distinguish successor birth from successor stabilization

This is the main design rule of v187.

Examples:

- a successor may be born through one light GM relay and still remain **fragile**,
- a successor may be born table-led and already be in **first uptake**,
- a successor may remain the same line but now be **stable**,
- a successor picture may become **oscillation_risk** if the GM tries to relay the same fresh successor again without table uptake,
- or if the runtime tries to reclaim a successor the table already took over.

So v187 refuses to equate:

- successor birth,
- and successor stabilization.

## Stabilization states

Current bounded stabilization states are:

- `none`
- `fragile`
- `first_uptake`
- `stable`
- `oscillation_risk`
- `fresh_scene_reset`

### `none`

There is no fresh successor picture to stabilize.
Typical cases:

- succession is still deferred,
- the successor is only latent,
- or there is no successor at all.

### `fragile`

A fresh successor was just named, but the table has not yet clearly carried it.
The correct move is usually:

- let it breathe,
- do not relay again immediately,
- do not open a competing successor.

### `first_uptake`

The successor has begun to be carried.
The correct move is usually:

- let that first uptake land,
- do not reclaim it,
- do not bounce back to the retired primary line.

### `stable`

The successor no longer needs special birth handling.
It can now be treated as the current small stable line.
This is still not a scheduler state.
It is simply the point where v187 stops overprotecting the fresh birth.

### `oscillation_risk`

The successor picture is wobbling in a bad way.
Typical cases:

- the GM would relay the same fresh successor twice,
- the runtime would reopen the retired primary line,
- or a competing successor would be opened before the first one stabilizes.

The correct move is usually:

- freeze the picture,
- stay lighter,
- and wait for clearer uptake.

### `fresh_scene_reset`

A real scene break reset the whole picture.
This is not “successor stabilization” in the ordinary sense.
It is a reminder not to drag succession logic across a true scene break.

## How the system decides

## 1. Reuse recent regie state first

v187 continues the memory-economy rule.
It first reuses:

- `interventionLineLifecycle`
- `interventionLineSuccession`
- recent uptake cues
- recent regie memory summaries of succession and stabilization

It does **not** create a new queue of pending successor actions.

## 2. Confirm that a fresh successor picture even exists

Before deciding stabilization, the runtime reuses v185–v186:

- is the previous primary line truly spent or retired?
- did succession stay deferred or latent?
- is the new line really a successor, or actually a fresh scene line?

This filters out false stabilization work.

## 3. Decide whether the successor is fragile, landing, stable, or oscillating

Only then does the runtime ask whether the fresh successor:

- was just named and still needs room,
- is already in first uptake,
- is stable enough,
- or is becoming noisy through repeated relay / bounce-back / competition.

## 4. Apply the anti-oscillation guard

If the successor picture is unstable, the runtime adds a small visible discipline:

- do not relay the same fresh successor twice,
- do not bounce back to the retired primary line,
- do not open a competing successor too early.

## Rich mode versus simple mode

v187 keeps graceful degradation honest.

### Rich mode

When capability is good enough, the runtime may more clearly distinguish:

- fragile successor,
- first uptake,
- stable successor,
- oscillation risk.

### Simple mode

Under weaker budget, v187 falls back to a smaller rule:

- if a fresh successor was just named, let it breathe,
- if the table clearly carries it, let first uptake land,
- if the picture wobbles, freeze it instead of relaying again.

This is what `successorStabilizationInferenceMode = simple` is for.
The system stays honest:

- less nuance,
- no fake social brilliance,
- but still a cleaner anti-oscillation discipline.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries stabilization-oriented fields such as:

- `successorStabilizationState`
- `successorStabilizationReason`
- `successorStabilizationDirective`
- `letFreshSuccessorBreathe`
- `letFirstSuccessorUptakeLand`
- `doNotRelayFreshSuccessorTwice`
- `doNotBounceBackToRetiredPrimary`
- `doNotOpenCompetingSuccessor`
- `antiOscillationGuard`

Operationally, this means:

- a fresh relay-born successor can stay light and then breathe,
- a player-borne successor can collapse back to silence because the table is already carrying it,
- an oscillating successor picture can freeze rather than retrigger another visible relay.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects stabilization as well.
This allows the table-facing contract to encode cues such as:

- let a fresh successor breathe before relaying again,
- let first successor uptake land,
- do not relay the same fresh successor twice,
- do not bounce back to a retired primary line,
- do not open a competing successor before the first one stabilizes.

This matters because the contract is the last hidden step before visible MJ delivery.

## Regie memory reuse

v187 reuses the existing medium-term regie memory rather than introducing another store.
The next beat can therefore remember compactly:

- whether a fresh successor was fragile,
- whether first uptake had started,
- whether the successor had become stable,
- whether an anti-oscillation guard was active.

This stays aligned with the main rule:

**reuse state, do not recreate logic from scratch.**

## Why this pass matters

Without v187, the regie may know that a successor line has just been born, yet still make muddy moves such as:

- relaying the same fresh successor twice,
- reopening the retired primary line because the successor still feels fragile,
- opening another successor before the first one stabilized,
- or failing to recognize that the table has already taken over the fresh successor.

v187 fixes that with a small bounded layer.
The result is not a smarter-looking but heavier game.
It is a **cleaner stabilization discipline for fresh successor lines in hidden GM regie**.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_line_arbitration_primary_line_selection_and_dormant_line_guard_guide.md`
- `docs/jdr_gm_primary_line_lifecycle_spend_retirement_and_successor_gate_guide.md`
- `docs/jdr_gm_successor_line_birth_inheritance_and_minimal_succession_guard_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`

because v187 is not a standalone subsystem.
It is a **small fresh-successor stabilization layer** added on top of the existing hidden regie chain.
