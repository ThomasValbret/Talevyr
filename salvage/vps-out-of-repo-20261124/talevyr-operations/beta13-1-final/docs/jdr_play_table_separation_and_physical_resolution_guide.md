# JDR play/table separation and physical resolution clarity guide

## Goal

This pass hardens two gameplay seams that were still muddy:

- `/play` remains the preparation and launch surface;
- `/table` becomes the live player surface once the session is actually in play.

At the same time, physical action resolution gains an explicit outcome layer so the table does not have to guess what a success, mixed success, failure, or mishap actually changed.

## 1. Prep vs table

/play remains the preparation and launch surface.

### `/play`

`/play` is for:

- preparation,
- selection,
- staging,
- lobby management,
- launch.

It is not the normal live table surface once the lobby phase reaches `in_play`.

### `/table`

`/table` is for:

- joining seats,
- reading the live transcript,
- seeing public dice,
- resolving pending public rolls,
- sending bounded player declarations.

### Handoff contract

When a session reaches `in_play`:

- `/play?session=...` redirects to `/table?session=...`;
- the client stores the current table session id locally for the player portal;
- the live session is treated as handed off to the player table.

This keeps preparation and live play from collapsing into one overloaded surface.

## 2. Physical resolution clarity

Physical and concrete freeform actions now emit an explicit resolution summary instead of relying only on mood-heavy narration.

The runtime stores a `physicalResolution` / `physicalNarrative` block with:

- attempted action,
- outcome clause,
- pressure clause,
- cost clause,
- scene clause,
- summary text,
- explicit certainty.

This is intentionally lightweight and bounded. It does not simulate every object in the scene; it simply makes the consequence of the resolved action clearer.

## 3. Table transcript effect

The table transcript can now show a dedicated `Outcome` line for physical resolutions. The goal is to reduce ambiguity after an action, especially outside pure combat.

Examples:

- the search secures a clue, but creates exposure;
- the movement reaches position, but with strain or delay;
- the attack fails to secure the intended advantage;
- the interaction produces the intended concrete change.

## 4. Scope limits

This pass does **not** make `/table` a full admin or regie panel.

It also does **not** attempt to infer a perfect simulation of all physical consequences. The contract is narrower:

- keep the live table surface separate from preparation;
- make the resolved change explicit enough that the players do not have to guess what just happened.
