# JDR — GM session resume-context fade, ordinary-scene output, and light reentry regie quality guide

## Goal

v199 made the **resume handle** itself decay cleanly:

- brief explicit handle,
- merge into the ordinary scene handle,
- then full dissipation.

The remaining weakness was one level higher:

**even after the handle itself becomes ordinary, the visible MJ contract may still carry a faint “restart context” priority.**

v200 fixes that.

The goal is not to build another restart subsystem.
The goal is to answer one practical question:

- **when should the MJ stop talking as if the table were still “resuming”, and simply play the scene as an ordinary live scene again?**

At the same time, this pass adds two tiny regie-quality cues that stay in the same corridor:

- one short ambience/continuity touch,
- one concrete immediate-consequence cue,

without turning restart into recap drift.

## What the pass does not do

v200 does **not**:

- reopen session closure,
- reopen restart logic,
- create a new recap layer,
- create a second carryover contract,
- or add a soft “middle state” of eternal restart.

It only adds a **small fade layer** on top of v199.

## New surface: `gmPrepRuntime.sessionResumeContextFade`

This is the v200 core surface.
It reads the **visible restart-context priority** that may still remain after the handle itself is already normalizing.

Current bounded states are:

- `none`
- `keep_context_minimal`
- `suppress_resume_context`
- `fully_ordinary_scene`
- `fresh_scene_reset`

### `keep_context_minimal`

A very brief restart-context beat is still acceptable.
This is the last small breath where the system may still acknowledge that the table is just resuming.

### `suppress_resume_context`

The current handle is already the real scene handle.
The MJ should stop naming the restart as such and let the scene run as an ordinary scene.

### `fully_ordinary_scene`

The fade is complete.
The scene should now be treated exactly like an ordinary live scene, with no visible restart priority left.

### `fresh_scene_reset`

A real scene break clears the question entirely.
There is no reason to keep any restart-context output contract.

## Main fields

The surface currently carries compact cues such as:

- `sessionResumeContextFadeState`
- `sessionResumeContextFadeReason`
- `sessionResumeContextFadeDirective`
- `suppressResumeContextInMjOutput`
- `sceneOrdinaryAgain`
- `clearResumeContextContract`
- `fullyClearResumeContext`
- `doNotNameRestartAgain`
- `doNotGiveRestartContextPriority`
- `allowOneAmbientContinuityCue`
- `preferOneConcreteConsequenceCue`

## The two small quality improvements

These are intentionally tiny.
They do **not** create a new subsystem.
They are only meant to improve table feel once restart wording is disappearing.

### 1. `allowOneAmbientContinuityCue`

A very short continuity/ambience touch is allowed once restart context is fading.
Its purpose is not to say “you are resuming”.
Its purpose is to make the scene feel already alive again.

Examples of shape:

- one short positional cue,
- one sensory reminder,
- one tiny pressure texture.

Never:

- a recap block,
- a decorative paragraph,
- or a replay of the stop/restart situation.

### 2. `preferOneConcreteConsequenceCue`

When restart context is fading, the regie should prefer:

- one concrete immediate consequence,
- one active pressure cue,
- or one next useful cost/risk,

instead of explaining the restart again.

This is a scenario-quality improvement, not a new scenario engine.

## How the system decides

## 1. Reuse existing restart/pause outputs first

v200 does not infer restart from scratch.
It reuses:

- `sessionPauseBookmarkHandoff`
- `sessionResumeHandleDecay`
- `sessionRestartContract`
- `sceneTransitionDiscipline`

## 2. Distinguish handle normalization from output-context normalization

This is the main design rule of v200.

v199 already answers:

- is the handle still briefly marked,
- has it merged into the ordinary scene handle,
- has that handle fully dissipated as a special marker?

v200 answers a different question:

- **should the MJ output still sound like restart output, or already like ordinary scene output?**

## 3. Keep at most one brief restart-context beat

If the resume handle is still in `brief_resume_handle`, v200 may keep:

- one very brief restart-context breath,
- plus one tiny atmosphere/consequence cue.

## 4. Suppress restart context once the handle is already ordinary

If the current handle has already become ordinary scene state, v200 now prefers:

- ordinary scene pressure,
- ordinary scene consequence,
- ordinary scene wording.

This is where:

- `suppressResumeContextInMjOutput`
- `doNotNameRestartAgain`
- `doNotGiveRestartContextPriority`

become operational.

## 5. Fully clear the special contract

After that suppression step, the next beat can move to:

- `fully_ordinary_scene`

where the restart context is no longer a visible contract at all.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects resume-context fading through cues such as:

- `sessionResumeContextFadeState`
- `suppressResumeContextInMjOutput`
- `sceneOrdinaryAgain`
- `clearResumeContextContract`
- `fullyClearResumeContext`
- `doNotNameRestartAgain`
- `doNotGiveRestartContextPriority`
- `allowOneAmbientContinuityCue`
- `preferOneConcreteConsequenceCue`

This makes the contract able to say things like:

- play the scene as ordinary now,
- stop naming the restart,
- do not prioritize restart explanation over live scene pressure,
- allow one tiny continuity cue,
- prefer one concrete consequence over more restart talk.

## Relation to v196–v199

- v196: pause bookmark creation and minimal resume
- v197: bookmark validity / absorption / flattening
- v198: bookmark handoff to the current handle
- v199: current handle decay and ordinary-scene merge
- v200: **output-context fade once that current handle is already ordinary**

So v200 is not a duplicate of v199.
It consumes v199.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_session_restart_minimal_resume_and_light_recap_contract_guide.md`
- `docs/jdr_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure_guide.md`
- `docs/jdr_gm_session_pause_bookmark_validity_absorption_and_flattening_rule_guide.md`
- `docs/jdr_gm_session_pause_bookmark_handoff_current_handle_takeover_and_no_residue_rule_guide.md`
- `docs/jdr_gm_session_resume_handle_decay_and_table_reentry_qol_guide.md`

because v200 is the final cleanup layer of that restart corridor:

**not the restart itself, but the disappearance of restart priority once the scene is already alive again.**
