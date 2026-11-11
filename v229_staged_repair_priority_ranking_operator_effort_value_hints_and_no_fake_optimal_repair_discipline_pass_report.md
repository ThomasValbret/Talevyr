# v229 — staged-repair priority ranking, operator effort-value hints, and no-fake-optimal-repair discipline pass report

## Summary

This pass adds a bounded priority layer to the MJ cockpit staged-repair flow.

The branch already supported:

- bounded staged repair actions,
- warning-delta previews,
- role-distribution previews,
- and pressure-redistribution glimpses.

What it still lacked was a compact way to help the operator decide which staged repair deserves first attention.

This pass adds:

- priority ranking,
- operator effort/value hints,
- and an explicit no-fake-optimality discipline.

## What changed

### 1. New cockpit repair priority helper

Added:

- `branch_demo/cockpit_repair_priority_truth.py`

This helper derives a bounded ranking from current staged preview truth.

### 2. Operator cockpit now exposes priority rows

`operatorCockpit` now includes:

- `repairPriorityDiscipline`
- `repairPriorityRows`
- `operatorSummary.repairPriorityCount`

### 3. Cockpit UI now shows bounded effort/value hints

The MJ cockpit can now display, for each staged repair:

- priority rank,
- priority band,
- value band,
- effort band,
- and a short effort/value hint.

### 4. No fake optimality claim is made

The new priority discipline explicitly states:

- `noOptimalRepairClaim = true`
- `currentTruthOnly = true`
- `runtimeOutcomeNotImplied = true`

## Files changed

- `branch_demo/cockpit_repair_priority_truth.py`
- `branch_demo/engine.py`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v229_staged_repair_priority_ranking_operator_effort_value_hints_and_no_fake_optimal_repair_discipline.py`
- `docs/jdr_mj_cockpit_staged_repair_priority_ranking_operator_effort_value_hints_and_no_fake_optimal_repair_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_lab_notebook.md`
- `v229_staged_repair_priority_ranking_operator_effort_value_hints_and_no_fake_optimal_repair_discipline_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_repair_priority_truth.py branch_demo/engine.py tests/test_v229_staged_repair_priority_ranking_operator_effort_value_hints_and_no_fake_optimal_repair_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v229_staged_repair_priority_ranking_operator_effort_value_hints_and_no_fake_optimal_repair_discipline.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v112_regie_widgets_and_ai_mj_console.py`
  - result: `2 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v227_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v228_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation.py`
  - result: `3 passed`

## Honest note

The new ranking is only a bounded operator hint layer.

It does not compute the best repair.
It does not simulate runtime.
It does not predict latency or stability after apply.

## Next weakness

The next weakness is no longer “which staged repair should I inspect first?”
It is the lack of a bounded seam showing **what commit/apply step would actually look like next** once the operator chooses to move forward.
