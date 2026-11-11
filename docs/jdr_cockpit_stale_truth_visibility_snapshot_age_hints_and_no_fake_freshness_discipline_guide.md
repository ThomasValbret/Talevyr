# JDR cockpit stale-truth visibility, snapshot age hints, and no-fake-freshness discipline guide

## Goal

This pass adds a bounded way for the MJ/operator cockpit to show when the currently displayed cockpit truth may already be aging.

It stays cockpit-only.
It does not create runtime telemetry.
It does not claim that any view is live-fresh.

## What changed

### 1. A bounded `staleTruth` layer now exists in `operatorCockpit`

The runtime now builds a compact `staleTruthRows` layer with at most one active snapshot-age row.

Possible hint kinds are:

- `recent_snapshot_hint`
- `aging_snapshot_hint`
- `stale_snapshot_hint`
- `timestamp_missing_no_freshness_claim`

### 2. Snapshot timestamps are now explicit

`operatorCockpit` now carries a `snapshotBuiltAt` timestamp.

This allows the cockpit to say:

- this snapshot is still recent,
- this snapshot is already aging,
- this snapshot may now be stale,
- or no timestamp is available so no freshness claim should be made.

### 3. Explicit commit events now carry `committedAt`

The explicit cockpit commit acknowledgement now records `committedAt`.

This is not used to claim success.
It only supports bounded age-aware cockpit truth.

### 4. The hint is shown inside the cockpit summary only

The play shell summary now renders a small `Snapshot age:` hint in the operator cockpit summary.

This remains:

- cockpit-facing only,
- bounded and textual,
- and absent from ordinary table-facing output.

## What this pass does not do

This pass does **not**:

- add live metrics,
- add polling-based staleness scoring,
- claim runtime health from recency,
- claim that a recent snapshot is guaranteed fresh,
- or leak cockpit age language into the table surface.

## Why this matters

The cockpit had become more capable across recent passes, but that also increases the risk that an operator implicitly treats whatever is visible as still current.

This pass adds a small honesty layer:

- snapshots can age,
- stale detail should be reread,
- and recency is not the same thing as runtime success.
