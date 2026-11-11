# JDR expression routing guide

## Goal

This pass stabilizes a weak boundary from the previous iteration:

- a player can **address** a line to a character,
- the whole **table still hears it by default**,
- and that line does **not** become a mechanical action just because a fictional addressee exists.

The routing layer therefore separates:

1. **who the line is addressed to in the fiction**;
2. **who hears it at the table**;
3. **whether the runtime must arbitrate it mechanically**.

## Core rule

Default tabletop rule:

- `audienceScope = table`
- `privacyMode = public`

So a line like:

> "Captain, open the gate."

can be:

- addressed to the captain,
- heard by the whole table,
- and still remain only spoken roleplay unless the runtime later promotes it into a persuasion, command, intimidation, or similar attempt.

## Stored fields

`playerIntent` and visible-expression surfaces now carry:

- `addressedToActorId`
- `addressedToActorName`
- `audienceScope`
- `privacyMode`

For the current tabletop-first shell, the normal case is:

- `audienceScope: table`
- `privacyMode: public`

## Backward compatibility

Older clients could send a roleplay line with only `targetActorId`.

This pass preserves them by coercing that target into `addressedToActorId` when all of the following are true:

- no structured action was selected,
- no explicit roll was attached,
- and the text reads like speech rather than like a true mechanical attempt.

That keeps older payloads usable during migration instead of silently reclassifying them as hard actions.

## What this routing layer does not claim

This pass does **not** claim to solve:

- private whispers as a default channel,
- authenticated hidden sub-channels,
- perfect discourse understanding,
- or full social-action modeling.

It only restores the normal paper-table rule:

- speech is public by default,
- addressee is fictional,
- mechanics only engage when an actual attempt needs arbitration.
