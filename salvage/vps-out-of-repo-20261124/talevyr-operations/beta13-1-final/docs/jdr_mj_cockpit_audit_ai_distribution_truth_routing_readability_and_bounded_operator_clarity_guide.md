# JDR MJ cockpit audit, AI distribution truth, routing readability, and bounded operator clarity guide

## Goal

This pass revisits the **MJ cockpit** after the recent chain of runtime-truth passes.

The branch already knew a lot about:

- slot readiness,
- launch/runtime reachability,
- model-truth confidence,
- and bounded fallback ladders.

What was missing was a more compact operator-facing synthesis answering a simpler question:

> How is AI support actually distributed right now, and where is it fragile?

This pass does not add live telemetry or a monitoring dashboard.
It adds a bounded operator synthesis layer above the existing truth layers.

## What changed

### 1. A bounded cockpit synthesis now exists

The branch now builds an `operatorCockpit` snapshot for GM-regie/operator surfaces.

It includes:

- `roleBuckets`
- `roleRows`
- `slotCards`
- `warnings`
- and a small `operatorSummary`

This snapshot is explicitly bounded.
It summarizes existing truth layers instead of replacing them.

## 2. Role distribution is now easier to read

The cockpit now groups director roles into bounded families:

- **Foundation**
- **Rules / arbitration**
- **Cast / companions**
- **Presentation**
- **Support / perception**

This makes it easier to see whether the current routing is:

- spread,
- concentrated,
- or fragile.

## 3. Slot cards now express pressure, not raw dumps

Each slot card now highlights:

- assigned roles,
- continuity-critical pressure,
- table-facing pressure,
- readiness truth,
- reachability truth,
- model-truth confidence,
- and bounded fallback posture.

This is intentionally still compact.
It avoids becoming a provider-debug surface.

## 4. Bounded warnings now exist for genuinely fragile mappings

The cockpit can now raise bounded warnings such as:

- too many continuity-critical roles concentrated on one slot,
- multiple table-facing roles riding a slot with limited model-truth confidence,
- thin or absent fallback coverage for a continuity-critical role,
- or manual per-role routing that is truthful but currently fragile.

These warnings are:

- inspectable,
- non-dramatic,
- and derived from existing truth layers.

## 5. The setup-side workshop gets a launch-side routing snapshot too

The pre-launch director workshop now shows a bounded operator routing snapshot.

This is launch-side only.
It helps the operator inspect routing concentration before play starts, without pretending that launch truth already equals runtime truth.

## 6. The ordinary play surface stays clean

This pass does **not** turn the ordinary play/table surface into an AI console.

The new synthesis is restricted to operator-facing cockpit/regie surfaces.

## What this pass does not do

This pass does **not**:

- add live metrics,
- add streaming observability,
- estimate latency,
- claim provider health beyond existing bounded probes,
- or flatten readiness / reachability / model-truth into one misleading status.

## Why this matters

After v214–v224, the branch had become more truthful internally, but the operator had to mentally recombine too many small truth layers.

This pass makes the cockpit more readable **without lying more**.
