# JDR bounded turn wait-state truth, soft stall detection, and fiction-compatible continuity pacing guide

## Goal

This pass adds a small, truthful waiting discipline for live turns.

The branch already knew how to avoid hard-stops and how to keep model/provider truth out of the normal play surface.
What was still missing was a bounded way to distinguish:

- a tiny invisible delay,
- a real but still healthy generation wait,
- and a longer delay that deserves a **soft stall** signal.

The pass stays deliberately light.
It does not add a progress bar, ETA, spinner grammar, or model-loading dashboard.

## What changed

### 1. New bounded wait-state truth layer

The branch now defines a small wait-state vocabulary:

- `none`
- `grace_window`
- `perceptible_wait`
- `sustained_wait`
- `soft_stall_watch`

This is implemented in `branch_demo/turn_wait_truth.py`.

### 2. The grace window stays invisible

Very short waits should not create UI noise.

So the shell keeps a short invisible grace window before showing any waiting banner at all.

### 3. Longer waits are surfaced lightly

Once the delay becomes perceptible, `/play` and `/table` may surface a small banner.

That banner remains:

- generic,
- fiction-compatible,
- and non-technical.

### 4. Soft stall detection stays soft

A longer wait can now escalate to `soft_stall_watch`.

This does **not** mean the branch claims a true backend stall detector.
It only means the front-end delay has become long enough that silence would feel false.

### 5. No fake progress telemetry

The waiting surfaces still refuse:

- percentages,
- ETAs,
- progress bars,
- “model loading” theatre,
- or named provider/model leakage on the normal play surface.

## Design rule

The branch should acknowledge waiting truthfully, but with a light hand.

That means:

- no invisible long silence,
- no rigid state machine dominating play,
- and no conversion of the tabletop shell into an ops console.

## Runtime/regie exposure

The runtime/regie bundle now exposes a bounded `turnWaitTruth` manifest so the backstage surfaces can stay explicit about what the shell is allowed to claim.

This manifest includes:

- the bounded wait states,
- the thresholds,
- and the explicit `noFakeProgressTelemetry` rule.

## What this pass does not do

This pass does **not**:

- measure true backend compute latency,
- prove that an individual model is loading,
- build a progress bar,
- estimate remaining time,
- or force the table through rigid timing phases.

It is a small pacing-truth pass, not a monitoring system.
