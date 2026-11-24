# JDR cockpit post-commit acknowledgement truth, staged-state clearing discipline, and no-fake-runtime-success signal guide

## Goal

The MJ cockpit already had a bounded staged-repair workflow:

- staged repair suggestions,
- staged preview,
- staged priority hints,
- explicit seam before commit.

What was still missing was a truthful answer to a simple operator question:

> I clicked the explicit runtime commit. What should the cockpit say now?

This pass adds that answer, while keeping the branch honest.

## What changed

### 1. Post-commit acknowledgement is now explicit

The cockpit can now expose a bounded acknowledgement after an explicit runtime commit.

This acknowledgement lives in:

- `postCommitDiscipline`
- `postCommitRows`

inside `operatorCockpit`.

### 2. The acknowledgement says what happened, not more

A post-commit acknowledgement may mention bounded facts such as:

- role mappings changed,
- routing mode changed,
- allocation mode changed,
- warm-role plan changed,
- an activation request was recorded.

It does **not** claim:

- runtime success,
- healthy endpoint behavior,
- successful model load,
- or any live outcome beyond the explicit commit event itself.

### 3. Staged-state clearing is part of the truth

The new discipline also states that staged markers should now be interpreted as cleared **for that commit event**.

This matters because otherwise the cockpit keeps saying “staged only” even after an explicit apply/save happened, which becomes misleading.

### 4. Current runtime truth remains authoritative

The pass does not introduce a fake success channel.

The correct reading is now:

- explicit cockpit commit happened,
- staged interpretation for that commit should clear,
- now re-read the ordinary runtime truth layers.

That means the operator still has to rely on the existing bounded runtime truths for:

- readiness,
- reachability,
- model-truth confidence,
- and related warning layers.

## Why this matters

Without this pass, the cockpit could become noisy in a subtle way:

- everything before commit was explicit,
- but the moment after commit stayed underspecified,
- so staged messaging risked lingering too long.

This pass reduces that ambiguity without turning the cockpit into a success dashboard.

## What this pass does not do

This pass does **not**:

- confirm runtime success,
- simulate runtime stabilization,
- verify that the new slot/model is truly working,
- or expose anything to the ordinary table surface.

The acknowledgement remains a cockpit-only truth surface.
