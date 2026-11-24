# JDR — GM session resume-handle decay, ordinary-scene merge, and light reentry comfort cues guide

## Goal

v198 solved the last visible residue of the old mid-scene bookmark:

- one brief handoff to the current handle,
- then no more bookmark wording.

The remaining weakness was smaller but real:

**even after the old bookmark disappears, the current handle may still remain implicitly over-marked as a “restart handle” for too long.**

v199 adds a bounded rule for that final decay.

At the same time, the pass introduces **two tiny table-facing quality-of-life improvements** that stay in the same lane:

- one optional **short ambient reentry cue**,
- one optional **clean one-shot naming of the current handle** for player comfort.

The point is not to add a new restart subsystem.
The point is to let a resumed scene become ordinary again quickly, while making the reentry beat a little easier and a little warmer for the table.

## What the pass does not do

v199 does **not**:

- create a new restart planner,
- create a long-lived “resume handle tracker”,
- reopen carryover logic,
- replace scene rhythm,
- or add decorative narration by default.

It only adds a **small terminal decay rule** plus two **tiny optional comfort cues**.

## Where v199 sits in the chain

The relevant late-session chain now reads:

**session closure → stop authority → pause bookmark → bookmark validity → bookmark handoff → resume-handle decay**

The order matters.

v199 should not decide before the system already knows:

- whether this was a real table pause,
- whether the old bookmark was still valid,
- whether it has already been absorbed,
- and whether the current handle has already taken over.

Only then can the runtime decide whether the current handle still needs one brief “restart” marking or should already be treated as just the ordinary handle of the scene.

## The new surface: `gmPrepRuntime.sessionResumeHandleDecay`

This is the core v199 surface.

It reads the final decay of restart-specific marking around the current handle.

Current fields include:

- `sessionResumeHandleDecayInferenceMode`
- `sessionResumeHandleDecayState`
- `sessionResumeHandleDecayReason`
- `sessionResumeHandleDecayDirective`
- `currentHandleHint`
- `resumeHandleStillMarked`
- `mergeResumeHandleIntoOrdinaryScene`
- `clearResumeHandleSpecialMarking`
- `fullyDissipateResumeHandle`
- `doNotKeepMarkingResumeHandle`
- `allowOneAmbientReentryCue`
- `offerExplicitCurrentHandleCue`
- `doNotOverdecorateReentryBeat`

The important point is not field count.
The important point is that this surface remains **short-lived, bounded, and inspectable**.

## States

### `none`

No special resume-handle decay is currently needed.

### `brief_resume_handle`

The current handle has just taken over from restart logic.
One brief beat of explicitness is still allowed.

This is the one state where v199 also permits the two small comfort cues:

- a short ambient reentry cue,
- and a clean one-shot naming of the current handle.

### `merge_into_ordinary_scene_handle`

The brief restart-marked beat has done its job.
The current handle should now be treated as the **ordinary scene handle**.

This is the main state that answers:

- *when does the restart handle stop being a restart handle?*

Answer:

- **here**.

### `fully_dissipated`

The restart-handle transition has already been merged once.
No special marking should remain.

### `fresh_scene_reset`

A real scene break wipes the whole thing.

## Deterministic progression

v199 intentionally keeps the progression very short:

1. **brief resume-handle beat**
2. **merge into ordinary scene handle**
3. **fully dissipated**

No mushy middle state is introduced.
No timer or fuzzy scoring is needed.

## Two tiny quality-of-life / ambience improvements

v199 adds two small table-facing improvements, but only inside the reentry beat where they are useful.

### 1. `allowOneAmbientReentryCue`

If the GM speaks during the brief reentry beat, it may use **one very short ambience or positioning cue**.

Examples of intent:

- where the scene still physically is,
- what is immediately felt or heard,
- or one tiny sensory reminder.

This is not a recap.
This is not a decorative paragraph.
It is only a light reentry touch.

### 2. `offerExplicitCurrentHandleCue`

If the current handle is clear, the GM may name it cleanly **once** so players know where play restarts.

This is a simple comfort improvement:

- less ambiguity,
- faster restart,
- lower risk of dead air after a pause.

## How the system decides

## 1. Reuse handoff and restart state first

v199 reads:

- `sessionPauseBookmarkHandoff`
- `sessionRestartContract`
- recent regie memory
- scene transition discipline

It does **not** recalculate restart logic from scratch.

## 2. Detect whether the handoff just happened

If the current handle has just taken over after bookmark absorption, v199 allows one brief explicit beat:

- `brief_resume_handle`

This is the only window where the comfort cues are allowed.

## 3. Merge the handle back into ordinary scene state

If the next beat confirms that the same handle is still live, v199 switches to:

- `merge_into_ordinary_scene_handle`

This is where the system stops treating the handle as a restart-specific object.

## 4. Dissipate completely

On the following beat, or if the special marking no longer has a clear live basis, v199 switches to:

- `fully_dissipated`

At that point, the current handle is simply part of ordinary scene flow again.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries fields such as:

- `sessionResumeHandleDecayState`
- `mergeResumeHandleIntoOrdinaryScene`
- `fullyDissipateResumeHandle`
- `allowOneAmbientReentryCue`
- `offerExplicitCurrentHandleCue`

This keeps the hidden regie explicit about whether the current handle is:

- still briefly restart-marked,
- already ordinary,
- or fully dissipated as a special contract.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects the same surface.

This allows cues such as:

- `name_the_resume_handle_briefly_then_return_to_ordinary_scene_flow`
- `let_the_resume_handle_become_the_ordinary_scene_handle`
- `allow_one_short_ambient_reentry_cue`
- `name_the_current_handle_cleanly_once_for_player_comfort`

and forbids such as:

- `keep_calling_the_current_handle_a_resume_handle`
- `turn_the_reentry_beat_into_a_long_recap_or_ambience_block`

## Design constraints respected by the pass

v199 intentionally does **not**:

- add a new macro phase,
- make ambience mandatory,
- create a player-comfort subsystem,
- or keep special restart labels alive once they have done their job.

It only lets the restart handle:

- appear briefly,
- merge quickly,
- disappear cleanly.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_session_restart_minimal_resume_and_light_recap_contract_guide.md`
- `docs/jdr_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure_guide.md`
- `docs/jdr_gm_session_pause_bookmark_validity_absorption_and_flattening_rule_guide.md`
- `docs/jdr_gm_session_pause_bookmark_handoff_current_handle_takeover_and_no_residue_rule_guide.md`

because v199 is not a standalone subsystem.
It is the **terminal cleanup of restart-specific handle marking**, plus two tiny table-friendly touches that stay inside that same narrow corridor.
