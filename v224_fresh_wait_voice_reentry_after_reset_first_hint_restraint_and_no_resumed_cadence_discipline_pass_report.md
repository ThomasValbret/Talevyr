# v224 — fresh wait-voice reentry after reset, first-hint restraint, and no-resumed-cadence discipline pass report

## Summary

This pass refines the subtle moment after a shared wait-texture reset.

The branch already knew how to:

- reset the old wait voice on a real boundary,
- and prevent carryover from contaminating the next scene.

What it still lacked was a rule for **how the new wait voice re-enters**.

This pass adds a bounded reentry discipline so the new scene does not immediately sound like the old cadence resumed.

## What changed

- Added `branch_demo/wait_voice_reentry_truth.py`
- Added catalog/runtime truth exposure for `waitVoiceReentryTruth`
- Added tiny local reset markers in `/play` and `/table`
- Applied first-hint restraint after reset
- Applied a short guard against reusing the same hint owner too quickly

## Validation

Passed:

- `python -m py_compile branch_demo/wait_voice_reentry_truth.py branch_demo/content.py branch_demo/engine.py tests/test_v224_fresh_wait_voice_reentry_after_reset_first_hint_restraint_and_no_resumed_cadence_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- targeted pytest for v224

## Honest note

This is intentionally a very small discipline pass.
It does not try to solve all timing texture questions.
It only stops the most obvious “old cadence resumed” feeling after reset.
