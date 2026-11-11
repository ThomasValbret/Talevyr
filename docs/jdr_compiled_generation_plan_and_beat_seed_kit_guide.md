# JDR compiled generation plan and beat seed kit guide

## Goal

This pass does **not** pre-write final scene openers, transitions, or consequences.
It prepares the **conditions for strong narration** before play by compiling four frames:

- **A** — world frame
- **L** — intrigue frame
- **M** — narration frame
- **T** — team frame

The runtime then derives a typed **beat seed kit** from that compiled plan.

## Core rule

The system should not hand the GM a bag of canned scene text.
It should hand the GM a **structured kit** describing how to generate:

- openings
- transitions
- escalations
- consequences
- exits

for the selected world, intrigue, narration, and table context.

## Stored structures

The prepared scenario now carries:

- `preparedScenario.teamFrame`
- `preparedScenario.scenarioGenerationPlan`
- `preparedScenario.beatSeedKit`

## What each frame means

### World frame

Locks what the world must respect:

- premise
- pillars
- invariants
- scenario affinities
- coherence tests

### Intrigue frame

Describes what the scenario must supply:

- skeleton type
- fronts
- beats
- routes
- entry kinds
- lead functions

### Narration frame

Shapes how the GM should expose play:

- profile id/title
- style tags
- narrator directive
- output contract
- table style statement

### Team frame

Calibrates how the material must stay playable for this table:

- human / AI seat counts
- support mode
- guidance intensity
- interaction mode
- pressure tolerance
- authorship / provision defaults

## Beat seed kit

The beat seed kit stores typed seeds rather than final prose.
Each seed says:

- what dramatic function it serves
- what elements are required
- what elements are suggested
- how to rebound if the players stall
- what vectors the scene can naturally move toward next

## Runtime use

This pass wires the compiled plan and beat seeds into:

- the prompt dossier
- the opening scene frame
- world exposition after physical resolution
- world exposition after social resolution
- the player-facing table exposition cue

## Important limitation

This pass improves **preparation grammar**, not literary genius.
The GM still has to narrate.
The runtime now helps the GM narrate from structured material instead of improvising every transition from nothing.
