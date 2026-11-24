# JDR — GM session pause-bookmark validity, absorption, and flattening rule guide

## Goal

v196 taught hidden GM regie to resume an open scene after a table pause from **one minimal mid-scene bookmark** instead of replaying the scene or inventing a fake retrospective close.

v197 adds the next missing distinction:

**an old mid-scene bookmark should stay special only briefly.**

The system must now decide, deterministically and without added noise:

- when the old bookmark is still the right explicit resume anchor,
- when that bookmark has already done its job and should be absorbed into ordinary restart state,
- and when the bookmark should simply be flattened because a stronger reset logic already took over.

## What the pass does not do

v197 does **not**:

- create a time-based aging system,
- estimate real-world elapsed time,
- create a campaign journal of bookmarks,
- add a fuzzy middle state between resume and reset,
- or reopen closure / carryover logic.

It adds a **short deterministic validity gate** on top of v196.

## Where v197 sits in the chain

The relevant macro chain now reads:

**session closure → stop authority → pause bookmark → bookmark validity → restart → carryover → carryover decay**

That order matters.

The bookmark-validity layer should not decide whether a pause exists.
It should only decide whether an **already known** mid-scene bookmark is still:

- a valid explicit resume anchor,
- already absorbed,
- or no longer worth keeping as a special contract.

## The new surface: `gmPrepRuntime.sessionPauseBookmarkValidity`

This is the v197 core surface.
It keeps the decision small and inspectable.

Current fields include:

- `sessionPauseBookmarkValidityState`
- `sessionPauseBookmarkValidityReason`
- `sessionPauseBookmarkValidityDirective`
- `bookmarkHandleHint`
- `bookmarkStillValidAsResume`
- `absorbBookmarkIntoOrdinaryRestart`
- `flattenOldBookmark`
- `clearBookmarkSpecialHandling`
- `doNotKeepBookmarkSpecialTooLong`

## Bounded validity states

### `none`

There is no old mid-scene bookmark that still deserves a special reading.
Play continues under ordinary state.

### `valid_mid_scene_resume`

The old bookmark is still close enough to the pause to reopen the same open scene directly.
This is the only real “keep it special” case.

### `absorb_into_ordinary_restart`

The bookmark already served its purpose.
The restart can now continue without keeping a special mid-scene bookmark contract alive.

### `flatten_to_reset`

A stronger macro logic already took over:

- a session close,
- an adventure close,
- an explicit carryover anchor,
- or another restart framing.

In that case, the old bookmark must not stay special.

### `fresh_scene_reset`

A real scene break clears the bookmark contract entirely.
This is not absorption.
This is a fresh reset.

## The deterministic progression

v197 deliberately avoids a fuzzy continuum.
The progression is small:

1. a pause creates a bookmark,
2. the immediate reopen may still use it as an explicit mid-scene anchor,
3. once that reopen happened, the bookmark is absorbed into ordinary restart state,
4. if a stronger macro logic took over first, the bookmark is flattened instead,
5. after absorption, it disappears as a special contract.

So the rule is:

**still valid once, then absorb, otherwise flatten.**

## How the system decides

## 1. Reuse the existing pause-resume surface first

v197 does not infer a bookmark from scratch.
It reuses:

- `sessionPauseResumeBookmark`
- `sessionRestartContract`
- `sessionCarryoverGate`
- `sessionClosureDiscipline`
- `sceneTransitionDiscipline`
- and the previous regie memory copy of bookmark validity, if present.

## 2. Check for hard invalidation first

Before keeping the bookmark special, the runtime asks whether another macro contract already superseded it.
Typical hard invalidators are:

- `scene_break`
- `session_soft_close`
- `adventure_close`
- explicit `carryover_anchor`

When those appear, the old bookmark should not stay special.

## 3. Keep the bookmark special only for the direct reopen

If the bookmark is still directly reopening the same open scene, v197 allows:

- `valid_mid_scene_resume`

This is intentionally narrow.
The bookmark is not meant to become a durable parallel state.

## 4. Absorb quickly after first service

When the bookmark already served the reopen and the restart is now simply continuing play, v197 chooses:

- `absorb_into_ordinary_restart`

This is the key anti-noise rule of the pass.

## 5. Clear the special handling

After absorption, the bookmark ceases to be a named special contract.
Ordinary state takes over.

## Rich mode versus simple mode

v197 keeps graceful degradation honest.

### Rich mode

The runtime may more clearly distinguish:

- direct reopen,
- ordinary absorbed restart,
- and flattening due to a stronger macro state.

### Simple mode

Under weaker budget, the rule shrinks to:

- if the bookmark is still clearly reopening the same scene right now, keep it once,
- otherwise absorb or flatten it,
- never keep a mushy middle state.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries bookmark-validity signals such as:

- `sessionPauseBookmarkValidityState`
- `sessionPauseBookmarkValidityReason`
- `sessionPauseBookmarkValidityDirective`
- `bookmarkStillValidAsResume`
- `absorbBookmarkIntoOrdinaryRestart`
- `flattenOldBookmark`
- `clearBookmarkSpecialHandling`
- `doNotKeepBookmarkSpecialTooLong`

Operationally this means:

- the immediate resume can still use the bookmark explicitly,
- the next beat can absorb it,
- and a stronger macro contract can flatten it instead of letting it linger.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects bookmark validity as well.
This lets the visible-output contract encode cues such as:

- use the old bookmark only as a brief resume anchor,
- absorb it into ordinary restart state,
- flatten it instead of forcing it to stay special,
- do not keep an old bookmark special for too long.

## Why this pass matters

Without v197, the system risks two opposite failures:

- treating the old bookmark as special for too long,
- or flattening it too early and losing the clean direct reopen that v196 introduced.

v197 fixes that with a very small rule.
It does not add another memory tier.
It keeps the bookmark **briefly useful, then gone**.

## Points intentionally not modified

This pass does **not** rebalance:

- session closure,
- stop authority,
- restart contract,
- carryover gate,
- carryover decay,
- or the micro-regie line logic.

It only decides how long a **mid-scene bookmark** remains special.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_session_stop_authority_table_pause_and_in_state_save_guide.md`
- `docs/jdr_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure_guide.md`
- `docs/jdr_gm_session_restart_minimal_resume_and_light_recap_contract_guide.md`
- `docs/jdr_gm_session_carryover_gate_explicit_anchor_selection_and_no_middle_state_rule_guide.md`
- `docs/jdr_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge_guide.md`

because v197 is not a standalone subsystem.
It is a **small anti-lingering rule** added to the pause/resume chain.
