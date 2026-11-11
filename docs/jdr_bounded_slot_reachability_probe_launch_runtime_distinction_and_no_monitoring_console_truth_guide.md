# JDR bounded slot reachability probe, launch/runtime distinction, and no-monitoring-console truth guide

## Goal

This pass adds a **bounded slot reachability truth layer** on top of v215 slot readiness.

Before v216, the branch could already say:

- which hidden GM role was mapped to which slot,
- whether a slot looked hot, standby, cold, ambiguous, or blocked,
- and how v214/v215 could degrade when a role failed.

But it still lacked a smaller operational answer:

> Is this slot only configured on paper, or can the branch actually reach it right now without pretending to run a monitoring console?

## What changed

### 1. Launch truth and runtime truth are now separated explicitly

The branch now distinguishes between:

- **launch-side truth**
- and **runtime single-probe truth**

That matters because those two surfaces should not say the same thing.

At launch time, the shell can honestly know only things like:

- provider/model presence,
- obvious missing base URL,
- obvious missing API-key requirement,
- and whether a local slot would need a runtime probe later.

During runtime, the backend can go one step further for local slots:

- perform **one bounded reachability probe**,
- record the result,
- and expose that single snapshot in regie.

### 2. Local slots can now receive a bounded runtime probe

Added:

- `branch_demo/slot_reachability.py`

This module can build two compact slot snapshots:

- `slotLaunchReachability`
- `slotRuntimeReachability`

For local-native and local OpenAI-compatible slots, runtime can now attempt one short TCP connect against the resolved endpoint.

Important truth boundary:

- this is **not** a benchmark,
- **not** model-warmth proof,
- **not** first-token latency truth,
- and **not** continuous provider health monitoring.

It is only a bounded reachability check.

### 3. New reachability states are now explicit

Examples now exposed by the branch:

- `probe_deferred_to_runtime`
- `credential_ready_unprobed`
- `bounded_probe_reachable`
- `bounded_probe_unreachable`
- `bounded_probe_inconclusive`
- `launch_truth_limited`
- `runtime_truth_limited`

The blocked states remain compatible with the slot-readiness surface too:

- `missing_provider`
- `missing_model`
- `blocked_missing_api_key`
- `blocked_missing_base_url`

### 4. Cloud/API truth remains intentionally bounded

For cloud/API-facing slots, the branch still refuses to become a fake health dashboard.

If the expected credential requirement is satisfied, the truthful state is still closer to:

- `credential_ready_unprobed`

not:

- “healthy”
- “fast”
- “warm”
- or “good to narrate with low latency”

The branch deliberately avoids active cloud/provider polling here.

### 5. The regie bundle now exposes both slot reachability layers

The GM regie surface now carries:

- `slotLaunchReachability`
- `slotRuntimeReachability`

That allows the operator to compare:

- what looked merely configured before launch,
- and what the backend could actually reach once the session was running.

### 6. The `/play` shell now shows the distinction without becoming a console

The prep-side workshop now shows:

- a **launch-only reachability truth** summary

The live regie now shows:

- a **launch-side truth** summary
- and a **runtime single-probe truth** summary

Each summary remains intentionally small.
It does not show logs, repeated timestamps, or continuous polling status.

### 7. Per-role runtime cards now also inherit the slot reachability signal

Director role cards now expose, alongside slot readiness:

- slot reachability state,
- slot reachability label,
- and slot reachability band.

That gives the manager a more honest “which role is standing on which ground” view during play.

## Design rule

The right mental model is now:

- **routing** tells you where the role goes,
- **slot readiness** tells you how warm/cold/blocked that path looks,
- **slot reachability** tells you whether launch truth or one bounded runtime probe supports that path,
- and **fault containment** tells you how the branch survives if that path still fails.

These are four related layers, not one giant status blob.

## Important truth boundary

This pass does **not** add:

- a monitoring console,
- repeated probes in the background,
- measured provider latency,
- GPU/VRAM verification,
- quota/credit truth for cloud APIs,
- or proof that a reachable endpoint is loaded with the right model.

So `bounded_probe_reachable` means only:

- one short connection attempt succeeded,
- not that the model is fast, hot, high-quality, or currently idle.

## Why this matters

Without this pass, several operationally different situations still looked too similar:

- local slot configured but not yet checked,
- local slot configured and actually reachable,
- local slot configured but unreachable,
- cloud slot blocked by missing credential,
- cloud slot credential-ready but intentionally unprobed.

After v216, the branch separates those cases more honestly while still refusing to turn the JDR shell into an ops dashboard.
