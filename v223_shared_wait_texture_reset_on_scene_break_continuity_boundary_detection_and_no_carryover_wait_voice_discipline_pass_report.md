# v223 — shared wait-texture reset on scene break, continuity boundary detection, and no-carryover-wait-voice discipline pass report

## Summary

This pass adds a bounded shared reset layer for the cross-surface wait texture.

The branch already had:

- bounded turn wait truth,
- continuity-nudge eligibility,
- micro-nudge shape and cooldown,
- and a shared wait-texture policy across `/play` and `/table`.

What was missing was the moment where that shared wait voice should stop carrying over.

## What changed

- added `branch_demo/wait_texture_reset_truth.py`
- exposed `waitTextureResetTruth` through backend manifests
- kept `/play` and `/table` aligned on reset semantics
- blocked carryover of an old wait voice across a real scene break
- allowed a lighter continuity-boundary dissolution without a broad purge

## Validation

- `python -m py_compile branch_demo/wait_texture_reset_truth.py branch_demo/content.py branch_demo/engine.py tests/test_v223_shared_wait_texture_reset_on_scene_break_continuity_boundary_detection_and_no_carryover_wait_voice_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v223_shared_wait_texture_reset_on_scene_break_continuity_boundary_detection_and_no_carryover_wait_voice_discipline.py`

## Honest note

This pass stays intentionally small.
It does not attempt to model all scene transitions.
It only provides a bounded truth about when the prior wait voice must stop speaking.
