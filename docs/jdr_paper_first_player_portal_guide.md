# Paper-first player portal guide

This guide describes the `/table` player portal after the paper-first declutter pass.

## Goal

The player portal is a **secondary surface**.
It should help players:

- join a session,
- read the current lobby phase,
- vote only when voting is actually relevant,
- edit biography and ready state only during the correct phases,
- avoid looking like a control cockpit.

It is **not** the main play shell.
It should not expose every possible control at all times.

## Default rendering rules

The portal now follows a narrow rule set:

- connection details are folded once the player has joined,
- votes are only shown during `world_vote` or `rules_vote`,
- biography and ready controls are only shown during `character_build` or `ready_check`,
- table details stay hidden unless explicitly reopened,
- the useful phase summary remains visible at all times.

## Why this matters

A paper-first JDR product should not overload players with setup, voting, biography, readiness, and roster diagnostics simultaneously.

The portal should answer only a few questions:

- am I connected?
- what phase is the table in?
- what is the next useful thing to do?
- do I need to vote, write bio, or mark ready now?

## Surface policy

### Always visible

- phase callout,
- live useful state,
- join summary once connected,
- join form when not yet connected.

### Conditionally visible

- vote controls,
- biography editing,
- ready controls,
- roster/vote/raw details.

### Hidden by default

- optional join preferences,
- raw table details,
- controls irrelevant to the current lobby phase.

## Design rule

Only what really works, and what is useful **now**, should appear.
The portal should feel like a bounded player surface, not a laboratory dashboard.
