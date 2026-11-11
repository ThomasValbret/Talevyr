# JDR — Scene transition and rhythm exposition guide

## Goal

This layer does not pre-write the GM's scene text.
It turns meaningful changes in scene pressure, momentum, or closure into **visible table narration**.

The point is to keep scene transitions readable at the table:
- when momentum shifts,
- when pressure takes over,
- when a scene closes,
- when the rhythm tightens or opens up again.

## What is generated

The runtime can now build a `lastSceneTransitionFrame` after a meaningful scene shift.

It stores:
- a beat seed family (`transition`, `escalation`, or `exit`),
- the selected seed id,
- a rhythm-shift label,
- a GM-facing narrative text,
- the before/after scene profile.

This frame is emitted to history as:
- `source = scene_transition_frame`

and is also exposed to `/table` via:
- `tableExposition.transitionText`
- `tableExposition.transitionKind`
- `tableExposition.transitionRhythm`

## When it triggers

The layer stays intentionally bounded.
It does **not** speak after every action.

It currently reacts to meaningful shifts such as:
- scene status changing to `crisis` or `resolved`,
- pressure taking the lead,
- player momentum taking the lead,
- a visible scene-flow change,
- a strong jump in progress or threat.

## Relation to beat seeds

This layer uses the previously prepared beat seed kit.
It does not expose beat seed jargon to players.

Instead:
- the beat seed remains internal guidance,
- the table gets a readable GM line about how the scene is changing.

## Design rule

This is not a proof log.
It is not meant to say “state changed from X to Y” in sterile language.

It should instead help the MJ expose:
- what just changed,
- what now matters,
- what kind of response the scene invites next.

## Why it matters

A tabletop RPG feels flatter when scene changes remain implicit in clocks and hidden state.

This layer makes the table feel more alive by exposing:
- transitions,
- pressure rebounds,
- closures,
- rhythm changes,

without turning the session into a technical dashboard.
