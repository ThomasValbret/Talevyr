# JDR cockpit followup stability hints, tie-break restraint, and no-guidance-oscillation discipline guide

## Goal

This pass tightens the **cockpit follow-up guidance** without widening the cockpit.

The branch already had:

- a single-glance seam flow,
- bounded detail-opening guidance,
- and a short “why this first?” reason.

What was still missing was a truthful way to say whether that first follow-up target is currently:

- stable enough to keep,
- or only a restrained tie-break between two nearly legitimate follow-ups.

The goal is to reduce cockpit re-scanning and stop the guidance from appearing to oscillate between adjacent sections.

## What changed

### 1. New bounded follow-up stability truth

The runtime now builds a compact `followupStability` layer.

It can currently expose one of two useful readings for the first follow-up target:

- `stable_first_target`
- `bounded_tie_break`

This layer does **not** create a new workflow.
It only annotates the already-selected first follow-up target.

### 2. Stable-first vs restrained tie-break

When the first follow-up target is clearly ahead of the next candidate, the hint is:

- `stable_first_target`

When the next candidate is effectively tied on the bounded priority signal, the hint becomes:

- `bounded_tie_break`

The important rule is not “pick a perfect answer.”
The rule is:

- do not bounce between sections unless current truth actually changes.

### 3. The hint stays inside the existing follow-up block

This pass does **not** add a new cockpit panel.

Instead, it extends the existing follow-up rendering with a short line such as:

- “Follow-up stability: this first target is currently stable enough...”
- or “Follow-up stability: another bounded follow-up is nearly as legitimate...”

That keeps the cockpit compact.

## Truth boundary

This pass still does **not**:

- simulate operator behavior,
- predict future warning changes,
- claim that the chosen follow-up is globally optimal,
- or guarantee that the guidance will remain unchanged after fresh runtime truth appears.

It only adds a bounded **stability hint** on top of the current cockpit truth.

## Why this matters

Without this pass, the cockpit could already tell the operator:

- what the seam is,
- what to open first,
- and why.

But it still lacked one useful final restraint:

> should I keep that first target, or is this basically a tie?

This pass answers that question without turning the cockpit into a larger workflow surface.
