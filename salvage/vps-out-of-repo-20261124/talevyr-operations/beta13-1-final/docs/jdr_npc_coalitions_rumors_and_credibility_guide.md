# JDR — NPC temporary coalitions, rumor channels, and credibility arbitration guide

## Goal

Add three bounded runtime seams that help the MJ run denser social pressure without giving the LLM an uncompressed web of NPC state:

- temporary coalitions between NPC faces or fronts,
- rumor spread that distinguishes institutional circulation from local talk,
- inquiry arbitration through a compact witness credibility hierarchy.

The point is not deeper simulation for its own sake.
The point is to make the regie receive **compressed, scene-usable frames**.

## New runtime blocks

`npcFrame` now also carries:

- `coalitionProfile`
- `rumorProfile`
- `credibilityProfile`

These stay lightweight and template-seeded.

## New state frames

The runtime may now emit:

- `state.lastNpcCoalitionFrame`
- `state.lastNpcRumorFrame`
- `state.lastNpcCredibilityFrame`

These are scene-facing bounded summaries, not exhaustive social graphs.

## Coalition frame

A coalition frame exists to tell the MJ that two fronts or faces are **temporarily aligning**.

Typical payload elements:

- carrier NPC
- partner NPC
- coalition mode
- coalition basis
- duration hint
- publicity

This lets the MJ play “they close ranks for now” without inventing the whole social logic in the moment.

## Rumor frame

A rumor frame answers a simple but important question:

**does this spread through the street, or through the institution?**

Typical payload elements:

- rumor scope: `local` or `institutional`
- primary channel
- affected names
- publicity
- institution/locality anchor

This helps the MJ decide who reacts first and what kind of pressure follows.

## Credibility frame

A credibility frame does not erase contradiction.
It compresses contradiction into a usable arbitration layer.

Typical payload elements:

- top witness
- top witness credibility band
- ranked witnesses
- arbitration mode
- current contradiction level

This gives the MJ a compact answer to:

- who currently sounds most actionable,
- why,
- and whether the inquiry is in a clear-priority or split-credit state.

## Regie impact

The GM regie now receives:

- `rulesNpcCoalitionCue`
- `rulesNpcRumorCue`
- `rulesNpcCredibilityCue`
- `lastNpcCoalitionFrame`
- `lastNpcRumorFrame`
- `lastNpcCredibilityFrame`
- `npcRegieDigest`

`npcRegieDigest` is intentionally short.
It exists to reduce prompt load by turning the current social state into three compact lines:

- coalition
- rumor
- credibility

## Table exposition impact

`tableExposition` now also has room for:

- `npcCoalitionText`
- `npcRumorText`
- `npcRumorScope`
- `npcCredibilityText`
- `npcCredibilityTopWitnessName`
- `npcCredibilityTopWitnessBand`

This keeps the surfaces available without forcing a large new frontend widget.

## Additional MJ-side increment

This pass also adds a small transversal cue:

- `scene_entry`

It is not NPC-specific.
It simply helps the MJ open scenes with immediate pressure and one playable action lane.

## Design boundary

This pass still does **not** attempt to provide:

- full rumor simulation,
- global faction sociology,
- or probabilistic truth modeling for every testimony.

It only adds the bounded runtime seams necessary to make dense NPC scenes easier to run.
