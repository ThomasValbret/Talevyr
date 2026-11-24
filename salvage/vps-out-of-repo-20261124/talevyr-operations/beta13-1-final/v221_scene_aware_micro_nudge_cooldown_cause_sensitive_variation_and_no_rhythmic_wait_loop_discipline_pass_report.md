# v221 — scene-aware micro-nudge cooldown, cause-sensitive variation, and no-rhythmic-wait-loop discipline pass report

## Summary

This micro-pass refines the **rhythm** of continuity micro-nudges after long waits.

The branch already knew:

- when waiting becomes visible,
- when a bounded continuity nudge might be thinkable,
- and how to keep that nudge short and diegetic.

What it still lacked was a truthful way to keep the same scene from producing a small repeating wait pulse.

This pass adds a bounded scene-aware cooldown layer and a small cause-sensitive variation seam, while keeping the shell light.

## What changed

### 1. New helper: `micro_nudge_cooldown_truth.py`

Added a dedicated helper for scene-aware cooldown truth.

It introduces these bounded states:

- `none`
- `fresh_scene_ready`
- `varied_cause_ready`
- `withheld_scene_cooldown`
- `withheld_rhythmic_loop_guard`

### 2. Catalog and runtime bundles now expose cooldown truth

The branch now exposes:

- `microNudgeCooldownTruthStates`
- `microNudgeCooldownTruthConfig`
- `microNudgeCooldownTruth`

in the catalog and runtime/regie/assist bundles.

### 3. Play and table shells now keep a tiny per-scene nudge history

The shells now remember a few recent micro-nudges with:

- `sceneSignature`
- `causeKey`
- `line`
- `at`

This history is used only to suppress rapid repetition.

### 4. Cause-sensitive line variation is now bounded

The shells can vary the line according to a very small set of hold causes, including:

- `gm_prep_hold`
- `roll_resolution_hold`
- `delayed_reaction_hold`
- `scene_transition_hold`
- `long_wait_hold`

### 5. Rhythmic wait-loop suppression is stronger than flavor

If too many micro-nudges would appear inside the same short scene window, the next one is withheld.

The branch then falls back to the ordinary wait surface instead of trying to “keep things alive” artificially.

## Files changed

- `branch_demo/micro_nudge_cooldown_truth.py`
- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/table.js`
- `tests/test_v221_scene_aware_micro_nudge_cooldown_cause_sensitive_variation_and_no_rhythmic_wait_loop_discipline.py`
- `docs/jdr_scene_aware_micro_nudge_cooldown_cause_sensitive_variation_and_no_rhythmic_wait_loop_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_lab_notebook.md`
- `v221_scene_aware_micro_nudge_cooldown_cause_sensitive_variation_and_no_rhythmic_wait_loop_discipline_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/micro_nudge_cooldown_truth.py branch_demo/content.py branch_demo/engine.py tests/test_v221_scene_aware_micro_nudge_cooldown_cause_sensitive_variation_and_no_rhythmic_wait_loop_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v221_scene_aware_micro_nudge_cooldown_cause_sensitive_variation_and_no_rhythmic_wait_loop_discipline.py`
  - result: `3 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v220_micro_nudge_shape_discipline_diegetic_brevity_and_anti_repetition_guard.py tests/test_v219_bounded_continuity_nudge_eligibility_after_long_wait_turn_ownership_preservation_and_no_fake_turn_advance_discipline.py tests/test_v218_bounded_turn_wait_state_truth_soft_stall_detection_and_fiction_compatible_continuity_pacing.py tests/test_v129_ai_routing_and_actor_rag.py`
  - result: `12 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py`
  - result: `5 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v145_paper_first_player_portal.py tests/test_v146_player_portal_live_mirror.py tests/test_v147_player_portal_transcript_clarity.py tests/test_v148_player_portal_table_preset.py tests/test_v209_play_shell_layout_discipline.py tests/test_v153_physical_resolution_and_play_table_handoff.py`
  - result: `22 passed`

## Honest note

This pass does not introduce scene memory in the dramatic sense.
It only adds a tiny shell-local cooldown/history seam so repeated waits do not create a visible rhythmic pulse.

## Next weakness

The next weakness is no longer the immediate repetition of micro-nudges.
It is the lack of a **cross-surface synchronization rule** for these nudges, so `/play` and `/table` can still be locally disciplined without yet sharing a stronger common wait texture policy.
