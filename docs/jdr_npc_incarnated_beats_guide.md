# JDR runtime guide — NPC incarnated beats, richer initiative hooks, and explicit projection

This pass adds a bounded **NPC-incarnated beat** layer on top of the earlier lightweight NPC runtime.

The goal is not to make every PNJ autonomously proactive at all times.
The goal is to let some NPCs carry scene pressure or opportunity **in person**:

- a witness cracks,
- a guard hardens the barrier,
- an ally opens a costly route,
- a broker turns logistics into leverage,
- a believer carries the world’s pressure through a face,
- a fixer removes the easy trail before the table arrives.

## 1. Design rule

World initiative and NPC initiative are now distinct but compatible layers.

- **world initiative** = the world moves first at a macro level,
- **NPC incarnated beat** = a concrete NPC carries that pressure or opening through a playable face.

This keeps the branch closer to tabletop practice:
players often experience pressure through a person, not through abstract narration alone.

## 2. Enriched initiative hooks

`campaignFoundry.npcTemplates` can now carry richer `initiativeHooks`.

A hook is not a full scene.
It is a bounded dramatic handle with:

- `kind`
- `label`
- `trigger`
- `gmUse`
- `urgency`
- `preferredBeatProfile`
- `costHint`
- `sceneUse`

Typical hook kinds include:

- `warning`
- `summons`
- `offer`
- `request_help`
- `betrayal`
- `disappearance`
- `threat`
- `revelation`
- `trade`

## 3. Template enrichment

Scenario-time NPC templates now seed more than a name/role/need/fear quartet.
They can now also seed:

- playable voice posture,
- social posture,
- world / intrigue anchors,
- initiative hooks.

This makes scenario generation more useful to the runtime without forcing campaign foundry to pre-write whole scenes.

## 4. Runtime beat surface

The runtime now stores:

- `state.lastNpcBeatFrame`

A beat frame captures:

- carrier actor id / name,
- hook kind / label,
- urgency,
- beat profile,
- source actor,
- compact table-facing text,
- GM-facing usage hint.

## 5. Emission policy

The branch keeps this layer bounded.
It does **not** fire endlessly.

The runtime aims for:

- at most one embodied NPC beat per NPC per scene by default,
- unless a hostile escalation changes the kind materially.

This avoids turning every dialogue line into a new subsystem event.

## 6. GM regie projection

GM regie now exposes more explicit NPC playability:

- `voiceSummary`
- `postureSummary`
- `initiativeHooks`
- `lastBeatKind`
- `lastBeatText`
- `rulesCue`

This makes it easier for the MJ to see:

- what kind of beat this NPC can carry,
- how they sound,
- what pressure they currently embody,
- and how the current rules family should shape adjudication.

## 7. Table projection

`tableExposition` now carries:

- `npcBeatText`
- `npcBeatKind`
- `npcBeatCarrierName`
- `npcBeatProfile`

This lets the table feel that a concrete NPC is now carrying the next move, pressure, or offer.

## 8. Rules-family micro-guidance

This pass also adds a small but explicit improvement for rules use by the MJ.

`promptDossier.rulesCueCards` now includes a **rules-family cue** so the GM-facing layer remembers a family-specific discipline:

- **d20**: seize position quickly; failures should still move the scene through cost.
- **d100**: do not hide the whole clue behind one roll; vary quality, certainty, sanity, or safety instead.
- **d10 pool**: let victories carry stain; hunger, willpower, or debt should remain audible.
- **d6**: resolve fast and show the price plainly.
- **2d6**: mixed outcomes are the engine; answer with complication, not blank negation.

## 9. What this layer still does not claim

This is still **not**:

- a full autonomous NPC scheduler,
- a campaign-spanning social simulation,
- or a replacement for MJ judgement.

It is a bounded dramatic layer so NPCs can carry beats, not just receive them.


## 10. V163 extension — clue-bearing and group-bearing NPCs

The incarnated-beat layer now branches cleanly into two bounded companion surfaces:

- `npc_investigation_beat` for embodied inquiry,
- `npc_group_frame` for squads, crowds, survivor clusters, or swarms.

This keeps NPC initiative useful in three regimes that matter a lot to the branch:

- inquiry,
- mass pressure,
- survival.
