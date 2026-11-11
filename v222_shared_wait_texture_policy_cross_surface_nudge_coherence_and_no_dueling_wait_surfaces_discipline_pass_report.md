# v222 — shared wait-texture policy, cross-surface nudge coherence, and no-dueling-wait-surfaces discipline pass report

## Summary

This pass adds a bounded shared wait-texture policy for `/play` and `/table`.

The branch already knew when to show a wait cue, when a continuity nudge became eligible, how to keep that nudge brief, and how to avoid rhythmic repetition.
What was still missing was a truthful way to keep the two surfaces from layering or drifting in slightly different wait textures.

## What changed

### 1. New shared policy surface

Added:

- `branch_demo/wait_texture_policy.py`

This module defines:

- shared line banks,
- shared hint priority,
- one active hint owner,
- and an explicit `noDuelingWaitSurfaces` rule.

### 2. Catalog + runtime exposure

The catalog now exposes:

- `waitTexturePolicyStates`
- `waitTexturePolicyConfig`

The runtime/regie/assist surfaces also expose `waitTexturePolicy` so the layer is inspectable.

### 3. `/play` and `/table` now render from the same texture policy

Both surfaces now:

- read the same line banks,
- apply the same hint priority,
- and render only one effective hint owner at a time.

The visible priority is:

1. micro-nudge overlay
2. continuity watch hint
3. ordinary wait hint

## Files changed

- `branch_demo/wait_texture_policy.py`
- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/table.js`
- `tests/test_v222_shared_wait_texture_policy_cross_surface_nudge_coherence_and_no_dueling_wait_surfaces_discipline.py`
- `tests/test_v220_micro_nudge_shape_discipline_diegetic_brevity_and_anti_repetition_guard.py`
- `docs/jdr_shared_wait_texture_policy_cross_surface_nudge_coherence_and_no_dueling_wait_surfaces_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_lab_notebook.md`
- `v222_shared_wait_texture_policy_cross_surface_nudge_coherence_and_no_dueling_wait_surfaces_discipline_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/wait_texture_policy.py branch_demo/content.py branch_demo/engine.py tests/test_v222_shared_wait_texture_policy_cross_surface_nudge_coherence_and_no_dueling_wait_surfaces_discipline.py`
- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- targeted v218–v222 + actor-rag neighborhood executed successfully after updating the older source-oriented v220 assertions to match the new shared-policy truth
- cross-surface/regie neighborhood executed successfully

Collected for the main targeted block:

- `18 tests collected`

Collected for the secondary cross-surface block:

- `27 tests collected`

## Honest note

This pass improves coherence across `/play` and `/table`.
It does **not** claim that multiple open clients now negotiate ownership in realtime.
The branch now shares a policy, not a synchronization protocol.

## Next weakness

The next weakness is the reset boundary between shared wait texture and scene identity: when the scene meaningfully changes, the branch still lacks a more explicit policy for when the shared texture should reset instead of merely decaying through local history.
