# v230 — cockpit staged-repair commit seam clarity, explicit next-step contract, and no-implicit-live-apply discipline pass report

## Summary

This pass strengthens the operator seam around staged cockpit repairs.

The branch already had:

- bounded staged repair actions,
- warning-delta previews,
- role/pressure redistribution glimpses,
- and effort/value ranking hints.

What was still too implicit was the final transition from:

- staged repair,
- to explicit save / launch / runtime apply.

This pass adds a bounded `commitSeam` truth layer so the cockpit can state clearly:

- the repair is still staged,
- nothing live has changed yet,
- a further explicit step is still required,
- and no implicit live apply should be inferred.

## What changed

### 1. New helper: `branch_demo/cockpit_commit_seam_truth.py`

Added a new helper that derives commit-seam rows from:

- staged repair actions,
- staged repair previews,
- and staged repair priority hints.

### 2. `operatorCockpit` now exposes commit-seam truth

The regie/operator payload now includes:

- `commitSeamDiscipline`
- `commitSeamRows`
- `operatorSummary.commitSeamCount`
- `operatorSummary.hasExplicitNextStepContract`

### 3. Cockpit UI now renders an explicit next-step block

The MJ cockpit now has dedicated commit-seam sections for both:

- workshop / launch-side cockpit
- live regie cockpit

These sections show, in bounded form:

- that the repair is staged only,
- what the next explicit step is,
- and that nothing live has changed yet.

### 4. Context-specific explicit next-step labels

The same staged repair can now surface a context-aware commit label:

- workshop: save or launch explicitly
- live regie: apply AI runtime changes explicitly

This remains a bounded UI clarification only.

## Files changed

- `branch_demo/cockpit_commit_seam_truth.py`
- `branch_demo/engine.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v230_cockpit_staged_repair_commit_seam_clarity_explicit_next_step_contract_and_no_implicit_live_apply_discipline.py`
- `docs/jdr_cockpit_staged_repair_commit_seam_clarity_explicit_next_step_contract_and_no_implicit_live_apply_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_lab_notebook.md`
- `v230_cockpit_staged_repair_commit_seam_clarity_explicit_next_step_contract_and_no_implicit_live_apply_discipline_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_commit_seam_truth.py branch_demo/engine.py tests/test_v230_cockpit_staged_repair_commit_seam_clarity_explicit_next_step_contract_and_no_implicit_live_apply_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v230_cockpit_staged_repair_commit_seam_clarity_explicit_next_step_contract_and_no_implicit_live_apply_discipline.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity.py tests/test_v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash.py tests/test_v227_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline.py tests/test_v228_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation.py tests/test_v229_staged_repair_priority_ranking_operator_effort_value_hints_and_no_fake_optimal_repair_discipline.py`
  - result: `20 passed`

## Honest note

This pass clarifies the seam just before commit.
It does **not** make any commitment safer by itself.
It only makes the operator-facing state more explicit and less misleading.

## Next weakness

The next weakness is no longer “what is the next explicit step?”
It is the lack of a tighter **post-commit acknowledgement truth** once the operator really does save/apply, while still avoiding fake runtime guarantee language.
