# JDR — session pause-resume, mid-scene bookmark, and no-retro-closure guide

## Goal

v195 made hidden GM regie better at distinguishing:

- a stop decided by the fiction,
- and a stop decided by the table.

That pass made it possible to pause **honestly in the current state** instead of forcing a fake fiction-side resolution.

v196 adds the next missing distinction:

**when the table resumes after a pause in an open scene, the runtime should resume from one small mid-scene bookmark rather than replaying the interrupted exchange or retroactively pretending the scene had been cleanly closed.**

The practical goal is to answer questions such as:

- how do we resume from a table pause while the scene was still open?
- what exactly should be remembered from that pause point?
- how do we avoid replaying what the table already lived through?
- how do we avoid claiming a retroactive closure that never happened?
- how do we re-hand the floor quickly to the next playable decision?

## What the pass does not do

v196 does **not**:

- turn every table pause into a new recap subsystem,
- add a heavy save-state journal,
- replace the restart logic of v192,
- replace carryover logic of v193-v194,
- or change the fiction-side closure logic of v191.

It adds a **small mid-scene pause-resume layer**.

## Where v196 sits in the chain

The macro chain now reads:

**closure discipline → restart contract → carryover gate → carryover decay → stop authority → pause-resume bookmark**

That order matters.

The runtime should first know:

- whether the session stopped because of fiction or table constraints,
- whether a restart contract is already needed,
- whether an inter-session carryover anchor exists,
- and whether that carryover anchor already decayed into ordinary state.

Only then should it decide whether an open-scene table pause needs a **minimal mid-scene bookmark**.

## The new surface: `gmPrepRuntime.sessionPauseResumeBookmark`

This is the v196 core surface.

Current bounded states are:

- `none`
- `bookmark_saved`
- `resume_from_mid_scene_bookmark`
- `resume_with_one_line_bookmark`
- `fresh_scene_reset`

Current fields include:

- `sessionPauseResumeState`
- `sessionPauseResumeReason`
- `sessionPauseResumeDirective`
- `bookmarkKind`
- `bookmarkHandleHint`
- `bookmarkSource`
- `bookmarkSaveSlotName`
- `bookmarkSaved`
- `resumeFromMidSceneBookmark`
- `resumeWithOneLineBookmark`
- `bookmarkMustStayMinimal`
- `handBackToNextPlayableDecision`
- `pauseResumeSoftensFreshPressure`
- `doNotReplayPausedScene`
- `doNotClaimRetroactiveSceneClosure`
- `doNotTurnPauseIntoFakeSessionClose`

The important point is not the field count.
The important point is that the pause-resume contract stays:

- bounded,
- operational,
- and smaller than a recap subsystem.

## The state set

### `none`

There is no special mid-scene pause-resume handling to do.

### `bookmark_saved`

A table pause happened while the scene was still open.
The runtime should save **one minimal bookmark** without pretending the scene has closed.

### `resume_from_mid_scene_bookmark`

A previous open-scene pause left a usable bookmark.
The runtime should resume from that bookmark directly.

### `resume_with_one_line_bookmark`

The previous pause left an open scene but not a clean enough handle.
The runtime may still use **one bounded bookmark line** and then return to play.

### `fresh_scene_reset`

A real scene break makes the old mid-scene pause-resume contract obsolete.

## The design rule: one bookmark, not a replay

This is the main rule of v196.

The runtime should prefer:

- one bookmark,
- one handle,
- one stop-point reminder,
- then an immediate hand-back to play.

It should refuse:

- replaying the paused scene from the beginning,
- re-asking everything that was already played,
- and retroactively claiming that the scene was neatly closed.

## The bookmark itself

The bookmark stays deliberately small.

It may contain:

- one named handle,
- one tiny reminder of the local state,
- one save slot label,
- and one short resume reason.

It should not become:

- a full session recap,
- a fresh dramatic summary,
- or a second scene-opening speech.

## How the system decides

## 1. Reuse the table-stop truth first

v196 starts from v195.
It first checks whether the last stop was really a **table stop** in an open scene.

If not, there is no reason to create a mid-scene pause bookmark.

## 2. Reuse the existing restart and carryover layers

The pass then reuses:

- `sessionRestartContract`
- `sessionCarryoverGate`
- `sessionCarryoverDecay`

This prevents v196 from inventing a second macro restart system.

## 3. Decide whether a bookmark must be saved or resumed

If the table just stopped in an open scene:

- save one bookmark.

If the table is resuming from that pause:

- resume from the bookmark directly,
- or from one line if the previous handle stayed too implicit.

## 4. Keep the bookmark minimal

The bookmark must remain small enough that it:

- reorients play,
- but does not reopen a summary mode.

That is what fields such as:

- `bookmarkMustStayMinimal`
- `handBackToNextPlayableDecision`
- `doNotReplayPausedScene`
- `doNotClaimRetroactiveSceneClosure`

are for.

## 5. Slightly soften a fresh pressure spike when needed

If the session resumes from a mid-scene bookmark, the runtime may soften a too-fresh pressure spike.

This does **not** replace the pressure logic.
It only allows a small reanchor before pressure is restacked too abruptly.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries pause-resume fields such as:

- `sessionPauseResumeState`
- `sessionPauseResumeReason`
- `sessionPauseResumeDirective`
- `bookmarkKind`
- `bookmarkHandleHint`
- `bookmarkSaved`
- `resumeFromMidSceneBookmark`
- `resumeWithOneLineBookmark`
- `bookmarkMustStayMinimal`
- `handBackToNextPlayableDecision`
- `pauseResumeSoftensFreshPressure`
- `doNotReplayPausedScene`
- `doNotClaimRetroactiveSceneClosure`
- `doNotTurnPauseIntoFakeSessionClose`

Operationally this means:

- a paused open scene can resume from a saved signet,
- a vague pause can still get one bookmark line,
- a pressure restart can soften into a small reanchor first,
- and the runtime refuses to transform pause into fake closure.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects pause-resume constraints as well.

This allows the visible MJ contract to encode cues such as:

- save one minimal mid-scene bookmark without closing the scene,
- resume the open scene from the saved mid-scene bookmark,
- name one mid-scene bookmark then return immediately to play,
- keep the bookmark minimal,
- return quickly to the next playable decision,
- do not replay the paused scene from the beginning,
- do not retroactively close the open scene,
- do not pretend the table pause was a fictional scene end.

## Relation to previous macro layers

### v191 — closure

v191 decides whether there is a real closure at scene/session/adventure level.

v196 does not replace it.
It only handles the case where the scene stayed open and the table still paused.

### v192 — restart

v192 handles a minimal restart after a clean session stop point.

v196 handles a narrower case:

- the session paused **inside** an open scene,
- therefore the restart should resume from a bookmark rather than a stop-point recap.

### v193-v194 — carryover

Carryover remains about inter-session anchor discipline.

v196 is more local:

- it is about the paused **open scene** itself,
- not a diffuse continuity between sessions.

### v195 — stop authority

v195 decides whether the stop came from the fiction or from the table.

v196 only becomes active when that answer is:

- `table_stop`
- in an open scene.

## Why this pass matters

Without v196, the runtime has an awkward gap.
It may know that:

- the table paused honestly,
- the scene stayed open,
- and the state was saved,

but still restart in a clumsy way by:

- replaying what the table already knows,
- summarizing too much,
- or pretending the scene had already reached closure.

v196 fixes that with one small layer:

**save one bookmark, resume from one bookmark, then hand the scene back quickly.**

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_session_closure_ending_criteria_and_aftermath_handoff_contract_guide.md`
- `docs/jdr_gm_session_restart_minimal_resume_and_light_recap_contract_guide.md`
- `docs/jdr_gm_session_carryover_gate_explicit_anchor_selection_and_no_middle_state_rule_guide.md`
- `docs/jdr_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge_guide.md`
- `docs/jdr_gm_session_stop_authority_table_pause_and_in_state_save_guide.md`

because v196 is a **small correction layer** inside the already-existing macro session chain, not a replacement for it.
