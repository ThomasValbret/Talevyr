# v233 — cockpit seam compression, single-glance staged/commit/reread flow, and no-cockpit-bloat discipline pass report

## Summary

This pass compresses the staged → commit → reread seam in the MJ/operator cockpit into a bounded single-glance flow.

It does not replace the existing detailed cockpit sections.
It adds a compact synthesis layer above them so the operator can read the seam faster without bloating the cockpit.

## What changed

### 1. New seam-flow truth helper

Added:

- `branch_demo/cockpit_seam_flow_truth.py`

This helper derives bounded flow rows from:

- `commitSeamRows`
- `postCommitRows`
- `postCommitRereadRows`

### 2. Operator cockpit now carries seam-flow rows

`operatorCockpit` now exposes:

- `seamFlowDiscipline`
- `seamFlowRows`
- `operatorSummary.seamFlowCount`
- `operatorSummary.hasSingleGlanceSeamFlow`

### 3. `/play` exposes a compact single-glance seam section

The play shell now renders a bounded cockpit-only seam flow for both:

- director workshop
- live regie

This remains absent from `/table`.

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_seam_flow_truth.py branch_demo/engine.py tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity.py tests/test_v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash.py tests/test_v227_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline.py tests/test_v228_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation.py tests/test_v229_staged_repair_priority_ranking_operator_effort_value_hints_and_no_fake_optimal_repair_discipline.py tests/test_v230_cockpit_staged_repair_commit_seam_clarity_explicit_next_step_contract_and_no_implicit_live_apply_discipline.py tests/test_v231_cockpit_post_commit_acknowledgement_truth_staged_state_clearing_and_no_fake_runtime_success_signal.py tests/test_v232_post_commit_reread_guidance_bounded_runtime_truth_focus_and_no_auto_verification_discipline.py`
  - result: `29 passed`

## Honest note

This pass does not shrink the cockpit by deleting existing detail sections.
It adds a bounded single-glance layer so the seam becomes faster to read without flattening the underlying truth.

## Next weakness

The next weakness is no longer the seam readability itself, but whether the operator can tell at a glance which detailed block is still worth opening after reading the compressed flow.
