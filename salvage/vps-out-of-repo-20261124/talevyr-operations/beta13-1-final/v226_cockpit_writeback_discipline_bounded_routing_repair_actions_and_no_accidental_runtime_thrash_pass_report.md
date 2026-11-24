# v226 — cockpit write-back discipline, bounded routing repair actions, and no-accidental-runtime-thrash pass report

## Summary

This pass tightens the seam between cockpit inspection and routing correction.

After v225, the operator could read a much better synthesis of AI distribution, but there was still no bounded operator path from **seeing** fragility to **staging** a repair.

This pass adds that path while keeping the branch truthful and bounded:

- cockpit repair actions are now exposed,
- they are staged only,
- they do not mutate live runtime state automatically,
- and they remain limited to small routing repairs.

## What changed

### 1. New cockpit write-back truth helper

Added:

- `branch_demo/cockpit_writeback_truth.py`

This module computes:

- staged-only write-back discipline,
- bounded repair actions,
- and a small operator summary of whether a bounded repair path exists.

### 2. Operator cockpit now includes repair actions

`operatorCockpit` now carries:

- `writebackDiscipline`
- `repairActions`
- `operatorSummary.repairActionCount`
- `operatorSummary.hasBoundedRepairPath`

### 3. Cockpit actions are surfaced in the shell

The `/play` MJ/operator surfaces now render:

- director-side cockpit repair actions,
- regie-side cockpit repair actions,
- and staged write-back notes clarifying that nothing live changed yet.

### 4. Staging is explicit and bounded

Applying a cockpit repair action:

- updates the current workshop/regie controls,
- does not auto-save,
- does not auto-switch active roles,
- does not mutate warm-role policy,
- and does not rewrite provider pools.

## Files changed

- `branch_demo/cockpit_writeback_truth.py`
- `branch_demo/engine.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash.py`
- `docs/jdr_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_lab_notebook.md`
- `v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_writeback_truth.py branch_demo/content.py branch_demo/engine.py tests/test_v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v215_slot_readiness_truth_warm_cold_ambiguity_and_live_fallback_guidance.py tests/test_v216_bounded_slot_reachability_probe_launch_runtime_distinction_and_no_monitoring_console_truth.py tests/test_v217_reachable_endpoint_model_truth_role_bearing_slot_confidence_and_no_fake_load_telemetry.py`
  - result: `17 passed`

## Regressions encountered and corrections

- first regression: the initial write-back helper was too strict and refused to propose any repair unless an alternate slot was already strongly usable live; corrected by allowing bounded staged repairs toward a merely configured/idle alternate slot when no better alternate existed
- second regression: the new test initially imported `branch_demo` before inserting the repo root into `sys.path`; corrected in the test file itself

## Honest note

This pass does not make the cockpit a live routing control plane.

It adds a bounded staging seam for small routing repairs and keeps the final live mutation behind the existing explicit apply action.

## Next weakness

The next structural weakness is no longer "can the operator stage a repair?"
It is the lack of a stronger **write-back preview truth** telling the operator exactly which warnings the staged repair is expected to reduce before they click apply.
