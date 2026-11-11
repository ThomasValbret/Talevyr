# JDR — GM session resume-guard normalization and ordinary-backstage contract guide

## Goal

v200 made the **visible MJ output** stop sounding like a restart once the scene was already alive again.

v201 adds the next missing cleanup:

**when the resumed scene is not only visibly ordinary but also stably ordinary, the restart-specific guardrails themselves should stop occupying backstage contract space.**

The practical question is no longer:

- should the MJ still *sound* like a restart?

v200 already answered that.

The new question is:

- should restart-only prohibitions and preserves still exist in the hidden contract once they no longer do any real work?

v201 answers: **no**.

But it answers this in a bounded way.

## What v201 does not do

v201 does **not**:

- reopen session restart logic,
- replay session closure logic,
- rebuild the pause bookmark corridor,
- reintroduce a hidden restart state,
- or replace old restart guards with a counterposed equivalent.

It only adds a **small normalization layer**.

## Where v201 sits in the chain

The recent restart corridor now reads:

- session closure discipline
- session stop authority
- session restart contract
- session carryover gate / decay
- session pause bookmark / validity / handoff
- resume-handle decay
- resume-context fade
- **resume-guard normalization**

This order matters.

v201 consumes the outputs of the previous layers.
It does not redefine them.

## New surface: `gmPrepRuntime.sessionResumeGuardNormalization`

This is the v201 core surface.

Current fields include:

- `sessionResumeGuardNormalizationState`
- `sessionResumeGuardNormalizationReason`
- `sessionResumeGuardNormalizationDirective`
- `clearRestartSpecificGuards`
- `clearPauseSpecificGuards`
- `clearResumeHandleSpecificGuards`
- `ordinaryBackstageAgain`
- `removeRestartOnlyMustPreserve`
- `removeRestartOnlyForbid`
- `doNotKeepRestartGuardsByInertia`

The important point is not the field count.
The important point is that v201 does **not** invent a new soft middle state.

It only asks whether restart-specific guardrails should:

- still remain briefly,
- be normalized away now,
- or already count as fully normalized.

## Bounded states

Current bounded states are:

- `none`
- `keep_restart_guards`
- `normalize_restart_guards`
- `fully_normalized`
- `fresh_scene_reset`

### `none`

No restart-specific cleanup is needed.
Either there was no restart corridor to clean, or it is too early to do so.

### `keep_restart_guards`

The scene is still exiting restart logic.
Some restart-specific safeguards still do real work for one more beat.

### `normalize_restart_guards`

The scene is stably ordinary enough that restart-only guardrails should now be removed from the hidden contract.

### `fully_normalized`

The cleanup already happened.
The backstage contract should now stay ordinary without re-opening the question.

### `fresh_scene_reset`

A real scene break clears the question more cleanly than restart normalization.

## What gets normalized

v201 only targets **restart-only** guards.

Typical examples:

- replay / recap prohibitions that were useful only during restart,
- bookmark-specific restart constraints,
- special handle-marking guards,
- explicit restart-priority output guards.

v201 does **not** remove:

- ordinary scene pressure discipline,
- line arbitration,
- successor handling,
- scene closure logic,
- or ordinary anti-confusion guards that still matter outside restart.

## Main design rule

The main design rule of v201 is simple:

**do not keep a restart guardrail alive once it survives only by inertia.**

That means:

- do not keep `resume_from_the_last_clear_stop_point` in the contract when play is already fully ordinary,
- do not keep bookmark replay prohibitions when there is no longer any active bookmark restart logic,
- do not keep “do not name restart again” once the restart is no longer a live contract object,
- and do not replace these with a disguised equivalent.

## How the system decides

## 1. Reuse recent restart surfaces first

v201 reads only the existing restart corridor:

- `sessionRestartContract`
- `sessionPauseResumeBookmark`
- `sessionPauseBookmarkValidity`
- `sessionPauseBookmarkHandoff`
- `sessionResumeHandleDecay`
- `sessionResumeContextFade`

and their recent memory summaries.

## 2. Check whether the scene is still in restart exit

If the restart corridor is still visibly exiting:

- brief resume handle,
- minimal context still fading,
- bookmark handoff still active,

then v201 keeps restart guards.

## 3. Check whether ordinary scene state has already stabilized

If the scene is already ordinary **and this ordinariness is not just a first flicker**, v201 can normalize.

This is why the layer reuses recent memory.
It avoids cleaning too early.

## 4. Remove only restart-only guards

When normalization is legitimate, v201 removes only the guards that no longer do real work:

- restart preserve cues,
- restart replay forbids,
- bookmark restart forbids,
- resume-handle overmarking forbids,
- restart-priority output guards.

It does **not** flatten the whole contract.

## Why v201 is not a duplicate of v200

v200 answered:

- when should the **output** stop sounding like restart?

v201 answers:

- when should the **hidden contract itself** stop carrying restart-only safeguards?

So the relation is:

- v200 = visible restart-context fade,
- v201 = backstage guard normalization after that fade is stable.

## Graceful degradation

Under weaker budget, v201 stays honest:

- either restart guards still do a little work,
- or they are removed,
- or a real scene break resets the issue.

No pseudo-duration.
No mushy middle state.
No hidden equivalent of the removed noise.

## Why this pass matters

Without v201, the system can look clean on the surface while still carrying stale restart-only guardrails backstage.

That creates a quieter but still real failure mode:

- the scene is ordinary,
- the output is ordinary,
- but the contract still behaves as if restart were a live special case.

v201 fixes that with a small bounded layer.

The result is not a smarter-looking restart system.
It is a **cleaner return to ordinary scene logic**.
