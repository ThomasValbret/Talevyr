# v218 — bounded turn wait-state truth, soft stall detection, and fiction-compatible continuity pacing pass report

## Summary

This pass adds a bounded waiting-truth layer for live play.

The branch already had:

- role fault containment,
- slot readiness truth,
- bounded reachability truth,
- model-truth discipline,
- and generic waiting language.

What it still lacked was a truthful distinction between:

- a tiny delay that should stay invisible,
- a real but healthy wait,
- and a longer wait that deserves a soft stall signal.

The pass keeps a light hand.
It does not turn the play surface into a progress console.

## What changed

### 1. New wait-truth helper

Added:

- `branch_demo/turn_wait_truth.py`

This module defines:

- bounded wait states,
- thresholds,
- manifest helpers,
- and a small soft-stall interpretation.

### 2. Catalog/runtime truth now exposes the wait-state discipline

Updated:

- `branch_demo/content.py`
- `branch_demo/engine.py`

The catalog and regie/runtime bundle now expose a `turnWaitTruth` manifest.

### 3. `/play` and `/table` waiting behavior is now staged but still light

Updated:

- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`

The shell now distinguishes:

- invisible grace window,
- perceptible wait,
- sustained wait,
- soft stall watch.

### 4. Waiting truth remains non-technical on the play surface

The waiting banners still refuse:

- progress bars,
- percentages,
- ETAs,
- named providers,
- and fake model-loading telemetry.

## Files changed

- `branch_demo/turn_wait_truth.py`
- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v218_bounded_turn_wait_state_truth_soft_stall_detection_and_fiction_compatible_continuity_pacing.py`
- `docs/jdr_bounded_turn_wait_state_truth_soft_stall_detection_and_fiction_compatible_continuity_pacing_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_player_portal_live_mirror_guide.md`
- `docs/jdr_lab_notebook.md`
- `v218_bounded_turn_wait_state_truth_soft_stall_detection_and_fiction_compatible_continuity_pacing_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/turn_wait_truth.py branch_demo/content.py branch_demo/engine.py tests/test_v218_bounded_turn_wait_state_truth_soft_stall_detection_and_fiction_compatible_continuity_pacing.py`
- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v218_bounded_turn_wait_state_truth_soft_stall_detection_and_fiction_compatible_continuity_pacing.py tests/test_v217_reachable_endpoint_model_truth_role_bearing_slot_confidence_and_no_fake_load_telemetry.py tests/test_v216_bounded_slot_reachability_probe_launch_runtime_distinction_and_no_monitoring_console_truth.py tests/test_v215_slot_readiness_truth_warm_cold_ambiguity_and_live_fallback_guidance.py tests/test_v214_runtime_fault_containment_role_fallback_ladders_output_validation_and_no_hard_stop_play_continuity.py tests/test_v129_ai_routing_and_actor_rag.py`
  - result: `24 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v145_paper_first_player_portal.py tests/test_v146_player_portal_live_mirror.py tests/test_v147_player_portal_transcript_clarity.py tests/test_v148_player_portal_table_preset.py tests/test_v209_play_shell_layout_discipline.py tests/test_v153_physical_resolution_and_play_table_handoff.py`
  - result: `27 passed`

## Honest note

This pass still does **not** prove a true backend stall.
It interprets visible front-end delay in a bounded and lightweight way.

That is intentional.
The branch should acknowledge waiting without inventing fake telemetry.

## Next weakness

The next weakness is not raw waiting visibility anymore.
It is the lack of a bounded distinction between:

- a wait that still belongs to the current turn,
- and a delay long enough that the shell may need a very small continuity-preserving nudge without pretending the turn itself has advanced.
