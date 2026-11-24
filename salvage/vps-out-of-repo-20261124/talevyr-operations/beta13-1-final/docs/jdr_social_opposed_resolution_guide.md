# JDR runtime guide — social opposed resolution

This pass deepens social arbitration so a line like:

- “I interrogate the prisoner to get the secret code.”
- “I try to convince the guard to open the gate.”
- “I threaten the broker until he names the buyer.”

is not treated as a generic persuasion shortcut.

Instead, the runtime now builds a **socialResolutionFrame** driven by the active ruleset family.

## Principle

The table flow remains:

`player expression -> arbitration -> public player roll -> ruleset-shaped opposition -> outcome -> MJ/world answer`

The target does **not** answer first.

## What is now structured

When a social or information-seeking attempt is gated, the arbitration decision can now expose:

- `socialResolutionFrame.kind = social_opposed_resolution`
- `resolutionKind = opposed_check`
- `rulesetId`
- `rulesetFamily`
- `attemptKind`
- `attemptSubtype`
- `offenseProfile`
- `defenseProfile`
- `targetSocialPosture`
- `postureAdjustment`
- `referencePolicy = public_offense_secret_defense`

## Public / secret contract

For a public player-facing social test:

- the **player roll** is still the visible tray result and remains the public reference;
- the **defender side** may be resolved as a GM-side secret roll;
- the world answers only after this opposition is resolved.

This matches the tabletop target better than letting the NPC answer immediately.

## Why this is still runtime-stable

The runtime is **not** hardcoded to one universal social formula.

It stays generic by storing a poor canonical frame:

- who presses,
- who resists,
- what kind of attempt it is,
- which ruleset family is active,
- which offense / defense profiles are being opposed.

Specific trait naming can vary later per rules family without rewriting the whole runtime loop.

The target side may now also include a **lightweight social posture** so resistance can depend on attitude, pressure, leverage, and stakes without turning every NPC into a heavyweight simulation agent.

## Current limits

This pass does **not** claim to finish:

- full stance / morale / loyalty modeling,
- exhaustive trait mapping for every rules family,
- rich NPC answer synthesis from every opposed margin,
- or a complete social-combat subsystem.

It does make one thing real:

**social attempts now resolve as opposition-shaped procedures before the target answers.**
