# JDR cockpit stale-first followup restraint, summary-reread nudge, and no-extra-cockpit-branch discipline guide

## Goal

This pass keeps the cockpit guidance compact when cockpit truth is no longer very fresh.

The branch already knows:

- which detail block to open first,
- why that block comes first,
- whether that choice is stable,
- and whether the visible cockpit snapshot may already be aging or stale.

What was still missing was a small restraint layer:

> if the cockpit snapshot is already aging or stale, should the operator first reread the current summary before diving into deeper detail?

## What changed

### 1. A bounded stale-first followup layer now exists

The cockpit now exposes a compact `staleFirstFollowup` layer.

It does not create a new workflow.
It does not add a new cockpit panel.
It only adds a small nudge when the visible cockpit truth is already aging, stale, or missing a trustworthy timestamp.

### 2. The operator can be nudged to reread the current summary first

When the cockpit snapshot is not fresh enough for fine-grained trust, the followup guidance may now say, in effect:

- reread the current operator summary first,
- then open the already targeted detail block.

This is deliberately weaker than a new command path.
The existing detail-opening target remains the target.

### 3. No extra cockpit branch is created

This pass explicitly avoids turning stale-truth visibility into a new branch such as:

- “summary mode”, then
- “detail mode”, then
- another verification mode.

The followup still points at the same detailed block.
The stale-first layer only inserts a bounded summary reread nudge before it when useful.

## Truth boundary

This pass does **not**:

- verify runtime automatically,
- claim that rereading the summary makes the cockpit fresh again,
- create a new cockpit panel,
- or imply runtime success.

It is only a restraint layer for stale or aging cockpit truth.
