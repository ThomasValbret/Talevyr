# Inter-Scene World Persistence Guide

## Purpose

Graphwrite-RPG scenes are temporary frames inside a persistent campaign world. Leaving a scene must not erase:

- player-caused damage, access or relationships;
- persistent objects and optional threads;
- NPC whereabouts and agendas;
- front activity;
- elapsed campaign time;
- canonical location state.

v296 provides a bounded continuity runtime that coordinates existing canonical, world-memory, scene-affordance, NPC and scenario-front mechanisms.

## Core distinction

```text
Scene state
→ temporary focus, turn loop, active pressure and local affordances

World continuity
→ elapsed time, places, NPC positions, fronts, persistent elements and influences

Canonical truth
→ events/facts/consequences that are actually true
```

The continuity runtime is an operational projection. It is not allowed to override canonical facts.

## Scene-transition lifecycle

```text
1. archive active scene
2. classify local details by persistence
3. advance campaign clock
4. activate/expire due influences
5. advance bounded fronts
6. allow bounded NPC off-screen actions
7. construct destination scene
8. determine NPC presence
9. rebuild location from canonical state
10. restore surviving affordances/threads
11. reset turn and clarification loop
12. append public transition and canonical events
```

## Campaign clock

The clock stores elapsed minutes from campaign start and derives:

```text
dayIndex
hour
minute
timeOfDay
```

It is advanced by authoritative scene transitions, not by wall-clock delay. The GM may provide exact elapsed minutes. If omitted, a conservative transition duration is inferred.

## Element persistence

| State/source | Default behavior |
|---|---|
| Player consequence | persistent |
| World/prepared-scene element | persistent |
| Promoted optional thread | persistent |
| Engaged/deepened/repeatedly noticed detail | lingering, expires after 4320 min |
| Ambient texture | transient, expires after 720 min |

Expiry removes automatic scene re-projection. It does not delete canonical events or facts.

## Location persistence

A location retains baseline and change references separately. On return:

```text
baseline
+ canonical location_state
+ persistent world influences
+ surviving scene elements
+ NPC presence
→ reconstructed scene context
```

A scene transition never defaults an existing place back to `stable` or `accessible=true` when those values are already canonical.

Common condition identifiers receive player-facing labels rather than technical serialization.

## NPC continuity

NPC continuity stores:

```text
actorId / actorName
currentLocationId / currentLocationName
presence
agenda
lastSeenAtMinute
nextActionAtMinute
offscreenActionCount
```

Off-screen action uses existing `npcFrame.initiativeHooks` and is cadence-bound. An explicit GM transition may move selected NPCs. Canonical `npc_status` facts record their resulting location and presence.

Only present NPCs are exposed to player views. Absent NPC agendas and actions remain backstage.

## Front continuity

Prepared scenario fronts are imported into the continuity runtime. Each has:

```text
frontId
name
drive
progress
cadenceMinutes
nextAdvanceAtMinute
status
```

A transition can advance any one front at most twice. The full front state remains hidden; the GM can reveal observable consequences when appropriate.

## Influences

World-memory changes become influences containing:

```text
kind
summary
cause/source
origin/target location
due time
visibility
persistence
expiry (optional)
```

This is the seam through which player actions can affect a later scene. An influence is not necessarily public; hidden influence becomes public only through perceptible fiction or a shared canonical consequence.

## API

### Authoritative transition

```http
POST /api/play/sessions/{session_id}/scene/transition
```

Headers:

```text
X-Table-Capability
X-Command-Id
X-Expected-Revision
```

Example body:

```json
{
  "location": "Archives du Pont",
  "objective": "Retrouver le registre déplacé.",
  "danger": "La garde ferme le quartier.",
  "reason": "retour le lendemain matin",
  "elapsedMinutes": 900,
  "travelMode": "auto",
  "npcMoves": [
    {
      "actorId": "npc_clerk",
      "location": "Archives du Pont",
      "reason": "reprend son poste"
    }
  ]
}
```

### Safe projection

```http
GET /api/play/sessions/{session_id}/world-continuity
```

This endpoint returns only clock, current scene/location, public surviving elements, shared influences, present NPCs and the public transition text.

## GM regie

The `/play` regie panel **Monde, temps et changement de scène** exposes a first bounded transition control. It deliberately does not expose the full hidden runtime as editable JSON.

The GM can set destination, elapsed minutes, objective, danger and reason. The request uses the same authoritative command boundary as other mutations.

## GM prompt doctrine

After the first scene boundary, the live GM prompt receives a compact continuity frame. It is instructed to:

- preserve time and prior player-caused change;
- keep absent NPCs absent unless they move or arrive;
- use hidden front/NPC motion only as backstage causality;
- reveal hidden developments only through observable signs;
- let decay, absence and transformed locations affect narration;
- avoid treating the continuity frame as a script.

Before the first boundary, the frame is omitted to avoid duplicating opening-scene context.

## Player/table display

The table shows:

- localized campaign day/time;
- current scene sequence;
- present NPCs;
- persistent elements;
- a collapsible last inter-scene transition.

A transcript row with source `inter_scene_transition_frame` is labelled **Passage du temps et du monde**.

## QA commands

Run all three multi-scene cases:

```bash
bash qa/run_v296_inter_scene_campaign.sh
```

Run one case:

```bash
GRAPHWRITE_ROOT=. python qa/jdr_inter_scene_persistence_playtest.py \
  --case investigation_horror \
  --output /tmp/v296-investigation.json
```

Analyze artifacts:

```bash
python qa/jdr_inter_scene_persistence_analyzer.py \
  --input qa/artifacts/v296/investigation_horror.json \
  --input qa/artifacts/v296/fantasy_adventure.json \
  --input qa/artifacts/v296/cyberpunk.json
```

Render transcripts:

```bash
python qa/render_v296_inter_scene_transcripts.py
```

## Proof boundary

The shipped corridors prove persistence, transition, clock, front/NPC background activity, return reconstruction, redaction and zero additional provider calls.

They do not prove that a real model will narrate off-screen causality well, that every genre should share identical cadences, or that human players will prefer these exact time scales. Those require provider-specific and human playtests.
