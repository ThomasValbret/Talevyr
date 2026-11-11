# v228 — MJ cockpit staged-repair role-distribution preview, pressure-redistribution glimpse, and no-fake-runtime-simulation discipline pass report

## Summary

This pass extends the staged-repair preview inside the MJ cockpit.

The cockpit already knew how to show:

- bounded repair actions,
- and bounded warning-delta previews.

It now also shows, in a bounded operator-facing way:

- which roles would move,
- which slots would gain or lose continuity pressure,
- and which slots would gain or lose table-facing pressure,

without pretending to run a live runtime simulation.

## What changed

### 1. Bounded role-distribution preview added to staged repair previews

Each repair preview can now expose `roleMoveRows`.

These rows show a static reassignment glimpse only.

### 2. Bounded pressure redistribution glimpse added

Each repair preview can now expose `pressureDeltaRows` summarizing:

- continuity-critical role count before/after,
- table-facing role count before/after,

for the touched slots only.

### 3. Preview discipline remains explicitly non-simulative

The preview discipline now also states:

- `noRuntimeSimulation = true`
- `roleDistributionPreview = static_reassignment_only`
- `pressureRedistributionPreview = bounded_glimpse_only`

### 4. Cockpit-only rendering preserved

The new preview detail remains inside cockpit surfaces in `/play`.

No new operator preview surface is exposed on `/table`.

## Files changed

- `branch_demo/cockpit_repair_preview_truth.py`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v228_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation.py`
- `docs/jdr_mj_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_lab_notebook.md`
- `v228_mj_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation_discipline_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_repair_preview_truth.py branch_demo/engine.py tests/test_v228_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v228_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity.py tests/test_v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash.py tests/test_v227_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline.py`
  - result: `14 passed`

## Honest note

This pass does not simulate runtime behavior.
It previews only a static role/pressure redistribution glimpse from the current cockpit truth.

## Next weakness

The next weakness is no longer the absence of a distribution preview.
It is the lack of a clearer **operator apply seam** explaining when a staged repair is merely informative versus when the operator should actually commit it into the runtime workshop flow.
