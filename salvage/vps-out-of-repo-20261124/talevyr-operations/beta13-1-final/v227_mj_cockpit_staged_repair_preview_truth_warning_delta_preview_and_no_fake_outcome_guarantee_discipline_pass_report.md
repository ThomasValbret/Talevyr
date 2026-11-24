# v227 — MJ cockpit staged-repair preview truth, warning-delta preview, and no-fake-outcome-guarantee discipline pass report

## Summary

This pass adds a bounded preview layer on top of the staged cockpit routing-repair actions introduced in v226.

The operator can now see, in a truthful and limited way:

- what a staged repair is likely to improve,
- whether it mainly reduces warnings,
- whether it trades one warning for another,
- or whether no visible warning delta is currently apparent.

The pass remains cockpit-only.
Nothing from this preview leaks into the ordinary table surface.

## What changed

### 1. New backend helper for staged-repair preview truth

Added:

- `branch_demo/cockpit_repair_preview_truth.py`

This helper computes preview truth from the current cockpit snapshot and the staged repair actions.
It only predicts **warning deltas** from the current bounded truth.

### 2. `operatorCockpit` now carries preview surfaces

The regie/operator payload now includes:

- `repairPreviewDiscipline`
- `repairPreviews`
- `operatorSummary.repairPreviewCount`

### 3. The play shell now renders cockpit preview panels

Added operator-only preview rendering for:

- the launch/workshop cockpit,
- the live MJ/regie cockpit.

The preview remains outside `/table`.

## Files changed

- `branch_demo/cockpit_repair_preview_truth.py`
- `branch_demo/engine.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v227_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline.py`
- `docs/jdr_mj_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_lab_notebook.md`
- `v227_mj_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_repair_preview_truth.py branch_demo/content.py branch_demo/engine.py tests/test_v227_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v227_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v215_slot_readiness_truth_warm_cold_ambiguity_and_live_fallback_guidance.py tests/test_v216_bounded_slot_reachability_probe_launch_runtime_distinction_and_no_monitoring_console_truth.py tests/test_v217_reachable_endpoint_model_truth_role_bearing_slot_confidence_and_no_fake_load_telemetry.py`
  - result: `17 passed`

## Honest note

This pass previews only the **current warning-delta picture**.
It does not guarantee that a staged routing repair will succeed once applied live.

## Next weakness

The next weakness is no longer "can the cockpit show a preview?"
It is whether the cockpit can show a more concrete, still-bounded **before/after role distribution preview** without overpromising a full runtime outcome.
