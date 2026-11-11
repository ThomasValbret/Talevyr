# JDR cockpit write-back discipline, bounded routing repair actions, and no-accidental-runtime-thrash guide

## Goal

The MJ cockpit had become easier to read after v225, but inspection and correction were still loosely coupled.

This pass adds a bounded write-back seam so the operator can stage a small routing repair directly from the cockpit **without** turning the branch into a live observability console or a hot-swapping control product.

## What changed

### 1. The cockpit now exposes bounded repair actions

When the operator snapshot shows a fragile distribution, the cockpit can now propose a small set of routing repairs such as:

- splitting presenter and narrator across two slots,
- offloading one continuity-supporting role from an over-concentrated slot,
- or rerouting one blocked continuity role toward an already configured alternate slot.

These are **bounded** actions, not general-purpose editing automation.

### 2. Write-back is staged only

Every cockpit repair action is marked with an explicit discipline:

- staged only,
- explicit save required,
- no live auto-apply,
- no activation change,
- no warm-role mutation,
- no provider-pool mutation.

So the operator can use the cockpit to prepare a safer routing state without accidentally thrashing the live runtime.

### 3. The cockpit now distinguishes inspection from application

The new repair buttons do **not** patch the server immediately.

They only stage bounded routing edits into the current controls:

- in the pre-launch AI director workshop, or
- in the live MJ regie controls.

The operator still has to explicitly apply the live runtime changes through the existing save/apply action.

### 4. The branch stays truthful about what is and is not repaired

The pass does not pretend to solve every routing problem.

It only proposes a few inspectable actions when there is a believable bounded path such as:

- a configured alternate slot,
- a less concentrated slot,
- or an alternate slot with better bounded readiness / reachability / model-truth conditions.

It does not invent live telemetry, performance predictions, or automatic failover orchestration.

## What this pass does not do

This pass does **not**:

- auto-save cockpit repairs,
- auto-activate a new live role,
- rewrite provider pools,
- mutate warm-role policy behind the operator's back,
- or turn the cockpit into a continuous runtime tuning surface.

## Why this matters

The operator can now move from:

- "I see that routing is fragile"

to

- "I can stage one bounded correction safely"

without making the play branch behave like a monitoring or orchestration console.
