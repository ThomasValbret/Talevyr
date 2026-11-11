# JDR slot readiness truth, warm/cold ambiguity, and bounded live fallback guidance guide

## Goal

This pass makes the AI director surface more truthful at the **slot** level.

Before v215, the branch already knew:

- which role was routed to which slot,
- which roles were warm,
- which role was active,
- and how v214 could recover if a covered LLM role failed.

But it still lacked a small truthful answer to this question:

> Is this slot live-ready now, merely configured, probably cold, or blocked on something obvious?

## What changed

### 1. Slot truth is now explicit

Each provider slot can now be described with a bounded readiness state.

Examples:

- `hot_active`
- `loaded_standby`
- `warm_cold_ambiguous`
- `configured_cold`
- `configured_unassigned`
- `missing_provider`
- `missing_model`
- `blocked_missing_api_key`
- `blocked_missing_base_url`

This helps the branch stop treating every non-empty provider slot as equally usable.

### 2. Warm/cold ambiguity is now named instead of hidden

One of the most important additions is the explicit middle state:

- `warm_cold_ambiguous`

This means:

- the slot is not simply “dead”,
- it is not honestly proven “hot” either,
- and the runtime should not overstate what it knows.

That matters especially for presenter-facing or continuity-facing roles.

### 3. Live fallback guidance is now attached to each slot

The branch now exposes a short bounded guidance sentence per slot.

Typical guidance examples:

- move `gm_presenter` / `narrator` away from an unconfigured slot,
- treat a continuity slot as bounded fallback only,
- keep a hot presenter slot alive during a scene,
- use a loaded standby slot as the next rescue path,
- or accept a cast-only cold slot before sacrificing presenter quality.

This is guidance, not automatic orchestration.

### 4. The GM regie bundle now carries `slotReadiness`

The hidden/regie surface now includes a dedicated slot summary.

That means the manager can inspect, during play:

- which slots are hot,
- which are only standby-ready,
- which are ambiguous,
- and which are blocked by missing configuration.

### 5. The prep-side workshop also gets a bounded version

Before bootstrap, the workshop can now still show a useful slot summary based on:

- slot configuration,
- role routing,
- and warm-role intent.

But this prep-side signal stays weaker on purpose.

It may say, in effect:

- this slot looks cold,
- this slot is routed to presenter roles,
- this slot is probably only fallback material,
- or credential truth is not yet knowable before runtime.

### 6. Provider metadata now supports this truth a bit better

Catalog provider rows now expose enough metadata to support this bounded surface, such as:

- whether an API key env is normally required,
- and the default env variable name.

Again, this is metadata truth, not a real credential/endpoint check.

## Design rule

The right mental model is now:

- routing tells you **where** a role goes,
- slot readiness tells you **how trustworthy that path looks right now**,
- and v214 fault containment tells you **how the branch survives when that path still fails**.

These are related, but they are not the same layer.

## Important truth boundary

This pass does **not**:

- measure real provider warmth,
- benchmark latency,
- check GPU/VRAM reality,
- prove endpoint reachability,
- or verify cloud quota/credits.

So `hot_active` means:

- active in branch/runtime terms,
- not guaranteed fast in physical provider terms.

And `warm_cold_ambiguous` means exactly what it says:

- the branch sees intent or structure suggesting warmth,
- but cannot honestly prove the model is already hot.

## Why this matters

Without this pass, several visually similar slots could mean very different things:

- a real standby slot,
- a cold but configured slot,
- a slot with no model,
- or a cloud slot blocked by missing credentials.

After v215, those cases are separated more honestly, and the operator gets a bounded suggestion about how to degrade live play safely.
