# JDR opening scene narration guide

## Purpose

The table should not open on a flat technical hook.
It should open on a **GM-framed scene** that immediately gives players:

- a place,
- a pressure,
- sensory detail,
- and something worth reacting to.

This layer keeps the first visible line of the session closer to a paper-table cold open than to a system notice.

## What changed

### 1. Opening scene frame

The runtime now builds an `openingSceneFrame` from:

- the prepared scenario entry frame,
- the current scene location,
- the active beat,
- the active front,
- and the visible hook.

It is intentionally bounded. It does **not** attempt to simulate the whole future scene.
It only ensures that the table starts with a strong dramatic frame.

### 2. GM voice instead of system stub

When the session starts in live play, the initial history line is now emitted as:

- `type = gm`
- `speaker = MJ`
- `source = opening_scene_frame`

instead of a bare `Table` system line.

### 3. Staged handoff support

If the session is prepared in `/play` and only later moved to `/table`, the same opening frame is emitted when the lobby advances to `in_play`.

That keeps the separation clean:

- `/play` remains preparation,
- `/table` begins with the actual narrated opening.

## Design rule

The opening must:

- plant décor,
- name visible pressure,
- feel actionable,
- and avoid filler or ironic throwaway lines.

The point is not to prove what happened.
The point is to place the players inside a scene that already matters.

## Prompt implication

The prompt dossier now carries an explicit opening-scene directive so AI-facing narration layers are reminded to:

- use concrete sensory detail,
- present immediate pressure,
- and avoid generic “something is wrong” filler.

## What this does not do

This layer does **not** replace the GM with a script.
It only makes sure the first narrated moment is worthy of being a beginning.
