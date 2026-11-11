# v234 — cockpit detail-opening guidance, seam-followup targeting, and no-section-hunting discipline pass report

## Summary

This pass adds a bounded cockpit layer that tells the operator which detailed cockpit block should be opened first after the staged → commit → reread seam has been compressed into a single-glance summary.

The goal is not to build a workflow wizard.
The goal is to reduce section-hunting.

## What changed

### 1. New helper

Added:

- `branch_demo/cockpit_detail_opening_truth.py`

This helper builds:

- `detailOpeningDiscipline`
- `detailOpeningRows`
- `detailOpeningCount`
- `hasDetailOpeningGuidance`

### 2. Engine wiring

Updated:

- `branch_demo/engine.py`

`operatorCockpit` now carries the detail-opening guidance layer and corresponding summary counters.

### 3. Cockpit surfaces

Updated:

- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`

Both director and regie cockpit surfaces now include a dedicated bounded follow-up block:

- `director-cockpit-followup`
- `regie-cockpit-followup`

This block remains cockpit-only and does not appear on `/table`.

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_detail_opening_truth.py branch_demo/engine.py tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py`
  - result: `3 passed, 1 warning`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity.py tests/test_v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash.py tests/test_v227_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline.py tests/test_v228_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation.py tests/test_v229_staged_repair_priority_ranking_operator_effort_value_hints_and_no_fake_optimal_repair_discipline.py tests/test_v230_cockpit_staged_repair_commit_seam_clarity_explicit_next_step_contract_and_no_implicit_live_apply_discipline.py tests/test_v231_cockpit_post_commit_acknowledgement_truth_staged_state_clearing_and_no_fake_runtime_success_signal.py tests/test_v232_post_commit_reread_guidance_bounded_runtime_truth_focus_and_no_auto_verification_discipline.py tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py`
  - result: `32 passed, 1 warning`

## Files changed

- `branch_demo/cockpit_detail_opening_truth.py`
- `branch_demo/engine.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py`
- `docs/jdr_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_lab_notebook.md`
- `v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline_pass_report.md`

## Honest note

This pass does not decide the whole operator workflow.
It only points to the first useful detailed cockpit block after the single-glance seam summary.

## Next weakness

The next weakness is no longer “which cockpit section should I open first?”
It is whether the cockpit should also show a bounded **why-this-section-first** explanation that remains legible without duplicating too much of the target section itself.
