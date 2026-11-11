# JDR — NPC fronts, light relation propagation, and multi-witness inquiry guide

## Goal

Keep the NPC layer useful in scenes where the world pressure is social, factional, or investigative, without converting every NPC into a heavy simulation agent.

This pass adds three bounded upgrades:
- **front / faction beats carried by NPCs**,
- **light propagation between linked NPCs**,
- **multi-witness / multi-false-lead inquiry scenes**.

## Design rule

NPCs remain table-first tools.
They can now carry more of the world pressure, but the runtime still stores only compact playable state.

## 1. NPC front / faction beats

A live NPC can now embody a front or faction through `npcFrame.frontProfile`.

The profile stores only a few fields:
- whether the front layer is active,
- the faction name,
- the front name,
- the pressure vector,
- a short GM use note.

When a relevant interaction happens, the runtime may emit `lastNpcFactionBeatFrame` and append a history event with `source = npc_front_pressure`.

This makes it possible for the GM to say:
- not just that *the faction moves*,
- but that *this specific guard, fixer, broker, or witness is the local face of that move*.

## 2. Light relation propagation between NPCs

The runtime now gives each NPC a lightweight `relationWeb`.

This is **not** a deep social simulation.
It is a compact connectivity layer that says:
- which other NPCs are lightly linked,
- on what basis,
- and how news or pressure tends to travel.

The main bases currently used are:
- shared place,
- shared faction,
- shared front.

When a salient interaction happens, the runtime may emit `lastNpcRelationPropagationFrame` and append `source = npc_relation_propagation`.

The propagation is intentionally cheap:
- linked NPCs do not receive full transcript memory,
- they only gain **indirect awareness** and a compact summary.

## 3. Multi-witness / multi-false-lead inquiry scenes

A scene-level investigation frame can now emerge when several investigation-capable NPCs are active in the same scene.

The runtime builds `lastNpcInvestigationSceneFrame` when:
- at least two investigation-active NPCs have been brought into the inquiry in the current scene,
- and their clues or risks can now be treated together.

This lets the GM frame investigation as:
- several partial carriers,
- convergent clues,
- divergent motives,
- false-lead pressure,
- and prioritization choices.

The history event uses `source = npc_investigation_scene`.

## 4. Table and GM projection

The table exposition now has additional optional hints:
- `npcFrontText`
- `npcPropagationText`
- `npcInvestigationSceneText`

The GM regie now receives:
- `rulesNpcFrontCue`
- `rulesNpcPropagationCue`
- `rulesNpcInvestigationSceneCue`

So the MJ post can react to these new layers with family-specific rule guidance.

## 5. What this layer is not

It is not:
- a full faction simulator,
- a social graph engine with exhaustive state transitions,
- a detective database storing every statement ever made.

It is a bounded scene aid so the table can feel:
- that factions have faces,
- that social consequences spread,
- and that investigations can live through several people at once.
