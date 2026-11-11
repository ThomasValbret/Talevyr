# v194 — session carryover decay, brief explicit anchor, and ordinary-state merge pass report

## Summary

This pass closes the macro weakness left by v193.

v193 already imposed a clean inter-session rule:

- either no carryover,
- or one explicit anchor only.

The remaining problem was not anchor selection anymore.
It was **anchor overstay**.

v194 adds a deterministic decay layer so that, after restart:

- the explicit anchor may remain explicit **briefly**,
- then merge into ordinary current state,
- then disappear as a special contract.

## What changed

### 1. New `sessionCarryoverDecay` surface

`gmPrepRuntime` now exposes `sessionCarryoverDecay`.

Current bounded states are:

- `none`
- `keep_explicit_anchor`
- `merge_into_ordinary_state`
- `fully_dissipated`
- `fresh_scene_reset`

### 2. Deterministic anti-linger progression

The carryover anchor now follows a small deterministic progression:

- first resumed beat → keep explicit briefly,
- next same-anchor beat → merge into ordinary current state,
- following same-anchor beat → fully dissipate the explicit carryover contract.

### 3. Policy integration

`interventionPolicy` now carries fields such as:

- `sessionCarryoverDecayState`
- `keepCarryoverAnchorExplicitly`
- `mergeCarryoverIntoOrdinaryState`
- `clearExplicitCarryoverContract`
- `fullyDissipateCarryoverAnchor`
- `doNotLetCarryoverLinger`
- `doNotKeepReannouncingCarryover`
- `carryoverNowOrdinary`

### 4. MJ output contract integration

`mjOutputContract` now distinguishes whether the carryover anchor should:

- still be named explicitly,
- already be treated as ordinary current state,
- or no longer be reannounced as special carryover.

### 5. Hidden prompt / manifest / digest integration

The pass also updates:

- `gmSystemPromptKit` with `sessionCarryoverDecayRules`
- hidden prep prompt wording
- `generation_manifest.py`
- `/gm-regie` digest summaries
- compact / table-output pipeline surfaces

## Points affected

Modified:

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v194_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge.py`
- `docs/jdr_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge_guide.md`
- `docs/jdr_lab_notebook.md`
- `v194_session_carryover_decay_brief_anchor_and_ordinary_state_merge_pass_report.md`

Intentionally not rebalanced:

- posture / continuity / effect / uptake
- support shape
- line arbitration / lifecycle / succession
- successor stabilization / normalization / residual memory / residual decay
- session closure / session restart / session carryover gate

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v194 + neighboring macro passes

Passed:

- `tests/test_v194_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge.py`
  - `4 passed`
- `tests/test_v194_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge.py tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
  - `17 passed`
- `tests/test_v190_gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge.py tests/test_v189_gm_successor_residual_memory_minimal_recall_and_no_double_status_guard.py tests/test_v188_gm_successor_line_normalization_protection_decay_and_clean_merge.py tests/test_v187_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard.py tests/test_v186_gm_successor_line_birth_inheritance_and_minimal_succession_guard.py`
  - `17 passed`
- `tests/test_v185_gm_primary_line_lifecycle_spend_retirement_and_successor_gate.py tests/test_v184_gm_line_arbitration_primary_line_and_dormant_guard.py tests/test_v183_gm_targeted_reentry_support_shape_and_non_mixing_guard.py tests/test_v182_gm_intervention_uptake_closure_and_release_discipline.py tests/test_v181_gm_intervention_effect_persistence_active_nudge_and_decay_discipline.py tests/test_v180_gm_posture_continuity_hysteresis_and_scene_transition_discipline.py tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py tests/test_v177_gm_capability_profiles_and_graceful_degradation.py tests/test_v176_gm_open_objectives_and_net_yield.py tests/test_v175_gm_useful_information_delta_and_support_fronts.py tests/test_v174_gm_multifront_continuity_and_soft_output.py`
  - `48 passed`

Consolidated validated total:

- `82 passed`

## Regressions encountered and corrections

### 1. Compatibility regression with v193 tests

Problem:

The first v194 contract logic assumed the new decay layer was always present, which removed some v193-era explicit-anchor contract cues when old tests still called only the v193 surfaces.

Correction:

Added a backward-compatible fallback:

- when no `sessionCarryoverDecayState` is supplied,
- a live `carryover_anchor` still behaves like an explicit anchor by default.

### 2. Over-tightened uniqueness forbid

Problem:

The first v194 version moved some carryover forbids behind the new explicit-anchor state too aggressively.

Correction:

Restored the generic uniqueness forbid under the raw carryover state so v193 expectations remain intact while v194 still suppresses lingering explicit naming through the new decay layer.

## Honest note

v194 does not create inter-session story memory.

It adds something smaller and more useful:

- one brief explicit anchor when restart still needs it,
- one deterministic merge into ordinary current state,
- and one deterministic stop to special carryover naming.

That is enough to stop carryover from lingering as a pseudo-status.
