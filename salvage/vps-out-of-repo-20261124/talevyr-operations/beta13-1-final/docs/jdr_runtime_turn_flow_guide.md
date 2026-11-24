# JDR runtime turn flow guide

This guide explains the live turn-flow layer added on top of the runtime rules kernel.

## Why this layer exists

The project now distinguishes between:

- **rich sheets**: biographies, rules columns, powers, perks, equipment, world-specific detail;
- **canonical runtime projection**: budgets, tracks, statuses, actions, modifiers;
- **live turn state**: whose turn it is, what budgets remain **right now**, whether a reaction window is open, and how the round advances.

This separation matters because the runtime should not break each time a new power, resource, or rules-module is introduced.

## Core runtime objects

### `runtimeRulesKernel`
Static description of the canonical runtime shape:

- initiative formula
- default budgets
- optional rules modules
- effect schema

### `actorRuntimeState`
Compiled canonical actor projection:

- initiative
- budgets
- tracks
- statuses
- modifiers
- available actions
- declared effects

This projection is compiled from the richer actor sheet and resources.

### `runtimeTurnState`
The **live** state of initiative and action economy:

- current phase
- active actor
- current round
- turn cursor
- current budgets by actor
- reaction window
- short event log

This is the bounded state that moves during play.

## Phase model

The runtime currently uses two main live phases:

- `awaiting_action`
- `awaiting_reaction`

A normal cycle is:

1. active actor acts
2. runtime spends canonical budgets
3. runtime applies canonical effects
4. if needed, a reaction window opens
5. otherwise the turn advances immediately
6. if a reaction resolves or is skipped, the turn advances

## What the runtime knows

The turn-flow layer only reasons in stable terms:

- active actor
- actions remaining
- reactions remaining
- movement remaining
- tracks
- statuses
- reaction eligibility
- event log

It does **not** need to know the full vertical detail of every rules family.

## Reaction windows

A reaction window is a bounded pause between one actor’s action and the turn advance.

It stores:

- whether it is open
- which actor triggered it
- why it opened
- which actors may react
- whether it was consumed or skipped

This keeps reactions explicit instead of silently folding them into the next turn.

## Why this is compatible with multiple rules families

A new rules family may add:

- a power that grants speed
- a perk that grants an extra reaction
- a hunger or sanity effect
- a survival or wound module

Those additions should not require the runtime to learn a brand new turn engine.

Instead, the richer rules layer compiles into:

- canonical budgets
- canonical tracks
- canonical statuses
- canonical action tags
- canonical runtime effects

The turn-flow layer then consumes only those compiled values.

## Frontend truth

The play frontend and GM regie now receive the turn-flow truth explicitly:

- current phase
- active actor
- reaction window state
- current budgets

Private views can also expose the live actor turn-state alongside the compiled actor runtime projection.

## Scope of this pass

This pass does **not** pretend to implement a full tactical engine.

It establishes a stable live-turn layer so later work can extend:

- initiative nuance
- interrupts
- richer reaction policies
- action legality
- position and movement cost
- tighter AI turn choice

without coupling the runtime directly to every ruleset detail.


## Action legality, costs, and targeting

The turn-flow layer is now complemented by a legality layer.

Before a submitted action resolves, the runtime can now validate:

- whether the actor may act right now
- whether the action tag is currently available
- whether the actor can still pay the canonical cost
- whether a target is required
- whether the proposed target is legal
- whether a current status blocks that action

This keeps the turn flow stable even as richer rules profiles add new powers, perks, or optional modules.


## v191 addendum — distinct closure scales in runtime flow

The runtime flow now distinguishes more explicitly between:

- end of scene,
- stop of session,
- and end of adventure.

This matters because the runtime should not confuse:

- a locally resolved exchange,
- a practical stopping point for the current sitting,
- and a true campaign/adventure-level ending.

The visible MJ layer therefore receives a bounded closure contract rather than improvising that distinction ad hoc.


## v193 addendum — between-session carryover stays outside ordinary turn churn

A session carryover anchor is not an extra turn-phase.
It is a boundary contract used only when reopening after a soft session stop.

So the runtime should not treat carryover like another per-turn planner state.
It is either absent, or it contributes one explicit anchor to the next restart frame.

## v214 addendum — turn continuity now survives ordinary covered LLM failures

The turn-flow layer now treats table-facing GM text as a validated product, not as raw provider truth.

So when a covered generated role fails in an ordinary way:

- timeout,
- unreachable endpoint,
- malformed JSON/text,
- hidden-prep leakage,
- wrong-role shape,
- unusable noisy output,

that failure is now contained before the table-facing output is appended.

The runtime can now keep a small continuity anchor for the current turn and, if needed, emit a minimum continuity output instead of hard-stopping the playable flow.

