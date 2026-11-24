# JDR — GM successor residual memory, minimal recall, and no-double-status guard guide

## Goal

v188 made hidden GM regie better at normalizing a stabilized successor line:

- keep successor-specific protection only while it is still useful,
- let that protection decay cleanly,
- merge the successor back into the ordinary current line,
- and refuse to reopen fresh-successor handling for free.

v189 adds the next missing distinction:

**once a successor has been normalized and merged, the system may still need a tiny residual memory of that merged origin — but that trace must remain a memory cue, not a second live status.**

The practical goal is to answer questions such as:

- what should still remain recallable after a successor was cleanly merged?
- when is a silent minimal trace enough?
- when may the regie briefly recall the merged origin because the current line wobbles?
- why must that recall not recreate a protected successor state?
- why should a scene break clear the residual trace rather than preserve it?

## What the pass does not do

v189 does **not**:

- reopen successor stabilization,
- recreate special successor protection,
- create a second hidden status for the same line,
- build a merge scheduler,
- or retouch the already stabilized balance layers.

It adds only a **small post-merge residual-memory discipline**.

## Anti-loop design note

This pass was explicitly constrained so it would not loop back over already stabilized structural balances.

### Modified in v189

- `interventionSuccessorResidualMemory`
- `interventionPolicy`
- `mjOutputContract`
- hidden GM prep prompt wording
- `gmSystemPromptKit.successorResidualMemoryRules`
- regie memory summaries and `/gm-regie` residual-memory digest exposure
- `generation_manifest.py`
- dedicated v189 tests and dedicated documentation

### Deliberately left intact in v189

- scene posture
- transition discipline
- posture continuity / hysteresis
- intervention effect persistence
- intervention uptake / closure
- targeted re-entry support shape
- line arbitration
- primary-line lifecycle
- successor birth
- successor stabilization
- successor normalization

Those layers are still consumed as inputs.
They were not rebalanced in this pass.

## Where v189 sits in the chain

The hidden chain now reads:

**calibration → posture → intervention policy → MJ output contract**

then temporally:

**scene transition → posture continuity → intervention effect → uptake / closure → targeted support shape**

then line-wise:

**line arbitration → primary-line lifecycle → successor birth → successor stabilization → successor normalization**

then, only after the successor is normalized:

**successor residual memory → minimal recall if needed → explicit no-double-status guard**

This order matters.
The runtime should not invent a residual merged-origin cue before it already knows:

- that the successor was truly normalized,
- that special successor handling already decayed,
- and that the current line is now the ordinary active line again.

## The new surface: `gmPrepRuntime.interventionSuccessorResidualMemory`

This is the v189 core surface.
It does not replace `interventionSuccessorNormalization`.
It reads the **minimal post-merge trace** that may still matter.

Current fields include:

- `successorResidualInferenceMode`
- `transitionKind`
- `currentPrimaryLine`
- `successorCandidate`
- `successorNormalizationState`
- `successorResidualState`
- `successorResidualReason`
- `successorResidualDirective`
- `mergedOriginCue`
- `keepMergedOriginCue`
- `recallMergedOriginOnlyIfNeeded`
- `residualTraceIsNotSpecialHandling`
- `doNotCreateDoubleStatus`
- `doNotReinflateMergedSuccessor`
- `residualTraceAvailable`
- `summary`
- `memoryUse`

The important point is not the field count.
The important point is that v189 keeps two planes separate:

1. **the current line remains the only active current line**,
2. **the merged origin may remain available as a minimal memory cue**.

## Residual states

Current bounded residual states are:

- `none`
- `minimal_trace`
- `recall_if_needed`
- `fresh_scene_reset`

### `none`

There is no meaningful residual successor trace to preserve.
Typical cases:

- no successor was recently normalized,
- the successor never reached clean merge,
- or the current situation does not justify keeping even a small cue.

### `minimal_trace`

A silent merged-origin cue remains available, but it should not visibly steer the scene.
Typical cases:

- a successor was normalized and cleanly merged,
- the current line is now carrying the scene normally,
- and the runtime only wants a compact reminder that this line came from a recent merge.

### `recall_if_needed`

The merged origin may be recalled briefly if the current line visibly wobbles.
Typical cases:

- the line is contradicted,
- the table relays it in a misdirected way,
- or the merged current line needs one compact reminder of where it came from.

This is still **not** a permission to recreate a special successor status.

### `fresh_scene_reset`

A real scene break clears the residual merged-origin trace.
This is different from “trace no longer useful.”
It means the runtime should stop carrying that merged-origin cue across the break.

## Distinguish residual trace from live status

This is the main design rule of v189.

A merged successor may still leave a trace without remaining a live special object.

Examples:

- a normalized successor can keep a silent memory cue without regaining special protection,
- a contradiction can justify a brief recall of the merged origin without reopening successor handling,
- a scene break can clear the residual trace without implying that normalization failed,
- a current line may wobble while the correct response remains a **memory-based recall**, not a second birth/stabilization cycle.

So v189 refuses to equate:

- **what stays recallable**,
- and **what is still specially active**.

## How the system decides

## 1. Reuse recent regie state first

v189 continues the memory-economy rule.
It first reuses existing recent surfaces:

- `sceneTransitionDiscipline`
- `interventionEffectState`
- `interventionUptakeState`
- `interventionSuccessorNormalization`
- medium-term regie memory

It does **not** create a second post-merge state machine.

## 2. Confirm that a real normalized merge happened

Before building residual memory, the runtime first checks whether the successor is already:

- normalized,
- merged into the current line,
- and no longer under special successor protection.

If not, residual memory stays absent.

## 3. Read whether the current line is wobbling

Only then does the runtime ask whether the merged current line now needs a tiny recalled cue.
Typical signals include:

- `effectState = contradicted`
- `uptakeState = misdirected`
- `uptakeState = abandoned`

This stays deliberately small.
The point is not to infer subtle psychology.
It is to avoid either:

- forgetting the merged origin too early,
- or re-inflating it into a hidden second status.

## 4. Map that to one residual state

Only after the above does the runtime select:

- no residual trace,
- silent minimal trace,
- brief recall if needed,
- or fresh-scene reset.

This becomes `successorResidualState`.

## 5. Apply the no-double-status guard

If a residual trace exists, the runtime adds a small explicit discipline:

- the trace remains memory-only,
- do not treat it as special handling,
- do not create a second parallel status,
- do not re-inflate the merged successor from memory alone.

## Rich mode versus simple mode

v189 keeps graceful degradation honest.

### Rich mode

When capability is high enough, the runtime can distinguish more clearly:

- a silent minimal trace,
- a brief recall-if-needed state,
- and a clean scene-reset clearing of that trace.

### Simple mode

Under weaker budget, v189 falls back to a smaller rule:

- if the successor is normalized, keep at most one silent merged-origin cue,
- if the current line is visibly contradicted or misdirected, allow only a brief recall cue,
- if the scene breaks, clear that cue.

This is what `successorResidualInferenceMode = simple` is for.
The system stays honest:

- less nuance,
- no fake deep memory magic,
- but still a cleaner post-merge recall discipline.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries residual-memory-oriented fields such as:

- `successorResidualState`
- `successorResidualReason`
- `successorResidualDirective`
- `mergedOriginCue`
- `keepMergedOriginCue`
- `recallMergedOriginOnlyIfNeeded`
- `residualTraceIsNotSpecialHandling`
- `doNotCreateDoubleStatus`
- `doNotReinflateMergedSuccessor`
- `residualTraceAvailable`

Operationally this means:

- a normalized line can quietly keep a merged-origin cue,
- a contradiction can permit recall of that cue,
- and the system must still refuse to restore a parallel special successor status.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects successor residual memory as well.
This allows the table-facing contract to encode cues such as:

- keep only a silent minimal trace of the merged origin,
- recall the merged origin only if the current line really needs it,
- treat the residual cue as memory, not as a special status,
- forbid carrying current-line handling and successor-special handling in parallel,
- forbid re-inflating a merged successor from memory alone.

This matters because the contract is the last hidden step before visible MJ delivery.

## Regie memory reuse

v189 reuses the existing medium-term regie memory rather than introducing another store.
The next beat can therefore remember compactly:

- that a successor was recently normalized,
- that only a minimal merged-origin trace remains,
- whether brief recall is still legitimate,
- and that this trace must not recreate a second status.

This stays aligned with the main rule:

**reuse state, do not recreate logic from scratch.**

## Why this pass matters

Without v189, the regie can become clumsy in a subtler way.
It may normalize a successor correctly and then either:

- forget its merged origin too early,
- or keep acting as if that origin were still a live special status.

That causes familiar failure modes:

- losing a useful merged-origin cue that could help a wavering current line,
- reopening successor-special handling from memory alone,
- carrying current-line behavior and successor-special behavior in parallel,
- or reintroducing a hidden double status after a clean merge.

v189 fixes that with a small bounded layer.
The result is not a heavier game.
It is a **cleaner residual-memory discipline after successor merge**.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_successor_line_normalization_protection_decay_and_clean_merge_guide.md`
- `docs/jdr_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard_guide.md`
- `docs/jdr_gm_successor_line_birth_inheritance_and_minimal_succession_guard_guide.md`
- `docs/jdr_gm_primary_line_lifecycle_spend_retirement_and_successor_gate_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`

because v189 is not a standalone subsystem.
It is a **small post-merge residual-memory layer** added after successor normalization and before the merged origin fully disappears into ordinary regie memory.
