# JDR — Proactive world beats and invitations to action guide

## Goal

This layer lets the MJ move the fiction proactively through the world itself:

- ambushes,
- invitations,
- offers,
- summons,
- sudden pressure,
- shifts of focus.

The point is **not** to replace player agency.
The point is to keep the world alive enough that players always have something meaningful to answer.

## What is prepared

The compiled `A / L / M / T` plan now derives a bounded set of `worldInitiativeSeeds` inside the beat kit.

These seeds are not final scene texts.
They are typed seeds describing how the MJ can proactively move the scene through:

- `pressure`
- `offer`
- `shift`
- `invitation`

## When it can trigger

The runtime may now emit a `proactive_world_beat`:

- at live opening,
- at staged handoff into `in_play`,
- at sparse live turning points during play.

This is intentionally **not** every turn.
The goal is a living world, not an MJ monologue.

## Runtime truth

When a proactive beat is emitted, the runtime stores:

- `lastWorldBeatFrame`
- history row with `source=proactive_world_beat`
- `tableExposition.worldInitiativeText`
- `tableExposition.worldInitiativeKind`

## Table-facing rule

Players still speak and act at least as much.
The MJ can proactively move the world,
but that proactivity must mainly provide:

- pressure,
- opportunity,
- a new handle,
- or a change of focus,

so the table has something to answer.

## Design guardrail

This layer should create:

- a living world,
- invitations to action,
- and external pressure,

without turning the session into a one-sided narration stream.


## Distinction added in the next pass: world beats vs NPC-incarnated beats

A later runtime layer now distinguishes between:

- **proactive world beats**: pressure or invitation emerging at the world layer,
- **NPC-incarnated beats**: pressure or invitation carried by a specific live NPC.

The world can still move first.
But when useful, the branch can now let a witness, broker, ally, or guard carry that movement through a playable face.

## v164 note

Some world beats can now be re-materialized as NPC-carried front beats instead of staying as abstract world initiative. This keeps world pressure more embodied at the table.


## v165 note

Proactive and embodied beats can now escalate further into:
- competing front faces,
- witness-contradiction moments,
- and asymmetrically spreading social fallout.

This lets world pressure stay incarnated even when the dramatic structure becomes more contested or ambiguous.

