# v231 — cockpit post-commit acknowledgement truth, staged-state clearing discipline, and no-fake-runtime-success signal pass report

## Summary

This pass adds a bounded **post-commit acknowledgement** layer to the MJ cockpit.

The cockpit could already show:

- staged repair actions,
- bounded previews,
- priority hints,
- and the explicit seam before commit.

What it still lacked was a truthful way to say:

- an explicit cockpit commit has just happened,
- staged markers should now be treated as cleared for that commit,
- but runtime success is **not** implied.

This pass keeps that acknowledgement strictly inside cockpit/operator surfaces.
It does not leak into the ordinary table surface.

## What changed

### 1. New bounded post-commit truth helper

Added:

- `branch_demo/cockpit_post_commit_truth.py`

This helper turns a recent explicit cockpit commit event into a bounded operator-facing acknowledgement row.

### 2. Operator cockpit now exposes post-commit truth

`operatorCockpit` now carries:

- `postCommitDiscipline`
- `postCommitRows`
- `operatorSummary.postCommitCount`
- `operatorSummary.hasRecentExplicitCommit`

### 3. Explicit runtime commit now records a truthful acknowledgement source

The live runtime update path now records a bounded commit acknowledgement event when an explicit runtime patch really changes routing/runtime-control state.

This acknowledgement is based on:

- changed role mappings,
- routing mode change,
- allocation mode change,
- warm-role change,
- explicit activation request,
- and related runtime-control deltas.

### 4. Cockpit surfaces now render post-commit acknowledgement

The play-shell cockpit now includes a bounded post-commit acknowledgement block for:

- director workshop cockpit
- live regie cockpit

The workshop view normally stays empty.
The live regie cockpit can show the recent explicit commit acknowledgement returned by the backend.

### 5. Truth boundary is explicit

The acknowledgement says only that:

- an explicit cockpit commit happened,
- staged markers should clear for that commit,
- and current runtime truth remains authoritative.

It does **not** say that:

- the runtime is healthy,
- the slot is truly hot,
- the model is ready,
- or the apply succeeded in any operational sense beyond the commit itself.

## Files changed

- `branch_demo/cockpit_post_commit_truth.py`
- `branch_demo/engine.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v231_cockpit_post_commit_acknowledgement_truth_staged_state_clearing_and_no_fake_runtime_success_signal.py`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_cockpit_post_commit_acknowledgement_truth_staged_state_clearing_and_no_fake_runtime_success_signal_guide.md`
- `docs/jdr_lab_notebook.md`
- `v231_cockpit_post_commit_acknowledgement_truth_staged_state_clearing_and_no_fake_runtime_success_signal_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_post_commit_truth.py branch_demo/engine.py tests/test_v231_cockpit_post_commit_acknowledgement_truth_staged_state_clearing_and_no_fake_runtime_success_signal.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v231_cockpit_post_commit_acknowledgement_truth_staged_state_clearing_and_no_fake_runtime_success_signal.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity.py tests/test_v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash.py tests/test_v227_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline.py tests/test_v228_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation.py tests/test_v229_staged_repair_priority_ranking_operator_effort_value_hints_and_no_fake_optimal_repair_discipline.py tests/test_v230_cockpit_staged_repair_commit_seam_clarity_explicit_next_step_contract_and_no_implicit_live_apply_discipline.py`
  - result: `23 passed`

## Honest note

This pass does not provide a runtime-success confirmation layer.
It only acknowledges that an explicit cockpit commit occurred and that staged-state interpretation should reset accordingly.

## Next weakness

The next weakness is no longer “did a commit just happen?”
It is whether the cockpit can show, in a bounded way, **what current runtime truth should now be re-read first** after that commit, without pretending to verify success automatically.
