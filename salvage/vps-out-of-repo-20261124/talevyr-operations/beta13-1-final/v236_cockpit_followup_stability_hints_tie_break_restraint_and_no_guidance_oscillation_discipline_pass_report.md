# v236 — cockpit followup stability hints, tie-break restraint, and no-guidance-oscillation discipline pass report

## Summary

This pass adds a bounded **follow-up stability** layer to the MJ cockpit.

The cockpit already knew:

- the staged → commit → reread seam,
- which detail block to open first,
- and a short reason for that choice.

What it did not yet say was whether that first follow-up target was:

- clearly stable,
- or merely a restrained tie-break.

This pass adds that hint without creating a new cockpit panel.

## What changed

### 1. New cockpit follow-up stability helper

Added:

- `branch_demo/cockpit_followup_stability_truth.py`

This helper computes a compact truth layer with:

- `followupStabilityDiscipline`
- `followupStabilityRows`
- `followupStabilityCount`
- `hasFollowupStabilityGuidance`

### 2. Engine wiring

Updated:

- `branch_demo/engine.py`

The operator cockpit now carries the new stability layer and summary counters.

### 3. Existing follow-up surface renders the new hint

Updated:

- `branch_demo_static/play-assets/play.js`

The existing cockpit follow-up rendering now shows a short “Follow-up stability” line when available.
It does not create a new panel or section.

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_followup_stability_truth.py branch_demo/engine.py tests/test_v236_cockpit_followup_stability_hints_tie_break_restraint_and_no_guidance_oscillation_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v236_cockpit_followup_stability_hints_tie_break_restraint_and_no_guidance_oscillation_discipline.py`
  - result: `3 passed, 1 warning`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py tests/test_v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline.py`
  - result: `14 passed, 1 warning`

## Honest note

This pass does not prove that the first target will remain stable after future runtime truth changes.
It only adds a bounded hint based on the current cockpit state.

## Next weakness

The next weakness is no longer “why this block?” or “is this follow-up stable?”
It is how to keep the follow-up guidance **compact and ordered** when several cockpit micro-layers coexist, without growing a larger meta-panel.
