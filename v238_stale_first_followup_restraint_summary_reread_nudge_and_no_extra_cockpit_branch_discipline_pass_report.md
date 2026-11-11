# v238 — stale-first followup restraint, summary-reread nudge, and no-extra-cockpit-branch discipline pass report

## Summary

This pass adds a very small restraint layer to the MJ cockpit.

When the cockpit snapshot is already aging, stale, or missing a trustworthy timestamp, the followup guidance can now nudge the operator to reread the current summary first before opening deeper detail.

The pass stays bounded:

- no new cockpit panel,
- no automatic verification,
- no extra branch in the operator workflow,
- and no change to the table surfaces.

## What changed

### 1. New helper

Added:

- `branch_demo/cockpit_stale_first_followup_truth.py`

This helper derives a compact `staleFirstFollowup` layer from:

- the current detail-opening guidance,
- and the current stale-truth visibility.

### 2. Engine integration

The operator cockpit now exposes:

- `staleFirstFollowupDiscipline`
- `staleFirstFollowupRows`
- `operatorSummary.staleFirstFollowupCount`
- `operatorSummary.hasStaleFirstFollowupGuidance`

### 3. Cockpit rendering

The existing followup surface may now show a hint such as:

- reread the current operator summary first,
- then open the already targeted detail block.

The pass keeps the targeted detail block unchanged.

## Files changed

- `branch_demo/cockpit_stale_first_followup_truth.py`
- `branch_demo/engine.py`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v238_stale_first_followup_restraint_summary_reread_nudge_and_no_extra_cockpit_branch_discipline.py`
- `docs/jdr_stale_first_followup_restraint_summary_reread_nudge_and_no_extra_cockpit_branch_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_lab_notebook.md`
- `v238_stale_first_followup_restraint_summary_reread_nudge_and_no_extra_cockpit_branch_discipline_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_stale_first_followup_truth.py branch_demo/engine.py tests/test_v238_stale_first_followup_restraint_summary_reread_nudge_and_no_extra_cockpit_branch_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v238_stale_first_followup_restraint_summary_reread_nudge_and_no_extra_cockpit_branch_discipline.py`
  - result: `3 passed, 1 warning`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py tests/test_v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline.py tests/test_v236_cockpit_followup_stability_hints_tie_break_restraint_and_no_guidance_oscillation_discipline.py tests/test_v237_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline.py`
  - result: `20 passed, 1 warning`

## Honest note

This pass does not verify runtime.
It only adds a bounded stale-first restraint in the cockpit followup path.

## Next weakness

The next weakness is not a missing panel.
It is whether the cockpit now carries too many small guidance layers that could eventually deserve consolidation or stopping criteria.
