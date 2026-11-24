# JDR speech / intent boundary guide

## Goal

This pass makes the tabletop shell more faithful to paper play by separating three things that should not collapse into one menu-driven action loop:

1. **table talk**
2. **spoken roleplay / utterances**
3. **declared mechanical intent**

The objective is not to eliminate structure. The objective is to avoid treating every line of player text as if it were already a rules-facing action.

## Why this matters

At a real table, players constantly:

- coordinate out of character,
- speak in character,
- ask questions,
- threaten, negotiate, joke, whisper, or stall,
- and only sometimes commit to an action that the rules must actually resolve.

If the runtime treats all of that as the same thing, the product drifts toward a CRPG command surface.

## Current expression classes

### `table_talk`

Used for clearly out-of-character coordination.
Typical examples:

- `/ooc wait, let me finish the map first`
- `/table we should split up`
- `((I think the guard is baiting us))`

These lines are shared immediately and do not spend turn budgets by themselves.

### `roleplay_utterance`

Used for visible in-character speech that is not yet a mechanical action by itself.
Typical examples:

- `"Open the gate and nobody gets hurt."`
- `I whisper, "Stay behind me."`
- `Captain: We are late already.`

These lines are also shared immediately, stay heard by the whole table by default, and remain outside mechanical resolution unless the player turns them into a real attempt with consequences the runtime must arbitrate.

### `declared_intent`

Used for actual action declarations that may need runtime legality checks and possibly a roll.
Typical examples:

- `I climb the wet stones before the guard sees me.`
- `I try to persuade the captain to release the prisoner.`
- `I attack the cultist with the spear.`

These declarations remain the main bridge into runtime arbitration.

## Runtime consequences

### For non-mechanical speech

The backend now:

- captures the submission,
- classifies it,
- shares it immediately in history,
- updates table sync with a visible expression summary,
- and does **not** spend action budgets or advance the turn just because somebody spoke.

### For declared intent

The backend still:

- builds `playerIntent`,
- builds `arbitrationDecision`,
- may broadcast a public “X attempts …” line,
- may request a roll,
- and resolves the action through the runtime when appropriate.

## Frontend behavior

The play shell now gives lightweight feedback in the declaration box and a separate addressed-to selector:

- detected as table talk,
- detected as spoken roleplay,
- or detected as declaration;
- addressed-to remains fictional by default and does not make the line private.

This does **not** replace backend authority. It is only a user-facing hint so the text/vocal flow feels more natural.

## What this pass does not claim

This pass does **not** claim to solve:

- perfect NLP understanding of player speech,
- deep discourse analysis,
- fully authenticated multiplayer speech routing,
- or all edge cases of social actions that may drift from pure speech into mechanics.

The goal is narrower: keep free speech open, keep mechanical arbitration available, and stop the runtime from forcing both into the same bucket.
