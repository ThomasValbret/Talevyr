# v220 — micro-nudge shape discipline, diegetic brevity, and anti-repetition guard pass report

## Summary

This pass refines the **shape** of the continuity nudge introduced by v219.

The branch already knew when a very light continuity nudge could become eligible after a long wait.
What it lacked was a truthful way to keep that nudge:

- very short,
- diegetic,
- and non-repetitive.

## What changed

### 1. New bounded helper

Added:

- `branch_demo/micro_nudge_shape_truth.py`

This helper exposes a separate bounded truth layer for micro-nudge **shape**, not for nudge eligibility.

### 2. The branch now distinguishes four shape states

- `none`
- `keep_wait_surface_only`
- `one_breath_diegetic_nudge`
- `withheld_repeat_guard`

### 3. The shell now prefers one short diegetic line

When a nudge is eligible, the shell may emit one very short line such as:

- `La scène retient son souffle.`
- `Quelque chose reste en suspens.`

If the same line would repeat too soon, the branch withholds it instead of looping a filler phrase.

### 4. Catalog/runtime truth now includes the new layer

The pass surfaces `microNudgeShapeTruth` through:

- play catalog
- GM regie bundle
- GM assist bundle
- runtime telemetry legend

## Files changed

- `branch_demo/micro_nudge_shape_truth.py`
- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/table.js`
- `tests/test_v220_micro_nudge_shape_discipline_diegetic_brevity_and_anti_repetition_guard.py`
- `docs/jdr_bounded_micro_nudge_shape_discipline_diegetic_brevity_and_anti_repetition_guard_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_lab_notebook.md`
- `v220_micro_nudge_shape_discipline_diegetic_brevity_and_anti_repetition_guard_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/micro_nudge_shape_truth.py branch_demo/content.py branch_demo/engine.py tests/test_v220_micro_nudge_shape_discipline_diegetic_brevity_and_anti_repetition_guard.py`
- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v220_micro_nudge_shape_discipline_diegetic_brevity_and_anti_repetition_guard.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v220_micro_nudge_shape_discipline_diegetic_brevity_and_anti_repetition_guard.py tests/test_v219_bounded_continuity_nudge_eligibility_after_long_wait_turn_ownership_preservation_and_no_fake_turn_advance_discipline.py tests/test_v218_bounded_turn_wait_state_truth_soft_stall_detection_and_fiction_compatible_continuity_pacing.py tests/test_v217_reachable_endpoint_model_truth_role_bearing_slot_confidence_and_no_fake_load_telemetry.py tests/test_v129_ai_routing_and_actor_rag.py`
  - result: `16 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v145_paper_first_player_portal.py tests/test_v146_player_portal_live_mirror.py tests/test_v147_player_portal_transcript_clarity.py tests/test_v148_player_portal_table_preset.py tests/test_v209_play_shell_layout_discipline.py tests/test_v153_physical_resolution_and_play_table_handoff.py`
  - result: `27 passed`

## Honest note

This pass does not make the branch “better at waiting” by inventing progress telemetry or hidden pacing automation.
It only improves the **shape** of the already-bounded continuity nudge.

## Next weakness

The next weakness is no longer the shape of the micro-nudge itself.
It is the **cooldown across changing wait causes**: when different long waits happen close together, the branch still uses a simple local repetition guard rather than a richer scene-aware recurrence policy.
