# JDR — GM successor-line birth, inheritance, and minimal succession guard guide

## Goal

v185 made hidden GM regie better at deciding when the current primary line is still alive, merely carried by the table, already spent, or retired enough that a successor line may legitimately appear.

v186 adds the next missing distinction:

**once a successor becomes possible, the regie should know whether that successor must still stay deferred, merely remain latent, is already borne by the table, needs at most one light named relay, or should not be treated as a successor at all because the scene actually broke.**

The practical goal is to answer questions such as:

- why must a successor line still wait even though the table has started moving?
- why is the next line only latent and not yet legible enough to name?
- why is the table already carrying the successor without needing a new MJ push?
- why is one light relay legitimate here without reopening heavy pressure?
- why should a scene break produce a fresh line rather than a successor?

## What the pass does not do

v186 does **not**:

- create a scheduler of future lines,
- maintain a queue of successors waiting backstage,
- build a thread planner,
- or replace lifecycle / support shape / line arbitration.

It adds a **small bounded successor-birth discipline**.

## Where v186 sits in the chain

The hidden chain now reads:

**calibration → posture → intervention policy → MJ output contract**

then temporally:

**scene transition → posture continuity → light hysteresis → intervention effect state**

then operationally:

**table uptake → closure / release → support shape → recent-line arbitration → primary-line lifecycle**

then, only after that:

**successor-line birth → inheritance or reset → minimal relay guard**

This order matters.
The runtime should not invent a successor before it already knows:

- which line was primary,
- whether that line is still alive or already spent,
- whether a re-entry is still about the same line,
- and whether a real scene break reset the scene instead of continuing it.

## The new surface: `gmPrepRuntime.interventionLineSuccession`

This is the v186 core surface.
It does not replace `interventionLineLifecycle`.
It reads the **bounded birth state of a possible successor line**.

Current fields include:

- `successionInferenceMode`
- `transitionKind`
- `currentPrimaryLine`
- `successorCandidate`
- `successorBirthState`
- `successorBirthReason`
- `successorBirthDirective`
- `successorBirthAllowed`
- `successorMustStayLight`
- `successorShouldInheritCurrentHandle`
- `successorRequiresNamedRelay`
- `doNotForceSuccessorFromRetiredPrimary`
- `sceneBreakStartsFreshLine`

The important point is not the field count.
The important point is that v186 keeps three different questions apart:

1. **may the current primary line yield now?**
2. **is a successor actually legible yet?**
3. **if yes, is that successor table-borne, GM-relayed, or not really a successor because the scene reset?**

## Successor birth states

Current bounded successor birth states are:

- `none`
- `deferred`
- `latent`
- `player_borne`
- `gm_relay`
- `fresh_scene_reset`

### `none`

There is no meaningful successor picture yet.
Either no primary line existed, or no bounded succession decision is needed.

### `deferred`

The current primary line is not really spent yet.
The regie should not start naming a successor.

### `latent`

A successor may become possible, but the next handle is not legible enough yet.
The correct move is to leave a small gap rather than force a successor prematurely.

### `player_borne`

The table has already opened the next usable handle itself.
The regie should let the successor stay table-led instead of reclaiming it.

### `gm_relay`

A successor is legitimate, but it only needs **one light named relay**.
This is not a new pressure package.
It is a minimal handoff or reanchor move that names the new handle once and returns the floor.

### `fresh_scene_reset`

A real scene break starts a fresh line.
The runtime must not pretend that the next line is a successor inheriting from the old one.

## Distinguish successor inheritance from fresh reset

This is the main design rule of v186.

A successor may still **inherit the current handle** without being a full continuation of the previous primary line.
By contrast, a **scene break** should create a fresh line, not a successor.

Examples:

- players answer the first question and immediately pivot to the next actionable angle: this may be a successor that inherits the current handle,
- the GM names that angle once and yields back: this is `gm_relay`,
- the table already runs with that new angle: this is `player_borne`,
- the scene breaks and a new location or beat starts: this is `fresh_scene_reset`, not succession.

## How the system decides

## 1. Reuse primary-line lifecycle first

v186 obeys the memory-economy rule.
It first reuses:

- `interventionLineLifecycle`
- `interventionLineArbitration`
- `interventionSupportShape`
- `interventionUptakeState`
- medium-term regie memory

It does **not** create a new ledger of candidate lines.

## 2. Refuse succession while the primary line is still alive or carried

If the current primary line is still `live` or `carried`, v186 stays in:

- `deferred`

This means:

- do not force a successor,
- do not pretend a weak tangent is already the next line,
- and do not use succession as an excuse for new pressure.

## 3. Distinguish a table-borne successor from a merely possible one

If the primary line is spent or retired and the table already clearly carries the next handle, the successor becomes:

- `player_borne`

If the successor is possible but not yet legible enough, it remains:

- `latent`

This keeps the regie from over-claiming authorship of a line that the table already opened, while also preventing premature naming of a successor that is still fuzzy.

## 4. Allow one light named relay only when needed

If a successor is legitimate but still needs a small visible naming move, v186 selects:

- `gm_relay`

This relay must remain light:

- inherit the current handle,
- name the successor once,
- return the floor,
- do not stack extra pressure.

## 5. Treat scene break as fresh line

If a real scene break occurred, succession collapses to:

- `fresh_scene_reset`

This matters because otherwise the runtime could drag continuity across a break that should actually refresh the line picture.

## Rich mode versus simple mode

v186 keeps graceful degradation honest.

### Rich mode

When capability is good enough, the runtime can more clearly distinguish:

- deferred vs latent,
- player-borne vs GM-relayed successor,
- inherited-handle succession vs fresh scene reset.

### Simple mode

Under weaker budget, the runtime falls back to a smaller rule:

- if the current primary line is not spent, defer,
- if the table is clearly carrying the next handle, leave it table-led,
- if a scene break occurred, treat the next line as fresh,
- otherwise keep the successor latent or use one light relay only.

This is what `successionInferenceMode = simple` is for.

The system stays honest:

- less nuance,
- no fake thread-planning,
- but still better successor discipline.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries succession-oriented fields such as:

- `successorBirthState`
- `successorBirthReason`
- `successorBirthDirective`
- `successorBirthAllowed`
- `successorMustStayLight`
- `successorShouldInheritCurrentHandle`
- `successorRequiresNamedRelay`
- `doNotForceSuccessorFromRetiredPrimary`
- `sceneBreakStartsFreshLine`

Operationally this means:

- a player-borne successor can collapse visible intervention back to silence,
- a GM-relayed successor can stay a one-shot compact relay rather than a new dramatic push,
- a latent successor can remain unnamed,
- a scene break can block false continuity.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects successor birth as well.
This allows the table-facing contract to encode cues such as:

- let a player-borne successor stay table-led,
- if a successor is named, keep it light and inherit the current handle,
- use one named relay then return the floor,
- treat a scene break as a fresh line, not a successor,
- forbid forcing a successor before it is legible,
- forbid using successor birth as an excuse for extra pressure.

This matters because the contract is the last hidden step before visible MJ delivery.

## Regie memory reuse

v186 reuses the existing medium-term regie memory rather than creating another store.
The next beat can therefore remember compactly:

- whether succession was still deferred,
- whether a successor was only latent,
- whether the table had already opened it,
- whether one light named relay was preferred,
- whether the next line should be treated as fresh because of scene break.

This remains aligned with the main rule:

**reuse state, do not recreate logic from scratch.**

## Why this pass matters

Without v186, the regie may correctly retire a primary line yet still stay vague about what comes next.
That leads to familiar failure modes:

- opening a successor too early,
- claiming a successor the table already opened,
- using the birth of a successor to smuggle in extra pressure,
- or pretending continuity through a scene break.

v186 fixes that with a small bounded layer.
The result is not a scheduler.
It is a **cleaner minimal succession discipline for hidden GM regie**.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_line_arbitration_primary_line_selection_and_dormant_line_guard_guide.md`
- `docs/jdr_gm_primary_line_lifecycle_spend_retirement_and_successor_gate_guide.md`
- `docs/jdr_gm_targeted_reentry_support_shape_and_non_mixing_guard_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`

because v186 is not a standalone subsystem.
It is a **small successor-birth layer** added on top of the existing hidden regie chain.
