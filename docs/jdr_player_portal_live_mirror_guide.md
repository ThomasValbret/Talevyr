# JDR player portal live mirror guide

## Goal

Turn `/table` from a bounded join/lobby page into a **minimal player mirror** once the session reaches `in_play`.

The portal must not become a second GM console.
It should only surface the player-facing essentials:

- useful transcript,
- pending public roll requests,
- free declaration,
- light current-scene summary.

## Principles

1. The portal remains a **secondary surface**.
2. The portal should show the live mirror only during `in_play`.
3. The portal should not expose regie/debug/runtime internals by default.
4. A player without a bound actor can still read the table, but cannot send a mechanical declaration yet.
5. Public pending rolls should be actionable directly from the portal.

## Live mirror contract

When the table is in play and the seat is joined, `/table` now surfaces:

- a compact live summary,
- the last visible public roll,
- the last visible transcript lines,
- pending public roll requests for the seat/actor,
- a single free declaration textarea.

This keeps the portal aligned with the tabletop-first loop:

`listen/read -> declare -> wait for arbitration -> roll if asked -> continue`

## What stays hidden

The portal does **not** become the place for:

- GM regie,
- world/campaign editing,
- provider controls,
- cast dumps,
- full runtime debugging.

Those remain elsewhere.

## Why this matters

The player portal should feel like a light extension of the paper table, not a second cockpit.
The player needs to see what is happening, notice when a roll is requested, and write what their character says or attempts.

## Waiting truth on the player portal

The player portal may now show a small waiting banner while the world is answering or while the live mirror is refreshing.

This banner stays fiction-compatible and generic.
It must not expose:

- provider names,
- model names,
- or hidden LLM presence.

So the portal can reflect delay honestly while still feeling like a table surface rather than a runtime dashboard.


## Waiting truth on the player side

The player/table mirror now follows the same bounded waiting discipline as `/play`:

- short delays remain invisible,
- perceptible waits may show a light table-facing banner,
- and longer delays may escalate only to a **soft stall watch**.

The portal still avoids turning the player side into an AI/runtime console.
