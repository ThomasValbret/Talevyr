# v193 — session carryover gate, explicit anchor selection, and no-middle-state rule pass report

## Summary

This pass adds a small bounded between-session carryover layer on top of v191 and v192.

The key invariant is now explicit:

**between sessions, hidden GM regie keeps either no carryover at all, or one explicit anchor only.**

The pass does not build a campaign journal, does not create a planner, and does not reopen already-stabilized micro-regie balances.

## What changed

### 1. New surface: `gmPrepRuntime.sessionCarryoverGate`

The runtime now exposes a compact carryover gate with bounded states:

- `no_carryover`
- `carryover_anchor`
- `fresh_start_after_adventure_close`
- `fresh_scene_reset`

### 2. Deterministic anchor selection

When carryover is legitimate, the runtime now chooses one explicit anchor only.

Current deterministic priority is:

1. one dominant objective,
2. otherwise one active front,
3. otherwise one lone restart handle,
4. otherwise no carryover.

### 3. Explicit no-middle-state guard

The pass introduces visible control cues such as:

- `noMiddleStateRule`
- `chooseNothingOverDiffuseContinuity`
- `doNotKeepDiffuseCarryover`
- `doNotNameMultipleCarryoverMotors`
- `carryoverAnchorMustBeUnique`

### 4. Policy and contract propagation

`interventionPolicy` and `mjOutputContract` now carry the carryover decision and the chosen anchor fields.

This lets the hidden regie and the visible MJ contract stay aligned on the rule:

- either no carryover,
- or one explicit anchor only.

### 5. Medium-term regie memory reuse

`gmRegieMemory` now stores compact carryover summaries instead of a diffuse between-session reminder layer.

### 6. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes `sessionCarryoverRules`, and the hidden prep prompt now explicitly mentions that between sessions the system should keep either nothing or one explicit anchor only.

## Points affected

Directly modified by v193:

- `sessionCarryoverGate`
- `interventionPolicy`
- `mjOutputContract`
- medium-term regie memory summaries
- hidden prep prompt
- `gmSystemPromptKit`
- `/gm-regie` digest surfaces
- generation manifest

## Points deliberately not reopened

Not rebalanced by v193:

- scene posture
- posture continuity / hysteresis
- intervention effect
- intervention uptake
- intervention support shape
- line arbitration
- primary-line lifecycle
- successor birth / stabilization / normalization
- successor residual memory / decay
- session closure
- session restart

v193 only consumes these outputs where relevant.

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py`
- `docs/jdr_gm_session_carryover_gate_explicit_anchor_selection_and_no_middle_state_rule_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_runtime_turn_flow_guide.md`
- `docs/jdr_lab_notebook.md`
- `v193_session_carryover_gate_explicit_anchor_selection_and_no_middle_state_rule_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py`

### Targeted v193 test

Passed:

- `tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py`

Result:

- `5 passed`

### Recent macro neighbor block

Passed:

- `tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py`
- `tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`
- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
- `tests/test_v190_gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge.py`

Result:

- `16 passed`

### Successor / residual neighbor block

Passed:

- `tests/test_v189_gm_successor_residual_memory_minimal_recall_and_no_double_status_guard.py`
- `tests/test_v188_gm_successor_line_normalization_protection_decay_and_clean_merge.py`
- `tests/test_v187_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard.py`
- `tests/test_v186_gm_successor_line_birth_inheritance_and_minimal_succession_guard.py`

Result:

- `14 passed`

### Wider GM-regie neighbor block

Passed:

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

- `48 passed`

### Consolidated validation note

- block results: `5 passed`, `16 passed`, `14 passed`, `48 passed`
- consolidated matrix collected: `78 tests collected`

## Honest note

The main design gain of this pass is not more continuity.
It is **better refusal of false continuity**.

Without v193, the runtime could reopen a session with a muddy between-session feeling:

- too much residual continuity to feel fresh,
- not enough explicit structure to be playable.

v193 fixes that with one hard rule:

**either no carryover, or one explicit anchor only.**
