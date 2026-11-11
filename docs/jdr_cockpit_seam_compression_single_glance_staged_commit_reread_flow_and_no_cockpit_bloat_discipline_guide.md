# JDR cockpit seam compression, single-glance staged/commit/reread flow, and no-cockpit-bloat discipline guide

## Goal

The recent cockpit passes made the staged → commit → reread seam more truthful, but also more spread across multiple operator-only sections.

This pass adds a bounded **single-glance seam flow** so the operator can understand, at a glance:

- what is still only staged,
- whether an explicit commit already happened,
- and what the next reread posture is,

without pretending to simulate runtime and without leaking any of this to the ordinary table.

## What changed

### 1. New bounded seam-flow layer

The cockpit now exposes a compact `seamFlowRows` layer.

This layer is derived only from already-existing cockpit truths:

- staged commit seam rows,
- post-commit acknowledgement rows,
- and post-commit reread rows.

It does not invent a new state machine.

### 2. Single-glance operator row

The new flow rows compress the seam into one bounded sentence such as:

- staged only → explicit commit still required → re-read current runtime truth manually
- or explicit commit recorded → staged markers cleared for that commit → re-read current operator snapshot first

The detailed rows remain available separately if the operator wants to inspect them.

### 3. No cockpit bloat discipline

The seam-flow layer is explicitly capped and compact.

It is not a new dashboard.
It is a small synthesis layer above existing truths.

### 4. No table spillover

This flow remains cockpit-only.
It does not appear on `/table` and is not injected into table-facing output.

## Truth boundary

This pass does **not**:

- auto-verify runtime,
- imply runtime success,
- replace the detailed staged/commit/reread rows,
- or turn the cockpit into a monitoring surface.

The correct reading is:

> a bounded single-glance seam compression, with detailed rows still authoritative when deeper inspection is needed.
