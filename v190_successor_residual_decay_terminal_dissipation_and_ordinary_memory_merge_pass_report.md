# v190 — successor residual decay, terminal dissipation, and ordinary-memory merge pass report

## Summary

This pass adds the final missing step after v189.

v189 already made hidden GM regie capable of keeping only a **minimal residual memory** of a merged successor line, and of recalling that origin only if the current line briefly wobbled.

The remaining weakness was that this residual trace still had no explicit **terminal dissipation discipline**.
The runtime could keep a merged-origin cue around, but without a clean answer to:

- when that trace should linger briefly,
- when it should merge into ordinary medium-term regie memory,
- and when any special residual status should disappear entirely.

v190 adds that missing graded deterministic tail.

## What changed

### 1. Explicit residual-decay surface

`gmPrepRuntime` now exposes `interventionSuccessorResidualDecay`.

This compact surface distinguishes:

- no residual-decay picture,
- brief lingering,
- merge into ordinary memory,
- full dissipation,
- and scene-break reset.

### 2. Deterministic graded solutions

The runtime now follows a small explicit ladder:

- keep the residual cue briefly while the wobble is real,
- demote it into ordinary regie memory once the wobble clears,
- then clear any special residual status entirely.

### 3. Policy enriched by residual decay

`gmPrepRuntime.interventionPolicy` now reuses `interventionSuccessorResidualDecay`.

### 4. MJ output contract enriched by residual decay

`gmPrepRuntime.mjOutputContract` now reflects:

- `successorResidualDecayState`
- `successorResidualDecayDirective`
- and the deterministic brief-linger / merge / clear discipline.

### 5. Pipeline integration

The hidden GM pipeline now includes residual-decay exposure in:

- `pipeline.compact`
- `pipeline.tableOutput`
- `pipeline.tableOutput.contract`
- `/gm-regie` digest

### 6. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `successorResidualDecayRules`

and the hidden prep prompt now explicitly mentions terminal residual decay and ordinary-memory merge.

### 7. Medium-term regie reuse

`gmRegieMemory` now stores compact residual-decay summaries.

## Points explicitly modified

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v190_gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge.py`
- `docs/jdr_gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_lab_notebook.md`
- `v190_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge_pass_report.md`

## Points intentionally left intact

This pass deliberately does **not** rebalance:

- posture,
- continuity,
- intervention effect,
- uptake / closure,
- support shape,
- line arbitration,
- primary-line lifecycle,
- successor birth,
- successor stabilization,
- successor normalization,
- or residual-memory existence itself.

Those layers are consumed as inputs only.

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw tests/test_v190_gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge.py`

### Targeted v190 + neighboring GM-regie tests

Passed in blocks:

- `tests/test_v190_gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge.py`
- `tests/test_v189_gm_successor_residual_memory_minimal_recall_and_no_double_status_guard.py`
- `tests/test_v188_gm_successor_line_normalization_protection_decay_and_clean_merge.py`
- `tests/test_v187_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard.py`
- `tests/test_v186_gm_successor_line_birth_inheritance_and_minimal_succession_guard.py`
  - result: `17 passed`

- `tests/test_v185_gm_primary_line_lifecycle_spend_retirement_and_successor_gate.py`
- `tests/test_v184_gm_line_arbitration_primary_line_and_dormant_guard.py`
- `tests/test_v183_gm_targeted_reentry_support_shape_and_non_mixing_guard.py`
- `tests/test_v182_gm_intervention_uptake_closure_and_release_discipline.py`
- `tests/test_v181_gm_intervention_effect_persistence_active_nudge_and_decay_discipline.py`
  - result: `19 passed`

- `tests/test_v180_gm_posture_continuity_hysteresis_and_scene_transition_discipline.py`
- `tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py`
- `tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py`
- `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
- `tests/test_v176_gm_open_objectives_and_net_yield.py`
- `tests/test_v175_gm_useful_information_delta_and_support_fronts.py`
- `tests/test_v174_gm_multifront_continuity_and_soft_output.py`
  - result: `29 passed`

Total validated on the GM-regie neighborhood:

- `65 passed`

## Honest note

This pass still refuses to become a scheduler of delayed recalls.

What it adds is smaller and more useful:

- a bounded terminal residual-decay surface,
- a deterministic brief-linger / ordinary-memory / clear ladder,
- explicit policy and contract exposure,
- and a cleaner refusal to let a post-merge residual cue float longer than needed.

That is enough to finish the tail end of successor residual handling without inflating the architecture.
