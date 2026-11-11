# JDR fresh wait-voice reentry after reset, first-hint restraint, and no-resumed-cadence discipline guide

## Goal

After v223, the shared wait texture already resets cleanly on a real scene break or continuity boundary.
The next subtle weakness was **how the next wait voice comes back**.

Without a small rule here, the next scene could sound like the old one simply resumed its cadence:

- same type of whisper too early,
- same hint owner coming back too fast,
- or a micro-nudge landing immediately after reset as if nothing had really dissolved.

This pass keeps the fix light.
It does not add a timing engine.
It only adds a bounded reentry rule.

## What changed

### 1. Fresh wait-voice reentry is now explicit

A new bounded truth layer, `waitVoiceReentryTruth`, distinguishes:

- `none`
- `fresh_wait_voice_ready`
- `first_hint_restrained`
- `resumed_cadence_blocked`

### 2. The first post-reset hint is restrained

Right after a reset, a non-ordinary hint owner such as:

- `micro_nudge`
- `continuity_watch`

is temporarily withheld.

The wait surface itself may still speak first, but the next scene does not immediately inherit the old whisper rhythm.

### 3. Repeated cadence is blocked briefly

If the new scene would quickly reuse the same hint owner that had just been cut by the reset, the shell demotes that hint back to the ordinary wait surface.

This keeps the new wait texture feeling fresh instead of mechanically resumed.

## What this pass does not do

It does **not**:

- add a broad timing controller,
- add per-scene tempo memory beyond a tiny local reset marker,
- change turn ownership logic,
- or force a micro-nudge to appear.

It only prevents a reset from sounding fake.
