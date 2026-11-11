# JDR — GM successor-line normalization, protection decay, and clean merge guide

## Goal

v187 made hidden GM regie better at stabilizing a fresh successor line.

v188 adds the next missing distinction:

**once a successor line is already stable enough, the regie should stop treating it as a forever-special fresh successor. It should know when to keep special protection for one more beat, when to let that protection decay, and when to merge the successor cleanly into the ordinary current line without reopening special successor handling.**

The practical goal is to answer questions such as:

- is this successor still special enough to protect for one more beat?
- has it become stable enough that protection should now decay rather than be restacked?
- is the successor now ordinary enough to be treated as the current line without a special label?
- should the runtime refuse to reopen fresh-successor handling when no real new break occurred?
- how can the system normalize a successor without re-litigating line birth or line stabilization every beat?

## What the pass does not do

v188 does **not**:

- create a scheduler of merges,
- reopen posture / continuity / uptake / support-shape equilibrium,
- rebuild line arbitration,
- replace lifecycle / succession / stabilization,
- or create another heavy status machine.

It adds a **small normalization layer** on top of the already existing chain.

## Structural anti-loop rule

This pass is intentionally constrained.
It modifies only the points that must consume successor stabilization and turn it into normal current-line handling.

### Affected points in v188

- `gmPrepRuntime.interventionSuccessorNormalization`
- `gmPrepRuntime.interventionPolicy`
- `gmPrepRuntime.mjOutputContract`
- `gmPrepRuntime.pipeline.compact`
- `gmPrepRuntime.pipeline.tableOutput`
- `gmRegieMemory.interventionSuccessorNormalization`
- `promptDossier.gmSystemPromptKit.successorLineNormalizationRules`
- hidden GM prep prompt wording
- `/gm-regie` successor-normalization digest exposure

### Explicitly not rebalanced in v188

These layers are consumed as inputs but are **not** re-opened as balance questions:

- scene posture,
- transition discipline,
- posture continuity,
- intervention effect persistence,
- intervention uptake / closure,
- targeted support shape,
- line arbitration,
- primary-line lifecycle,
- successor birth,
- successor stabilization.

This matters because v188 is not a new arbitration pass.
It is only the point where a stabilized successor stops being handled as exceptional.

## Where v188 sits in the chain

The hidden chain now reads:

**calibration → posture → intervention policy → MJ output contract**

then temporally:

**scene transition → posture continuity → effect state → uptake / closure → support shape → line arbitration → primary-line lifecycle → successor birth → successor stabilization**

then, only once the successor is already stable enough:

**successor normalization → protection decay → clean merge into the ordinary current line**

That order matters.
The runtime should not try to normalize a successor before it has already decided:

- that the previous primary line is really spent,
- that a successor was legitimate,
- that the successor actually stabilized,
- and that the scene did not reset through a real break.

## The new surface: `gmPrepRuntime.interventionSuccessorNormalization`

This is the v188 core surface.
It does not replace `interventionSuccessorStabilization`.
It reads the **operational dissipation of fresh-successor special handling**.

Current fields include:

- `successorNormalizationInferenceMode`
- `successorNormalizationState`
- `successorNormalizationReason`
- `successorNormalizationDirective`
- `specialSuccessorProtectionActive`
- `successorProtectionDecaying`
- `mergeSuccessorIntoCurrentLine`
- `clearSuccessorSpecialHandling`
- `doNotReopenSuccessorProtection`
- `successorNowNormalized`
- `successorCandidate`

The important point is not the field count.
The important point is that v188 keeps two planes separate:

1. **whether a successor has stabilized**,
2. **whether its special protection should still exist at all**.

## Distinguish stabilization from normalization

This is the main design rule of v188.

Examples:

- a successor may already be **stable** but still deserve **one more beat of protection**,
- a successor may be stable enough that protection should now be **decaying**,
- a successor may be stable and already decayed enough to be **normalized**,
- and once normalized, the runtime should **not reopen fresh-successor handling** without a real new break or contradiction.

So v188 refuses to equate:

- successor stabilization,
- and successor normalization.

## Normalization states

Current bounded normalization states are:

- `none`
- `protected`
- `decaying`
- `normalized`
- `fresh_scene_reset`

### `none`

There is no stabilized successor picture that needs normalization.
Typical cases:

- no successor exists,
- the successor is still only fragile,
- or succession was never truly active.

### `protected`

The successor is stable enough to exist clearly, but still deserves one more beat of special handling.
Typical cases:

- a newly stabilized successor that should not yet be stripped of protection immediately.

### `decaying`

The successor no longer needs fully fresh-special treatment.
The correct move is usually:

- let protection decay,
- do not reopen the same successor question,
- prepare the line to become ordinary current-line handling.

### `normalized`

The successor is now ordinary enough to be treated as the current line.
The correct move is usually:

- merge it into the current line,
- clear fresh-successor handling,
- and refuse to reopen special successor protection without a real new reason.

### `fresh_scene_reset`

A true scene break resets the picture.
This is not ordinary normalization.
It is a reminder not to drag successor-protection logic across a real reset.

## How the system decides

## 1. Reuse recent regie state first

v188 continues the memory-economy rule.
It first reuses:

- `interventionLineSuccession`
- `interventionSuccessorStabilization`
- `interventionLineLifecycle`
- recent uptake cues
- recent medium-term regie memory summaries of successor normalization

It does **not** create a new normalization ledger.

## 2. Confirm that normalization is even relevant

Before deciding normalization, the runtime reuses v185–v187:

- is the previous primary line already retired?
- does a successor exist?
- did that successor become stable enough?
- did a real scene break reset the whole picture?

This filters out false normalization work.

## 3. Decide whether protection is still active, decaying, or gone

Only then does the runtime ask whether the stabilized successor:

- still needs one beat of special protection,
- should now let that protection decay,
- or should already be treated as an ordinary current line.

## 4. Apply the anti-reopening guard

If normalization is already decaying or done, the runtime adds a small visible discipline:

- do not reopen fresh-successor handling,
- do not reintroduce special protection without a real new break,
- merge cleanly into the current line instead of looping back into special status.

## Rich mode versus simple mode

v188 keeps graceful degradation honest.

### Rich mode

When capability is good enough, the runtime may more clearly distinguish:

- protected successor,
- protection decay,
- normalized successor,
- fresh-scene reset.

### Simple mode

Under weaker budget, v188 falls back to a smaller rule:

- if a successor is still freshly stabilized, keep protection briefly,
- if the table keeps carrying it, let protection decay,
- if decay is already done, treat it as the current line and do not reopen special handling.

This is what `successorNormalizationInferenceMode = simple` is for.
The system stays honest:

- less nuance,
- no fake social intelligence,
- but still a cleaner merge discipline.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries normalization-oriented fields such as:

- `successorNormalizationState`
- `successorNormalizationReason`
- `successorNormalizationDirective`
- `specialSuccessorProtectionActive`
- `successorProtectionDecaying`
- `mergeSuccessorIntoCurrentLine`
- `clearSuccessorSpecialHandling`
- `doNotReopenSuccessorProtection`
- `successorNowNormalized`

Operationally, this means:

- a stable successor can stay protected one beat longer,
- that protection can decay without reopening the same issue,
- and a normalized successor can be treated as the current line without special labeling.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects normalization as well.
This allows the table-facing contract to encode cues such as:

- keep successor-specific protection active for one more beat,
- let successor protection decay without reopening the same question,
- treat the successor as the current line without special label,
- clear fresh-successor handling once normalized,
- do not reopen special successor protection without a real new break.

This matters because the contract is the last hidden step before visible MJ delivery.

## Regie memory reuse

v188 reuses the existing medium-term regie memory rather than introducing another store.
The next beat can therefore remember compactly:

- whether a stabilized successor was still protected,
- whether protection was already decaying,
- whether the successor is now normalized,
- and whether special handling must not be reopened.

This stays aligned with the main rule:

**reuse state, do not recreate logic from scratch.**

## Why this pass matters

Without v188, the regie can become clumsy in a new way.
It may stabilize a successor correctly and then keep treating it forever as a fragile special successor.

That causes familiar failure modes:

- endlessly re-protecting a line the table already carries cleanly,
- reopening successor handling every beat,
- failing to merge a line back into ordinary current-line behavior,
- or dragging special handling across a scene that already moved on.

v188 fixes that with a small bounded layer.
The result is not a heavier game.
It is a **cleaner dissipation and merge discipline for successor lines**.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_primary_line_lifecycle_spend_retirement_and_successor_gate_guide.md`
- `docs/jdr_gm_successor_line_birth_inheritance_and_minimal_succession_guard_guide.md`
- `docs/jdr_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`

because v188 is not a standalone subsystem.
It is a **small successor-normalization layer** added after stabilization and before the line returns to ordinary current-line handling.
