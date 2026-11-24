# JDR — competing embodied fronts, asymmetric NPC propagation, and graded witness contradictions

## Goal

Push the NPC runtime one step further without abandoning the paper-first, bounded-simulation philosophy.

This pass adds three runtime layers:
- **competing embodied fronts**,
- **asymmetric propagation depending on status / secrecy / publicity**,
- **graded contradictions between investigation carriers**.

It also adds one small extra MJ-facing rule aid not tied only to the NPC theme:
- a **scene-exit micro-cue** per rules family.

## 1. Competing embodied fronts

The branch already allowed one NPC to embody a front.
This pass allows the runtime to detect when **two different NPCs carry incompatible fronts in the same playable space**.

The emitted frame is:
- `lastNpcFrontConflictFrame`

The history event uses:
- `source = npc_front_conflict`

The design intent is simple:
- faction pressure should not remain abstract,
- but it should also not collapse into only one face when the scene actually contains rival pressures.

The GM can now receive a compact reminder that:
- this scene is no longer “one front pressing the table”,
- it is **two embodied fronts contesting the same dramatic space**.

## 2. Asymmetric propagation

Earlier relation propagation already allowed a light spread between linked NPCs.
This pass makes it more discriminating.

Propagation now depends on:
- whether the exchange was effectively **public**, **private**, or **unclear**,
- the target NPC’s relation-web visibility,
- the linked NPC’s runtime status,
- whether the linked NPC shares faction, front, or place.

The point is not to simulate society in depth.
The point is to avoid a flat behavior where every linked NPC hears everything equally.

### Public scenes
A public accusation or interrogation may spread widely.

### Private scenes
A low-voice exchange may leak only through a narrow relay.

### Result
The emitted propagation frame can now expose:
- affected NPCs,
- suppressed NPCs,
- publicity mode,
- and the propagation mode actually used.

## 3. Graded witness contradictions

Investigation scenes no longer stop at “several clue carriers exist”.
The runtime can now also estimate whether those carriers are:
- convergent,
- partially divergent,
- or sharply contradictory.

The emitted frame is:
- `lastNpcWitnessContradictionFrame`

The history event uses:
- `source = npc_witness_contradiction`

The current grading stays intentionally light.
It looks at:
- clue-vector diversity,
- disclosure-mode diversity,
- false-lead pressure.

This is not a forensic truth engine.
It is a **scene-usable contradiction meter** for the MJ.

## 4. Table and regie projection

The table exposition can now surface:
- `npcFrontConflictText`
- `npcWitnessContradictionText`
- `npcWitnessContradictionLevel`

The GM regie now receives:
- `rulesNpcFrontConflictCue`
- `rulesNpcContradictionCue`
- `rulesSceneExitCue`
- `lastNpcFrontConflictFrame`
- `lastNpcWitnessContradictionFrame`

## 5. Small rules-side increment

As requested, the pass also adds a small MJ-oriented rule increment outside the strict NPC theme.

The new cue is:
- `scene_exit`

Its purpose is to remind the MJ, per rules family, **when a scene has changed enough to be cut cleanly**.
This keeps pacing sharper and prevents over-staying on scenes whose changed situation is already readable.

## 6. What this is not

This pass is still not:
- a full faction simulator,
- a complete secrecy engine,
- a courtroom-grade contradiction model.

It is a bounded runtime layer so the table can feel:
- that factions may clash through people,
- that private and public acts do not spread identically,
- and that investigation voices can diverge by degree instead of only agreeing or lying.
