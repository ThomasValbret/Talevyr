# JDR MJ cockpit staged-repair role-distribution preview, pressure-redistribution glimpse, and no-fake-runtime-simulation discipline guide

## Goal

This pass extends the bounded staged-repair preview already present in the MJ cockpit.

Before this pass, the cockpit could preview:

- warning deltas,
- likely resolved warning codes,
- likely introduced warning codes.

What was still missing was a more operator-friendly answer to:

- which role would move where,
- which slot would lose or gain continuity pressure,
- and how table-facing pressure would redistribute,

without pretending to run a real runtime simulation.

## What changed

### 1. Each staged repair preview can now show role-distribution changes

The preview now includes bounded `roleMoveRows`.

These rows only describe a static routing reassignment glimpse such as:

- role label,
- source slot,
- destination slot,
- continuity-critical flag,
- table-facing flag.

This is a routing preview only.
It is **not** a claim that the live runtime has already changed.

### 2. Each staged repair preview can now show a bounded pressure redistribution glimpse

The preview now also includes `pressureDeltaRows` for the touched slots.

These rows summarize only:

- continuity-critical role count before/after,
- table-facing role count before/after.

This gives the operator a small pressure-redistribution glimpse without inventing latency, warm-state, or downstream runtime success claims.

### 3. The preview discipline now states the truth boundary more clearly

`repairPreviewDiscipline` now keeps the previous warning-delta truth but adds:

- `noRuntimeSimulation = true`
- `roleDistributionPreview = static_reassignment_only`
- `pressureRedistributionPreview = bounded_glimpse_only`

So the cockpit is now allowed to say:

- “Narrator would move from Story slot to Backup slot.”
- “Story slot continuity pressure would drop from 3 to 2.”

But it still refuses to say:

- that the runtime would certainly improve,
- that generation latency would improve,
- or that the live system has already applied anything.

### 4. The preview remains cockpit-only

The new distribution/pressure glimpse stays inside the MJ/operator cockpit.

It does **not** leak into:

- the ordinary table surface,
- the player portal,
- or the paper-first play loop.

## What this pass does not do

This pass does **not**:

- simulate runtime execution,
- predict exact live stability,
- promise faster generation,
- claim that a staged repair will definitely solve the operator’s problem,
- or turn the cockpit into a runtime simulator.

It is still a bounded operator preview pass.

## Why this matters

Warning deltas alone were useful, but still abstract.

This pass makes the staged-repair preview easier to reason about by answering:

- what moves,
- where the pressure goes,
- and which slot stops carrying as much role load,

while staying truthful about the fact that this remains only a static preview from current cockpit truth.
