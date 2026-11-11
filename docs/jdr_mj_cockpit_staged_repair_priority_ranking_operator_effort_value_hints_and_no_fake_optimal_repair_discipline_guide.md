# JDR MJ cockpit staged-repair priority ranking, operator effort-value hints, and no-fake-optimal-repair discipline guide

## Goal

This pass adds a bounded **priority hint layer** on top of the existing staged-repair cockpit surfaces.

The cockpit already knew how to show:

- bounded repair actions,
- warning-delta previews,
- role-move previews,
- and pressure-redistribution glimpses.

What was still missing was a compact answer to a practical operator question:

> Which staged repair should I look at first, and is the apparent value worth the effort?

This pass answers that question in a bounded way without pretending to compute a globally best repair.

## What changed

### 1. The cockpit now exposes priority rows for staged repairs

A new bounded layer computes `repairPriorityRows`.

Each row provides:

- a rank,
- a priority band,
- a value band,
- an effort band,
- and a short effort/value hint.

This is built strictly from the existing staged-repair preview truth.

## 2. Ranking remains bounded and non-magical

The ranking only uses signals already available in the cockpit preview layer, such as:

- warning codes likely resolved,
- warning codes possibly introduced,
- number of role moves,
- and bounded pressure-shift glimpses.

It does **not** use:

- runtime telemetry,
- latency prediction,
- hidden success rates,
- or any simulation of the future runtime state.

## 3. The operator now gets effort/value hints

The cockpit can now distinguish, in a bounded way:

- repairs that look like a strong first look,
- repairs worth considering next,
- and repairs that should remain situational.

The operator also gets a short sentence explaining why the staged repair looks light or comparatively more valuable.

## 4. No fake optimality is claimed

The pass adds an explicit truth boundary:

- no implied best repair,
- no globally optimal repair claim,
- no runtime outcome guarantee.

This is an operator hint layer, not an optimizer.

## 5. The priority layer stays cockpit-only

The table-facing surface still does not expose:

- staged repair ranking,
- operator effort/value hints,
- or staged cockpit decision support.

The pass keeps that information entirely on the MJ/operator side.

## Why this matters

Once staged repair actions and previews exist, the next friction point is not more telemetry.
It is **decision fatigue**.

This pass reduces that fatigue slightly while keeping the branch truthful.

The cockpit can now say, in effect:

- this staged repair looks like a good first look,
- this one is lighter but smaller,
- this one is more situational,

without pretending to know the future runtime outcome.
