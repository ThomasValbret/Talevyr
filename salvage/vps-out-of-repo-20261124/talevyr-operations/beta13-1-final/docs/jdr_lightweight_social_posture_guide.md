# JDR runtime guide — lightweight social posture

This pass adds a **lightweight social posture** layer to the social opposed resolution loop.

The purpose is not to turn every NPC into a deep simulation agent.
The purpose is to give the runtime a small, usable resistance model that remains fast enough for real table play.

## Principle

Social arbitration now keeps two ideas separate:

- the **ruleset-shaped opposition frame**;
- the **target posture** that slightly bends resistance inside that frame.

The posture stays intentionally poor.
It is there to support the game loop, not to replace the MJ with a heavyweight character simulator.

## Core posture fields

`targetSocialPosture` now stays small by default:

- `attitude`
- `pressureState`
- `dominantLever`
- `commitmentStrength`
- `stakesLevel`
- `detailLevel`
- `source`

## Granularity by NPC importance

The runtime does not assume that every NPC deserves the same precision.

### Figure NPC

Default use for guards, passers-by, witnesses, minor couriers.

The runtime usually derives a compact posture automatically.

### Secondary NPC

A recurring witness, broker, guide, jailer, or local contact.

The same posture shape is used, but the derived values can reasonably carry more pressure or commitment.

### Major NPC

Important antagonists, allies, or pressure carriers.

The posture can still stay on the same schema, but an actor-level override may be supplied for stronger control.

## Runtime contract

When a social attempt is gated and converted into opposition, the frame may now include:

- `socialResolutionFrame.targetSocialPosture`
- `socialResolutionFrame.postureAdjustment`
- `defenseProfile.baseModifier`
- `defenseProfile.postureModifier`
- `defenseProfile.modifier`

This means the target still resists through the active ruleset, but the runtime can lightly bend the defense side according to fiction-level pressure.

## Why this stays manageable

The runtime does **not** try to track:

- a complete personality engine,
- full belief simulation,
- complex memory-led social planning,
- or a deep emotional state machine for every NPC.

Instead, it keeps a tiny posture card and only uses it to modulate opposed social checks.

## Override path

If an important NPC needs explicit handling, the actor can expose a compact override:

- `socialPosture.attitude`
- `socialPosture.pressureState`
- `socialPosture.dominantLever`
- `socialPosture.commitmentStrength`
- `socialPosture.stakesLevel`
- optional `socialPosture.note`

That override is still small enough to remain playable.

## Current limit

This pass does not claim to model full social simulation.
It only makes one thing real:

**social resistance can now depend on a lightweight target posture without breaking the pace of a paper-style RPG table.**
