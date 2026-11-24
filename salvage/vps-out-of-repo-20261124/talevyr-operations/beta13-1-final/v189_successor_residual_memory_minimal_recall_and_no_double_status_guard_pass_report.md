# v189 — successor residual memory, minimal recall, and no-double-status guard pass report

## Summary

This pass makes hidden GM regie more precise after a successor line was already normalized and cleanly merged into the current line.

v188 already let the runtime decide whether a stabilized successor was:

- still specially protected,
- in protection decay,
- or already normalized into the current line.

The remaining weakness was that, once cleanly merged, the system still lacked an explicit rule for what minimal trace of that merged origin should remain recallable.

v189 adds that missing residual-memory discipline:

- keep at most a tiny merged-origin trace after normalization,
- allow brief recall only if the current line really wobbles,
- clear that trace on scene break,
- and explicitly forbid turning that memory cue into a second live successor status.

## Anti-loop design note

This pass was explicitly constrained to avoid looping back over already stabilized balance questions.

### Modified in v189

- `interventionSuccessorResidualMemory`
- `interventionPolicy`
- `mjOutputContract`
- hidden GM prep prompt wording
- `gmSystemPromptKit.successorResidualMemoryRules`
- regie memory summaries and `/gm-regie` residual-memory digest exposure
- `generation_manifest.py`
- dedicated v189 tests and dedicated documentation

### Deliberately left intact in v189

- scene posture
- transition discipline
- posture continuity / hysteresis
- intervention effect persistence
- intervention uptake / closure
- targeted re-entry support shape
- line arbitration
- primary-line lifecycle
- successor birth
- successor stabilization
- successor normalization

Those layers are still consumed exactly as inputs.
They were not rebalanced in this pass.

## What changed

### 1. Explicit successor-residual-memory surface

`gmPrepRuntime` now exposes `interventionSuccessorResidualMemory`.

This compact surface separates:

- no post-merge residual trace,
- a silent minimal trace,
- a recall-if-needed state,
- and a clean scene-reset of that trace.

It carries fields such as:

- `successorResidualState`
- `successorResidualReason`
- `successorResidualDirective`
- `mergedOriginCue`
- `keepMergedOriginCue`
- `recallMergedOriginOnlyIfNeeded`
- `residualTraceIsNotSpecialHandling`
- `doNotCreateDoubleStatus`
- `doNotReinflateMergedSuccessor`
- `residualTraceAvailable`

### 2. Real distinction between residual trace and live status

The runtime now treats separately:

- what remains minimally recallable after a clean merge,
- and what is still a specially active line.

### 3. Silent minimal trace as its own operational case

v189 adds a clean post-merge memory case:

- not no memory at all,
- not a reopened protected successor,
- but a bounded **minimal_trace**.

### 4. Recall-if-needed as a bounded exception

When the current merged line is contradicted or relayed in a misdirected way, the runtime may now allow:

- `recall_if_needed`

But even here, the recall stays compact and memory-based.
It does **not** reopen successor-special handling.

### 5. Clean scene-reset handling

A real scene break can now clear the post-merge residual trace explicitly via:

- `fresh_scene_reset`

### 6. Policy enriched by residual memory

`gmPrepRuntime.interventionPolicy` now materially reuses `interventionSuccessorResidualMemory`.

### 7. MJ output contract enriched by residual memory

`gmPrepRuntime.mjOutputContract` now reflects residual memory through cues such as:

- keep only a silent minimal trace of the merged origin,
- recall the merged origin only if the current line really needs it,
- treat the residual cue as memory rather than special handling,
- forbid carrying current-line handling and successor-special handling in parallel,
- forbid re-inflating a merged successor from memory alone.

### 8. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `successorResidualMemoryRules`

and the hidden prep prompt now explicitly mentions:

- minimal residual merged-origin memory,
- recall only if needed,
- and the no-double-status guard.

### 9. Medium-term regie reuse

`gmRegieMemory` now stores compact residual-memory summaries after clean successor merge.

## Documentation added / updated

Added:

- `docs/jdr_gm_successor_residual_memory_minimal_recall_and_no_double_status_guard_guide.md`

Updated:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_lab_notebook.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v189_gm_successor_residual_memory_minimal_recall_and_no_double_status_guard.py`
- `docs/jdr_gm_successor_residual_memory_minimal_recall_and_no_double_status_guard_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_lab_notebook.md`
- `v189_successor_residual_memory_minimal_recall_and_no_double_status_guard_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v189 + neighboring GM-regie tests

Passed in three explicit validation blocks:

1. `tests/test_v189_gm_successor_residual_memory_minimal_recall_and_no_double_status_guard.py`
2. `tests/test_v188_gm_successor_line_normalization_protection_decay_and_clean_merge.py`
3. `tests/test_v187_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard.py`
4. `tests/test_v186_gm_successor_line_birth_inheritance_and_minimal_succession_guard.py`

Result:

- `14 passed`

Then:

5. `tests/test_v185_gm_primary_line_lifecycle_spend_retirement_and_successor_gate.py`
6. `tests/test_v184_gm_line_arbitration_primary_line_and_dormant_guard.py`
7. `tests/test_v183_gm_targeted_reentry_support_shape_and_non_mixing_guard.py`
8. `tests/test_v182_gm_intervention_uptake_closure_and_release_discipline.py`
9. `tests/test_v181_gm_intervention_effect_persistence_active_nudge_and_decay_discipline.py`

Result:

- `19 passed`

Then:

10. `tests/test_v180_gm_posture_continuity_hysteresis_and_scene_transition_discipline.py`
11. `tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py`
12. `tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py`
13. `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
14. `tests/test_v176_gm_open_objectives_and_net_yield.py`
15. `tests/test_v175_gm_useful_information_delta_and_support_fronts.py`
16. `tests/test_v174_gm_multifront_continuity_and_soft_output.py`

Result:

- `29 passed`

Total across the three blocks:

- `62 passed`

## Honest note

This pass still refuses to create a post-merge scheduler or a second hidden life for successor lines.

What it adds is smaller and more useful:

- a bounded residual-memory surface,
- a clean distinction between merged-origin trace and live special status,
- a silent minimal-trace case,
- a recall-if-needed case,
- a clean scene-reset case,
- and an explicit no-double-status guard.

That is enough to keep merged-origin memory available when useful, without inflating the architecture or reopening already stabilized structural balance questions.
