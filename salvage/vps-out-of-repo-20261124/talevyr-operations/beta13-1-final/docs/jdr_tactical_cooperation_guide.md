# Graphwrite-RPG v289 — Tactical Cooperation Guide

## Purpose

v289 gives **Graphwrite Adventure** a small tactical cooperation layer without turning Graphwrite-RPG into a heavy wargame and without changing **Graphwrite Freeform** into an action-menu game.

The layer is subordinate to the v286 narrative-first GM ruling boundary. It structures situational support; it never replaces GM judgment.

## Core rule

A resolved cooperative or positional action may create a short-lived **tactical edge**:

- `Assist`: target gets **+2** on its next relevant check.
- `Protect`: target gets **+2** on its next `defend`/`resist` check on a clean result, **+1** on a mixed result.
- `Maneuver`: a good result gives the acting character **+2/+1** to the next relevant check; failure/mishap can leave **-1/-2** exposed position.
- `Sneak`: success may create a hidden angle for the next `attack`/`maneuver`; failure may create a short defensive/stealth disadvantage.

Several edges may exist, but the combined modifier is capped at **±3**. This prevents three helpers from producing an absurd +6 while preserving the fact that multiple actors coordinated.

## Lifetime and consumption

Edges are one-use by default and expire quickly (normally by the end of the following round). They are consumed only when a **relevant check actually occurs**. If the GM waives the check under `table_fiat`, the edge is not consumed merely because the engine had proposed a roll.

## Narrative-first adjudication

The GM receives, inside the existing direct narrative call:

- the normal rule proposal;
- any edge already affecting the current check;
- any edge that the current ruling would create.

The GM may accept, adapt or waive the ruling. No tactical critic/planner/model is added.

## Graphwrite Freeform

Freeform keeps `cooperation.model = fiction_first`. A player simply describes helping, covering, distracting, creating leverage, etc. The GM decides whether that fiction deserves an advantage when a later roll becomes useful. v289 does **not** expose the structured edge machinery as a mandatory Freeform action economy.

## AI players

Structured AI players receive in the same existing action-selection prompt:

- their current edges;
- visible ally edges;
- a compact reminder of what `Assist`, `Protect`, `Maneuver` and `Sneak` can change.

This is intended to reduce filler support actions: an AI should assist because the target's next choice benefits, not because “support” sounds socially appropriate.

## Truth and visibility

`tacticalCooperationRuntime` stores edge provenance, source actor/action, target, modifier, applicable checks, created round and expiry. The public/private actor view exposes only that actor's current edge list rather than the whole internal edge store.

## Cost

The tactical layer is deterministic and adds **zero model calls**. It modifies the information passed to an already-required AI-player or GM generation; it does not introduce a separate tactical agent.
