# JDR — GM successor residual decay, terminal dissipation, and ordinary-memory merge guide

## Goal

v189 made hidden GM regie able to keep only a **minimal residual memory** of a merged successor line.

v190 adds the missing final distinction:

**a residual merged-origin trace should not remain recallable forever. The regie should know when to let it linger briefly, when to merge it into ordinary medium-term memory, and when to clear any special residual status entirely.**

The practical goal is to answer questions such as:

- why is the merged-origin cue still briefly recallable here?
- why should it now stop being special and simply become part of ordinary regie memory?
- why should a scene break clear the residual trace completely?
- why should the system refuse to keep a post-merge trace recallable longer than needed?

## What the pass does not do

v190 does **not**:

- reopen successor birth or stabilization,
- recreate a second successor status,
- build a scheduler of delayed recalls,
- or rebalance posture / continuity / uptake / support shape.

It adds only a **small terminal residual-decay discipline**.

## Where v190 sits in the chain

The hidden chain now reads:

**scene transition → posture continuity → effect state → uptake / closure → support shape → line arbitration → primary-line lifecycle → successor birth → successor stabilization → successor normalization → successor residual memory**

then finally:

**successor residual decay → ordinary-memory merge → disappearance of special residual status**

This order matters.
The runtime should not try to dissipate a residual trace before it already knows:

- whether a successor was really normalized and merged,
- whether any residual trace still exists,
- whether the current line still genuinely wobbles,
- and whether a real scene break has cleared the picture outright.

## The new surface: `gmPrepRuntime.interventionSuccessorResidualDecay`

This is the v190 core surface.
It does not replace `interventionSuccessorResidualMemory`.
It reads the **terminal afterlife** of that residual trace.

Current fields include:

- `successorResidualDecayInferenceMode`
- `successorResidualState`
- `successorResidualDecayState`
- `successorResidualDecayReason`
- `successorResidualDecayDirective`
- `gradedDecaySolution`
- `mergedOriginCue`
- `keepResidualCueBriefly`
- `demoteResidualToOrdinaryMemory`
- `clearResidualSpecialTrace`
- `fullyDissipateResidualTrace`

The important point is not the field count.
The important point is that v190 keeps two planes separate:

1. **whether a residual trace still exists**,
2. **what should now happen to its special recallability**.

## Distinguish residual trace from residual decay

This is the main design rule of v190.

Examples:

- a merged-origin trace may still exist, yet only need to **linger briefly**,
- a trace may still exist but should now **merge into ordinary regie memory**,
- a trace may still be remembered in ordinary memory while its **special residual status is fully gone**,
- a scene break may clear the special trace immediately without implying that previous normalization was wrong.

So v190 refuses to equate:

- the existence of a trace,
- and the right for that trace to remain specially recallable.

## Residual-decay states

Current bounded residual-decay states are:

- `none`
- `linger_briefly`
- `merge_into_ordinary_memory`
- `fully_dissipated`
- `fresh_scene_reset`

### `none`

There is no meaningful residual special trace to dissipate.

### `linger_briefly`

The current line still wobbles enough that the residual cue may remain briefly available.
This is a temporary state, not a renewed successor regime.

### `merge_into_ordinary_memory`

The scene no longer needs a specially recallable residual trace.
The merged origin may still survive in medium-term regie memory, but not as a privileged special handle.

### `fully_dissipated`

The special residual trace should now disappear entirely.
Only ordinary memory remains.

### `fresh_scene_reset`

A real scene break clears any remaining special residual trace.

## The graded deterministic solutions

v190 makes the last step explicit with a small deterministic ladder:

1. **brief lingering**
   - keep the cue briefly while the wobble is real
2. **ordinary-memory merge**
   - demote the cue into ordinary regie memory once the wobble has cleared
3. **full dissipation**
   - remove any special residual status once that ordinary-memory merge has already had time to settle
4. **scene-break clearing**
   - clear immediately when a real scene break resets the line picture

This is intentionally small.
It is not a scheduler.
It is a bounded memory-dissipation rule.

## How the system decides

## 1. Reuse existing state first

v190 follows the same memory-economy rule as previous passes.
It first reuses:

- `interventionSuccessorResidualMemory`
- `sceneTransitionDiscipline`
- `interventionEffectState`
- `interventionUptakeState`
- medium-term regie memory

It does **not** create a second long-lived memory hierarchy.

## 2. Check whether a residual trace is even present

Before applying decay, the runtime checks:

- whether successor normalization has already happened,
- whether residual memory produced a real residual state,
- whether a real scene break already reset the picture.

If not, decay stays absent.

## 3. Keep brief lingering only while the wobble is real

If the current line is still contradicted, misdirected, or visibly wobbling,
`linger_briefly` remains legitimate.

This is not permission to preserve special handling indefinitely.
It is only permission to keep it **for one more short beat**.

## 4. Demote into ordinary memory once the wobble clears

If the residual trace has already shrunk back to `minimal_trace`,
and the current line is no longer wobbling,
the runtime can now explicitly decide:

- stop treating the trace as specially recallable,
- fold it into ordinary regie memory.

## 5. Fully dissipate the special trace

If the ordinary-memory merge has already happened,
and the scene stays stable,
then the special residual state should be cleared entirely.

This prevents a merged-origin cue from floating for too long as a pseudo-status.

## Rich mode versus simple mode

v190 keeps graceful degradation honest.

### Rich mode

When capability is good enough, the runtime can distinguish:

- active wobble requiring brief lingering,
- a trace ready to merge into ordinary memory,
- and a trace ready to disappear completely.

### Simple mode

Under weaker budget, the runtime falls back to a smaller rule:

- if the line still visibly wobbles, keep the trace briefly,
- otherwise fold it down quickly into ordinary memory,
- and clear it on a scene break.

This is what `successorResidualDecayInferenceMode = simple` is for.
The system stays honest:

- less nuance,
- no fake precision,
- but still a clean deterministic end state.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries residual-decay-oriented fields such as:

- `successorResidualDecayState`
- `successorResidualDecayReason`
- `successorResidualDecayDirective`
- `gradedDecaySolution`
- `keepResidualCueBriefly`
- `demoteResidualToOrdinaryMemory`
- `clearResidualSpecialTrace`
- `fullyDissipateResidualTrace`

Operationally this means:

- a wobbling line can justify one brief residual-lingering window,
- a stable line can absorb that cue into ordinary memory,
- and a settled line can stop carrying any special residual trace at all.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects residual decay as well.
This allows the table-facing contract to encode cues such as:

- keep the residual cue only briefly,
- merge the residual trace into ordinary regie memory,
- clear any special residual trace once the scene is settled,
- do not let a post-merge residual trace stay recallable longer than needed.

This matters because the contract is the last hidden step before visible MJ delivery.

## Regie memory reuse

v190 reuses the existing medium-term regie memory rather than introducing another store.
The next beat can therefore remember compactly:

- whether the trace is still briefly lingering,
- whether it has already merged into ordinary memory,
- whether the special residual status should now fully disappear.

This stays aligned with the main rule:

**reuse state, do not recreate logic from scratch.**

## Why this pass matters

Without v190, the regie can still become sticky after doing the right merge.
It may leave a merged-origin trace specially recallable for too long, which risks:

- pseudo-status creep,
- memory inflation,
- and hidden hesitation about whether the line is truly ordinary again.

v190 fixes that with a small bounded layer.
The result is not a heavier game.
It is a **cleaner terminal dissipation discipline for successor residual memory**.
