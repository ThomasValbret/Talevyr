# v215 — slot readiness truth, warm/cold ambiguity, and bounded live fallback guidance pass report

## Summary

This pass adds a bounded **slot-level truth surface** for the AI director runtime.

The branch already knew:

- which hidden GM role was mapped to which provider slot,
- which roles were warm or active,
- and how v214 could recover when a covered role failed.

What it still lacked was a truthful answer to a smaller but recurring question:

> Is this slot actually usable now, merely configured, probably cold, or blocked on missing requirements?

v215 adds that answer without pretending to benchmark real model warmth, endpoint health, or provider latency.

## What changed

### 1. New bounded slot-readiness module

Added:

- `branch_demo/slot_readiness.py`

This module computes a compact slot snapshot from already-existing branch truth:

- provider slot configuration,
- per-role slot routing,
- warm roles,
- loaded roles,
- active role,
- and recent contained runtime faults.

It does **not** probe endpoints or claim to measure actual token latency.

### 2. Slot readiness states are now explicit

The new surface can distinguish states such as:

- `hot_active`
- `loaded_standby`
- `warm_cold_ambiguous`
- `configured_cold`
- `configured_unassigned`
- `missing_provider`
- `missing_model`
- `blocked_missing_api_key`
- `blocked_missing_base_url`

This keeps the branch more truthful about what “configured” really means during live play.

### 3. Warm/cold ambiguity is no longer hidden

The runtime now names the middle case explicitly.

If a role is intended to stay warm but the branch cannot honestly prove the slot is already hot, the slot is marked:

- `warm_cold_ambiguous`

That is more truthful than collapsing everything into either “ready” or “broken”.

### 4. Bounded live fallback guidance now exists per slot

Each slot can now expose a small guidance sentence such as:

- move presentation away from an unconfigured slot,
- keep presenter/narrator on a hotter slot,
- treat a continuity slot as bounded fallback only,
- or recognize a loaded standby slot as a usable rescue path.

This guidance remains bounded and inspectable.
It does not pretend to be an optimizer.

### 5. Regie now surfaces slot truth

The GM regie bundle now includes:

- `slotReadiness`

The per-role runtime cards also carry the slot-level truth indirectly through the regie surface, and the regie workshop now has a dedicated summary block for slot readiness.

### 6. Prep-side workshop now surfaces pre-bootstrap slot truth too

The prep workshop now shows a slot-readiness summary before bootstrap.

This pre-bootstrap signal remains intentionally weaker than runtime truth:

- it can reason about configuration,
- role assignment,
- warm-intent,
- and likely cold-start risk,
- but it cannot claim to know server-side credential truth before runtime.

So API-key truth is still explicitly described as unknown until runtime on the prep side.

### 7. Catalog provider metadata is slightly richer

Catalog provider rows now expose enough metadata to support the bounded workshop signal, including:

- `requiresApiKeyEnv`
- `defaultApiKeyEnv`

This is still metadata truth, not runtime probing.

## Files changed

- `branch_demo/slot_readiness.py`
- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v215_slot_readiness_truth_warm_cold_ambiguity_and_live_fallback_guidance.py`
- `docs/jdr_slot_readiness_truth_warm_cold_ambiguity_and_bounded_live_fallback_guidance_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_lab_notebook.md`
- `v215_slot_readiness_truth_warm_cold_ambiguity_and_bounded_live_fallback_guidance_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/slot_readiness.py branch_demo/content.py branch_demo/director_stack.py branch_demo/engine.py tests/test_v215_slot_readiness_truth_warm_cold_ambiguity_and_live_fallback_guidance.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v215_slot_readiness_truth_warm_cold_ambiguity_and_live_fallback_guidance.py tests/test_v214_runtime_fault_containment_role_fallback_ladders_output_validation_and_no_hard_stop_play_continuity.py tests/test_v129_ai_routing_and_actor_rag.py`
  - result: `13 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v209_play_shell_layout_discipline.py`
  - result: `8 passed`

## Honest note

This pass does **not** prove real model warmth.

It does **not**:

- ping endpoints,
- benchmark first-token latency,
- verify remote account quotas,
- or know whether a provider with “warm intent” is truly hot inside the model server.

It adds a **truthful coarse state layer**, not live telemetry fantasy.

## Result

The branch now answers the slot-level question more honestly:

- configured is not the same thing as ready,
- warm intent is not the same thing as proven hotness,
- and a blocked cloud/API slot is no longer visually equivalent to a usable standby slot.

## Next weakness

The next weakness is the lack of a **bounded launch/runtime slot probe** that can distinguish:

- configured-but-cold,
- configured-but-unreachable,
- and configured-and-reachable,

without turning the branch into a monitoring console or fake benchmark tool.
