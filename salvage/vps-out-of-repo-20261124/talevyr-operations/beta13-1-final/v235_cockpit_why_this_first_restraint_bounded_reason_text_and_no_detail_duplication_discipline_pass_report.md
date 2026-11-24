# v235 — cockpit why-this-first restraint, bounded reason text, and no-detail-duplication discipline pass report

## Summary

This pass refines the cockpit follow-up seam after v234.

The cockpit could already:

- compress the staged → commit → reread seam,
- point to the first detailed block to open,
- and keep that guidance out of the table.

What remained awkward was the wording itself.
Some of the follow-up wording risked repeating the same idea twice:

- once in the “open this first” sentence,
- and again in a longer explanation.

This pass adds a restrained `whyThisFirst` layer so the cockpit can say **why this first** without duplicating the detailed block content.

## What changed

### 1. New helper: `cockpit_why_this_first_truth.py`

Added a bounded helper that derives short reason text from existing detail-opening guidance.

It does not generate a new workflow.
It only compresses the reason into a short cockpit-only explanation.

### 2. Engine now exposes `whyThisFirst` inside `operatorCockpit`

`operatorCockpit` now carries:

- `whyThisFirstDiscipline`
- `whyThisFirstRows`
- `operatorSummary.whyThisFirstCount`
- `operatorSummary.hasWhyThisFirstGuidance`

### 3. Follow-up rendering is less duplicative

The cockpit follow-up block now prefers:

- `Open X first.`
- `Why first: ...`
- the bounded cockpit reminder.

This reduces sentence duplication while keeping the same follow-up truth.

## Files changed

- `branch_demo/cockpit_why_this_first_truth.py`
- `branch_demo/engine.py`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline.py`
- `docs/jdr_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_lab_notebook.md`
- `v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/cockpit_why_this_first_truth.py branch_demo/engine.py tests/test_v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline.py`
  - result: `3 passed, 1 warning`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py`
  - result: `11 passed, 1 warning`

## Honest note

This pass does not create a new cockpit section.
That is intentional.

The point of the pass is to make the existing follow-up guidance **less duplicative**, not to add more visible cockpit surface.

## Next weakness

The next weakness is not “what block first?” anymore.
It is the stability of that answer when several bounded reasons compete and small snapshot differences risk making the cockpit oscillate between equally valid follow-up reasons.
