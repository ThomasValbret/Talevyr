# v188 — successor-line normalization, protection decay, and clean merge pass report

## Summary

This pass makes hidden GM regie more precise once a successor line has already stabilized.

v187 already let the runtime decide whether a fresh successor was:

- fragile,
- in first uptake,
- stable,
- or at oscillation risk.

The remaining weakness was that a stable successor could still remain treated indefinitely as a special fresh successor.

v188 adds the missing normalization discipline:

- keep successor-specific protection only as long as it is still useful,
- let that protection decay cleanly,
- merge the successor into the ordinary current line once that special handling is spent,
- and refuse to reopen fresh-successor handling without a real new break or contradiction.

## Anti-loop design note

This pass was explicitly constrained to avoid looping back over already stabilized balance questions.

### Modified in v188

- `interventionSuccessorNormalization`
- `interventionPolicy`
- `mjOutputContract`
- hidden GM prep prompt wording
- `gmSystemPromptKit.successorLineNormalizationRules`
- regie memory summaries and `/gm-regie` successor-normalization digest exposure
- `generation_manifest.py`
- dedicated v188 tests and dedicated documentation

### Deliberately left intact in v188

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

Those layers are still consumed exactly as inputs.
They were not rebalanced in this pass.

## What changed

### 1. Explicit successor-normalization surface

`gmPrepRuntime` now exposes `interventionSuccessorNormalization`.

This compact surface separates:

- a successor still specially protected,
- a successor whose protection is decaying,
- and a successor already normalized into the current line.

It carries fields such as:

- `successorNormalizationState`
- `successorNormalizationReason`
- `successorNormalizationDirective`
- `specialSuccessorProtectionActive`
- `successorProtectionDecaying`
- `mergeSuccessorIntoCurrentLine`
- `clearSuccessorSpecialHandling`
- `doNotReopenSuccessorProtection`
- `successorNowNormalized`

### 2. Real distinction between stabilization and normalization

The runtime now treats separately:

- whether the successor is stable enough,
- and whether its special handling should still exist.

### 3. Clean protection decay discipline

v188 introduces an explicit intermediate case:

- not fully protected forever,
- not instantly merged,
- but **protection decaying**.

This keeps the transition from fresh successor to ordinary current line smooth and inspectable.

### 4. Clean merge into the current line

Once normalization is complete, the runtime can now say:

- merge the successor into the ordinary current line,
- clear fresh-successor handling,
- and do not reopen that special handling for free.

### 5. Policy enriched by normalization

`gmPrepRuntime.interventionPolicy` now materially reuses `interventionSuccessorNormalization`.

### 6. MJ output contract enriched by normalization

`gmPrepRuntime.mjOutputContract` now reflects normalization through cues such as:

- keep successor-specific protection active for one more beat,
- let successor protection decay without reopening the same question,
- treat the successor as the current line without special label,
- clear fresh-successor handling once normalized,
- do not reopen successor protection without a real new break.

### 7. Contract visibility fix

During implementation, v188 revealed a practical issue rather than a conceptual one:
normalization-specific contract cues were being appended too late and were cut off by the final contract truncation.

The fix was local and bounded:

- prioritize normalization-specific contract markers inside `mustPreserve`,
- without changing the upstream balance layers.

### 8. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `successorLineNormalizationRules`

and the hidden prep prompt now explicitly mentions:

- successor normalization,
- protection decay,
- and clean merge into the current line.

### 9. Medium-term regie reuse

`gmRegieMemory` now stores compact successor-normalization summaries.

## Documentation added / updated

Added:

- `docs/jdr_gm_successor_line_normalization_protection_decay_and_clean_merge_guide.md`

Updated:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_lab_notebook.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v188_gm_successor_line_normalization_protection_decay_and_clean_merge.py`
- `docs/jdr_gm_successor_line_normalization_protection_decay_and_clean_merge_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_lab_notebook.md`
- `v188_successor_line_normalization_protection_decay_and_clean_merge_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v188 + neighboring GM-regie tests

Passed:

- `tests/test_v188_gm_successor_line_normalization_protection_decay_and_clean_merge.py`
- `tests/test_v187_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard.py`
- `tests/test_v186_gm_successor_line_birth_inheritance_and_minimal_succession_guard.py`
- `tests/test_v185_gm_primary_line_lifecycle_spend_retirement_and_successor_gate.py`
- `tests/test_v184_gm_line_arbitration_primary_line_and_dormant_guard.py`
- `tests/test_v183_gm_targeted_reentry_support_shape_and_non_mixing_guard.py`
- `tests/test_v182_gm_intervention_uptake_closure_and_release_discipline.py`
- `tests/test_v181_gm_intervention_effect_persistence_active_nudge_and_decay_discipline.py`
- `tests/test_v180_gm_posture_continuity_hysteresis_and_scene_transition_discipline.py`
- `tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py`
- `tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py`
- `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
- `tests/test_v176_gm_open_objectives_and_net_yield.py`
- `tests/test_v175_gm_useful_information_delta_and_support_fronts.py`
- `tests/test_v174_gm_multifront_continuity_and_soft_output.py`

Result:

- `59 passed`

## Honest note

This pass still refuses to become a scheduler of line merges.

What it adds is smaller and more useful:

- a bounded normalization surface,
- a clean distinction between stabilization and normalization,
- a real protection-decay case,
- a clean merge case,
- an anti-reopening guard,
- and explicit documentation of the points modified versus the balance layers left untouched.

That is enough to normalize successor lines without inflating the architecture or looping back over already stabilized structural questions.
