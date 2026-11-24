# JDR runtime guide — NPC dramatic promotion, embodied investigation beats, and group pressure

This pass adds a bounded **v163 NPC layer** on top of the earlier runtime schemas and incarnated beats.

The goal is threefold:

- let **table attention** promote an NPC dramatically,
- let **investigation** pass through a person rather than a detached clue packet,
- and let **groups / swarms / survivor clusters** become readable pressure units without requiring a heavy tactical simulator.

## 1. Dramatic promotion from the table

Promotion is no longer only a passive side effect of repeated presence.
It can now be pushed by the way the table uses an NPC.

The runtime tracks a compact `relationMemory.actorFocusCounts` map and records:

- dominant actor id,
- dominant actor name,
- dominant actor count.

This allows promotion reasons such as:

- `player_attachment`
- `investigation_dependency`
- `combat_escalation`
- `survival_dependency`

Design rule:
**promotion follows repeated table investment, not pre-authored prestige alone.**

## 2. Embodied investigation beats

Some NPCs should not merely hold information.
They should **carry the inquiry**.

The runtime now supports:

- `npcFrame.investigationProfile`
- `state.lastNpcInvestigationFrame`
- `history.source = npc_investigation_beat`
- `tableExposition.npcInvestigationText`

An investigation profile stores compact fields such as:

- `clueVector`
- `disclosureMode`
- `revealCost`
- `falseLeadRisk`
- `gmUse`

This means the MJ can read quickly:

- what kind of clue lives here,
- how this NPC reveals it,
- and what price or distortion comes with that reveal.

## 3. Group / swarm pressure

Mass combat, survival, and siege-like scenes often need NPC pressure that is more than one person but less than a full tactical subsystem.

The runtime now supports:

- `npcFrame.groupProfile`
- `state.lastNpcGroupFrame`
- `history.source = npc_group_frame`
- `tableExposition.npcGroupText`

A group profile stores compact fields such as:

- `formation`
- `countEstimate`
- `sizeBand`
- `cohesion`
- `pressureMode`
- `primaryUse`

Examples:

- a gate squad holding a line,
- a survivor cluster moving as panic pressure,
- a crowd becoming obstruction,
- a scavenger cell turning scarcity into survival leverage.

Design rule:
**run the group first as one readable dramatic pressure source, then split into individuals only when the scene truly needs it.**

## 4. GM regie impact

GM regie now projects, per NPC:

- `dominantAudience`
- `investigationSummary`
- `groupSummary`
- `promotionSummary`
- `lastInvestigationText`
- `lastGroupText`

At the top level it also exposes:

- `lastNpcInvestigationFrame`
- `lastNpcGroupFrame`
- `rulesNpcInvestigationCue`
- `rulesNpcGroupCue`

This keeps the MJ-facing surface aligned with the new NPC layer instead of burying it in raw state.

## 5. Table impact

`tableExposition` now carries additional bounded surfaces:

- `npcInvestigationText`
- `npcInvestigationCarrierName`
- `npcInvestigationClueVector`
- `npcGroupText`
- `npcGroupCarrierName`
- `npcGroupSizeBand`

The table can now feel that:

- a person is carrying the clue,
- and a group is carrying the pressure.

## 6. Small rules pass for every family

This pass also increments MJ-facing rules guidance.

The cue-card layer now includes:

- `when = npc_investigation`
- `when = npc_group_pressure`

Examples:

- **d20**: NPC clues should open access or position, and groups should pressure space and focus.
- **d100**: clues should shift certainty and risk, and groups should raise noise, danger, and escape cost.
- **d10 pool**: revelations should leave stain or debt, and packs should separate, corner, or exhaust before merely dealing harm.
- **d6 / 2d6**: keep both clue and group pressure immediate, legible, and consequence-driven.

## 7. Campaign foundry seed enrichment

Scenario-time templates may now seed:

- `investigationSeed`
- `groupProfileSeed`

This improves campaign-foundry usefulness without forcing a heavy pre-authored NPC database.

## 8. What this pass still does not claim

This is still **not**:

- a full tactical mass-combat engine,
- a full detective-state machine,
- or a total social simulation.

It is a bounded runtime seam so NPCs can become dramatically heavier when the table makes them heavier.

## v164 continuation

The v163 layer now extends naturally into:
- front / faction pressure carried by NPCs,
- relation propagation between lightly linked NPCs,
- multi-witness inquiry scenes where several NPCs can jointly carry the investigation.

