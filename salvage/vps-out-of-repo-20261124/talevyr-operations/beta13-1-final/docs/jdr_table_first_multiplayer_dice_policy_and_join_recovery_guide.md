# JDR table-first multiplayer dice policy and player join recovery guide

## Goal

This pass recenters the branch on the real product surface:

> a paper-first multiplayer JDR where the MJ, PNJ, and optionally some PJ can be IA.

The AI cockpit is secondary. It may remain useful as an operator extension, but it is not the core product path.

## Rule: one multiplayer product

There are not several versions of the game.

The table is multiplayer by default. The current branch may still be local/dev-first, but the design target is one shared table experience.

## Dice rule

Players may roll dice freely.

Free dice are decorative and have no mechanical consequence by themselves.

A die becomes consequence-bearing only when it is tied to a MJ/IA public roll request.

## Pending MJ/IA roll behavior

When a public MJ/IA roll request is pending for a player or for the table:

- decorative free dice are paused on `/table`,
- the requested roll card becomes the active path,
- dice rendered for that path use the consequence visual class,
- and the UI explains that the free dice resume after the requested response/roll is handled.

If a public request has no specific actor, it is table-open:

- several players may see it,
- the first one to answer/roll resolves it,
- then the request disappears for the table.

## Player join recovery

The player portal no longer trusts a stale local-storage seat id.

A player is considered joined only when the current lobby actually contains the seat claim.

If the stored seat id is stale, the client clears it and shows the join form again.

The table URL may now prefill the join code with:

- `?joinCode=...`
- or `?code=...`

## What this pass does not do

This pass does not:

- add a new cockpit panel,
- add a new cockpit guidance layer,
- prove hosted multiplayer security,
- prove browser runtime manually,
- or change free dice into automatic resolution dice.

## Next validation target

The next useful pass is a real table path smoke:

1. host creates a session,
2. player opens `/table?session=...&joinCode=...`,
3. player joins successfully,
4. host/IA asks for a roll,
5. free dice lock visually,
6. requested dice resolve,
7. table transcript and `lastResolution` stay coherent.
