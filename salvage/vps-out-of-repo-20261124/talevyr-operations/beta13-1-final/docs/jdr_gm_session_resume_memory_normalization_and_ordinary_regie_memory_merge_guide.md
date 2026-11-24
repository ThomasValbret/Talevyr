# JDR — GM session resume-memory normalization and ordinary regie memory merge guide

## Goal

v201 made restart-specific **backstage guards** disappear once they no longer did real work.

The next remaining weakness was slightly deeper:

- restart-specific memory rows could still survive in `gmRegieMemory`
- even when the scene had already become ordinary again backstage.

v203 adds the missing cleanup:

**once restart-only memory rows no longer guide play, they should stop occupying a special register and merge back into ordinary regie memory.**

## What v203 does not do

v203 does **not**:

- reopen session restart logic,
- recreate bookmark handling,
- rebuild restart-context output,
- invent a long-lived memory tracker,
- or erase ordinary scene history.

It only normalizes the **restart-specific memory register**.

## Where v203 sits in the chain

The recent restart cleanup corridor now reads:

- session restart contract
- session pause bookmark / validity / handoff
- resume-handle decay
- resume-context fade
- resume-guard normalization
- **resume-memory normalization**

This order matters.

v203 only runs after the output and backstage contract have already become ordinary enough.

## New surface: `gmPrepRuntime.sessionResumeMemoryNormalization`

Current fields include:

- `sessionResumeMemoryNormalizationState`
- `sessionResumeMemoryNormalizationReason`
- `sessionResumeMemoryNormalizationDirective`
- `keepRestartMemoryRegister`
- `mergeRestartMemoryIntoOrdinaryRegieMemory`
- `clearRestartMemoryRegister`
- `ordinaryRegieMemoryAgain`
- `removeRestartOnlyMemorySummaryRows`
- `doNotKeepRestartMemoryRegisterByInertia`

The point is simple:

- either restart-only memory rows still guide play,
- or they merge back into ordinary regie memory,
- or they already count as ordinary.

## Bounded states

Current bounded states are:

- `none`
- `keep_restart_memory_register`
- `merge_restart_memory_into_ordinary_regie_memory`
- `fully_ordinary_regie_memory`
- `fresh_scene_reset`

### `none`

No restart-memory cleanup is needed yet, or there is no active restart-memory register to normalize.

### `keep_restart_memory_register`

Restart-only memory rows still guide the current exit from restart logic.
They remain for one more beat.

### `merge_restart_memory_into_ordinary_regie_memory`

Restart-only memory rows no longer deserve a special register.
They should now be folded back into ordinary regie memory and their dedicated summary rows cleared.

### `fully_ordinary_regie_memory`

That merge already happened.
The system should stop treating restart-memory cleanup as an active question.

### `fresh_scene_reset`

A true scene break clears the question more cleanly than gradual normalization.

## What gets normalized

v203 only targets **restart-specific memory structures**, such as remembered rows for:

- `sessionRestartContract`
- `sessionPauseResumeBookmark`
- `sessionPauseBookmarkValidity`
- `sessionPauseBookmarkHandoff`
- `sessionResumeHandleDecay`
- `sessionResumeContextFade`
- `sessionResumeGuardNormalization`

and their associated summary rows.

v203 does **not** remove:

- ordinary scene memory,
- remembered costs,
- ordinary regie memory details,
- line/lifecycle memory,
- or closure/carryover logic that still matters outside restart.

## Main design rule

The main design rule of v203 is:

**do not keep a restart-specific memory register alive once it survives only by inertia.**

That means:

- do not keep a dedicated restart memory strip once the hidden contract is already ordinary again,
- do not keep bookmark/handoff memory rows special once they no longer guide reopening,
- and do not replace the cleared register with a disguised equivalent.

## How the system decides

## 1. Reuse the already-normalized restart corridor

v203 reads:

- `sessionResumeGuardNormalization`
- `sessionResumeContextFade`
- and medium-term regie memory summaries of the recent restart corridor.

## 2. Keep restart memory only while it still guides play

If restart-specific output/context/guards are still genuinely exiting, the memory register remains briefly active.

## 3. Merge only once ordinary-ness is stable enough

v203 does not normalize on the first superficially ordinary beat.
It reuses recent regie memory so that cleanup happens only when the ordinary scene state is stable enough.

## 4. Clear restart-only summary rows

Once normalization is legitimate, restart-specific memory rows and their summaries are cleared as special entries.
The scene history remains carried by ordinary regie memory instead.

## Why v203 is not a duplicate of v201

v201 answered:

- when should restart-only **backstage guards** disappear?

v203 answers:

- when should restart-only **memory rows** stop occupying a special register?

So the relation is:

- v201 = ordinary backstage contract again
- v203 = ordinary regie memory again

## Why this pass matters

Without v203, the system can already look ordinary on the surface and in the contract, yet still carry a stale restart-memory register in medium-term memory.

That would leave a quieter but real structural residue:

- restart no longer guides play,
- but restart still occupies privileged memory space.

v203 removes that residue with a bounded memory cleanup layer.
