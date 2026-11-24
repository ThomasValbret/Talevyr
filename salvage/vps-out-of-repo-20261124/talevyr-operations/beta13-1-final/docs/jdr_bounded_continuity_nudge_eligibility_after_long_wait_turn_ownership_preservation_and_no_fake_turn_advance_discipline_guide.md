# JDR bounded continuity nudge eligibility after long wait, turn-ownership preservation, and no-fake-turn-advance discipline guide

## Goal

This pass adds a **small truth layer** for a specific situation:

- the table has already waited long enough for the delay to become real,
- the turn still belongs to someone,
- and the branch needs to know whether a tiny continuity nudge is even thinkable.

The purpose is not to automate scene advancement.
The purpose is to avoid two opposite failures:

- total silence after a long wait,
- or fake progress that pretends the turn has advanced when it has not.

## What changed

### 1. New bounded continuity nudge truth manifest

The branch now exposes a compact manifest with:

- states,
- one bounded long-wait threshold,
- and explicit truth rules.

The important commitments are:

- `preserveTurnOwnership = true`
- `noFakeTurnAdvance = true`
- `maxOneLightNudge = true`
- `nudgeIsHintOnly = true`

### 2. Truth states stay small

The states are deliberately limited to:

- `none`
- `hold_turn_owner`
- `bounded_nudge_eligible`
- `blocked_reaction_window`
- `blocked_missing_turn_owner`

This keeps the pass inspectable and avoids inventing a mini scheduler for pacing.

### 3. Reaction windows block continuity nudges

If a reaction window is open, the runtime now says so explicitly.
That means the branch may still show that the table is waiting, but it refuses to imply that a continuity nudge can replace that reaction ownership.

### 4. Play and table surfaces stay light

The normal `/play` and `/table` waiting banners now add one extra bounded truth:

- the current turn is still the same turn,
- and later, a very light continuity nudge may become eligible.

But they still refuse:

- model names,
- provider names,
- fake load telemetry,
- progress bars,
- ETAs,
- or any text implying that the turn already advanced.

### 5. Regie and GM assist can inspect the doctrine directly

The regie bundle and the GM assist bundle now surface the continuity nudge manifest directly.
This makes the doctrine inspectable by a human operator without forcing the ordinary play surface to look technical.

## Design rule

The branch can acknowledge that a wait has become long enough to deserve a tiny continuity nudge.
It still must not:

- resolve the turn early,
- steal ownership from the active actor,
- bypass an open reaction window,
- or claim hidden progress it cannot prove.

## What this pass does not do

This pass does **not**:

- create automatic turn advancement,
- create a queue of nudges,
- create a timing scheduler,
- create backend proof that generation is finished,
- or force the MJ/runtime to “play administrative UI” at the table.
