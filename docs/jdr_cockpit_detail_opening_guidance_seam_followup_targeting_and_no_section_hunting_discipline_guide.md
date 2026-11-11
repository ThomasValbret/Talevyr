# JDR cockpit detail-opening guidance, seam-followup targeting, and no-section-hunting discipline guide

## Goal

The previous pass compressed the staged → commit → reread seam into a bounded single-glance flow.

That helped the operator understand the seam quickly, but it still left a practical question open:

> After that single glance, which detailed cockpit block should I open first?

This pass adds a bounded answer to that question without turning the cockpit into a workflow wizard.

## What changed

### 1. A bounded follow-up targeting layer now exists

The operator cockpit now exposes:

- `detailOpeningDiscipline`
- `detailOpeningRows`

This layer does not replace the detailed sections.
It only points the operator toward the first useful detail block to open.

### 2. Single-glance seam rows now have a follow-up target

The current logic stays deliberately small:

- if the seam is **post-commit acknowledged**, the first useful detailed follow-up is the **post-commit reread** block;
- if the seam is still **staged only**, the first useful detailed follow-up is the **preview / priority** block.

So the operator no longer has to scan all cockpit blocks to guess what should be opened next.

### 3. The cockpit stays bounded

This pass does **not** add:

- a wizard,
- an auto-expanding workflow,
- a hidden click order engine,
- or any runtime success inference.

It only adds bounded follow-up targeting.

## Truth boundary

The new layer is intentionally narrow.

It tells the operator:

- which block is most useful to open first,
- based on the current seam state,
- using only already available cockpit truth.

It does **not** claim:

- that opening that block is sufficient,
- that a runtime outcome is guaranteed,
- or that the cockpit has discovered a globally optimal navigation path.

## Why this matters

Without this layer, the cockpit could become readable in principle while still being annoying in practice.

The operator could understand the seam at a high level, but still waste time hunting for the correct detailed section.

This pass reduces that hunting without bloating the cockpit.
