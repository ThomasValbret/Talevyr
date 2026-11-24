# v216 — bounded slot reachability probe, launch/runtime distinction, and no-monitoring-console truth pass report

## Summary

This pass adds a bounded **slot reachability truth layer** on top of v215 slot readiness.

Before v216, the branch could already say:

- which role was routed to which slot,
- whether a slot looked hot / standby / cold / ambiguous / blocked,
- and how v214/v215 could degrade when a role failed.

What it still lacked was a smaller operational answer:

> Is this slot only configured on paper, or can the branch actually reach it right now without pretending to run a monitoring console?

v216 adds that distinction without drifting into fake telemetry.

## What changed

### 1. New bounded slot-reachability module

Added:

- `branch_demo/slot_reachability.py`

This module computes compact slot reachability snapshots from the existing branch truth.

It can produce:

- `slotLaunchReachability`
- `slotRuntimeReachability`

### 2. Launch truth and runtime truth are now separated

The branch now distinguishes:

- launch-side configuration truth
- and runtime single-probe truth

For local slots, launch truth can now honestly say only:

- probe deferred,
- blocked on missing base URL,
- blocked on missing provider/model,
- or configured but unassigned.

Runtime can now go one step further for local slots:

- perform one bounded endpoint probe,
- expose `bounded_probe_reachable` or `bounded_probe_unreachable`,
- and stop there.

### 3. Cloud/API truth remains bounded on purpose

Cloud/API-facing slots now separate cleanly from local probed slots.

When a credential requirement is satisfied, the truthful state remains:

- `credential_ready_unprobed`

not:

- healthy,
- warm,
- benchmarked,
- or continuously monitored.

### 4. Regie now exposes both reachability layers

The GM regie bundle now includes:

- `slotLaunchReachability`
- `slotRuntimeReachability`

This allows the manager to compare:

- what looked merely launch-configured,
- and what the runtime could actually reach once live.

### 5. `/play` now shows the distinction without becoming a console

The prep workshop now shows:

- a launch-only reachability summary

The live regie now shows:

- a launch-side summary
- and a runtime single-probe summary

The UI remains intentionally small and non-telemetric.

### 6. Director role cards now inherit runtime reachability truth

Per-role runtime cards now carry:

- `slotReachabilityState`
- `slotReachabilityLabel`
- `slotReachabilityBand`

This makes it easier to see which hidden GM role is standing on a merely configured slot versus a currently reachable slot.

## Files changed

- `branch_demo/slot_reachability.py`
- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v216_bounded_slot_reachability_probe_launch_runtime_distinction_and_no_monitoring_console_truth.py`
- `docs/jdr_bounded_slot_reachability_probe_launch_runtime_distinction_and_no_monitoring_console_truth_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_lab_notebook.md`
- `v216_bounded_slot_reachability_probe_launch_runtime_distinction_and_no_monitoring_console_truth_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/slot_reachability.py branch_demo/content.py branch_demo/director_stack.py branch_demo/engine.py tests/test_v216_bounded_slot_reachability_probe_launch_runtime_distinction_and_no_monitoring_console_truth.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v216_bounded_slot_reachability_probe_launch_runtime_distinction_and_no_monitoring_console_truth.py tests/test_v215_slot_readiness_truth_warm_cold_ambiguity_and_live_fallback_guidance.py tests/test_v214_runtime_fault_containment_role_fallback_ladders_output_validation_and_no_hard_stop_play_continuity.py tests/test_v129_ai_routing_and_actor_rag.py`
  - result: `17 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v209_play_shell_layout_discipline.py`
  - result: `8 passed`

## Honest note

This pass does **not** add:

- continuous polling,
- provider health monitoring,
- GPU/VRAM truth,
- latency benchmarking,
- proof that the requested model is really warm behind the reachable endpoint,
- or active cloud health checks.

It adds only a **bounded distinction** between launch-side configuration truth and one runtime reachability snapshot.

## Result

The branch now answers the slot-level question more honestly:

- configured is not the same thing as reachable,
- launch truth is not the same thing as runtime truth,
- cloud credential truth is not the same thing as live endpoint health,
- and the shell stays readable instead of turning into an ops panel.

## Next weakness

The next weakness is no longer “can the branch reach the slot endpoint at all?”
It is the lack of a small truthful distinction between:

- endpoint reachable,
- endpoint reachable but probably wrong/cold model,
- and endpoint reachable with the correct role-bearing slot actually active now,

without drifting into a fake load/telemetry dashboard.
