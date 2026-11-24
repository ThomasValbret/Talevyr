# v237 — cockpit stale-truth visibility, snapshot age hints, and no-fake-freshness discipline pass report

## Summary

This pass adds a bounded stale-truth visibility layer to the MJ/operator cockpit.

The cockpit can now expose whether the currently visible operator snapshot is:

- recent,
- aging,
- possibly stale,
- or missing a timestamp entirely.

This remains cockpit-only and explicitly avoids fake freshness claims.

## What changed

### 1. New helper

Added:

- `branch_demo/cockpit_stale_truth_visibility.py`

This helper builds a compact `staleTruth` layer with bounded age hints.

### 2. Operator cockpit now carries snapshot age truth

`operatorCockpit` now includes:

- `snapshotBuiltAt`
- `staleTruthDiscipline`
- `staleTruthRows`
- `operatorSummary.staleTruthCount`
- `operatorSummary.hasStaleTruthVisibility`

### 3. Explicit cockpit commit acknowledgements now carry `committedAt`

The explicit commit event recorded in `lastDirectorRuntimeCommitAck` now stores `committedAt`.

This is used only as bounded age truth, not as a success signal.

### 4. Play-shell operator summary shows a bounded snapshot-age hint

The cockpit summary now shows a `Snapshot age:` line when stale-truth visibility is available.

It does not appear in `/table`.

## Files changed

- `branch_demo/cockpit_stale_truth_visibility.py`
- `branch_demo/engine.py`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v237_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline.py`
- `docs/jdr_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_lab_notebook.md`
- `v237_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_stale_truth_visibility.py branch_demo/engine.py tests/test_v237_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v237_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline.py`
  - result: `3 passed, 1 warning`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py tests/test_v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline.py tests/test_v236_cockpit_followup_stability_hints_tie_break_restraint_and_no_guidance_oscillation_discipline.py`
  - result: `17 passed, 1 warning`

## Honest note

This pass does not try to compute live runtime freshness.

It only tells the operator whether the currently visible cockpit snapshot is recent, aging, stale, or missing timestamp support.

## Next weakness

The next useful weakness is no longer just visibility of snapshot age.
It is deciding when the cockpit should surface a bounded stale-truth follow-up such as “reopen summary first” without adding another noisy operator branch.
