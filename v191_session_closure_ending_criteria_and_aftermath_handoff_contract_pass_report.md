# v191 — session closure, ending criteria, and aftermath handoff contract pass report

## Summary

This pass addresses the first macro weakness that remained after v190.

v190 already made hidden GM regie capable of finishing the tail end of successor-line handling cleanly.
The remaining asymmetry was no longer local to recent-line discipline.
It was macro:

- the system knew how to open a scene,
- it knew how to sustain rhythm,
- it knew how to cleanly retire or merge a recent line,
- but it still lacked an explicit contract for **when it is only closing a scene, when it may stop a session, and when it may actually close an adventure**.

v191 adds that missing bounded macro-closure discipline.

## What changed

### 1. Explicit session-closure surface

`gmPrepRuntime` now exposes `sessionClosureDiscipline`.

This compact surface distinguishes:

- `continue_play`
- `scene_close_only`
- `session_soft_close`
- `adventure_close`
- `fresh_scene_reset`

and carries the matching aftermath mode.

### 2. Bounded distinction between three closure scales

The runtime now treats separately:

- local scene closure,
- practical stop point for the current session,
- and actual adventure close.

### 3. Minimal aftermath contract

The new layer adds only a small aftermath discipline:

- `none`
- `scene_fallout`
- `session_recap`
- `adventure_epilogue`

and fields such as:

- `aftermathShouldStayMinimal`
- `aftermathShouldNameCost`
- `aftermathShouldNameOpenThread`
- `aftermathShouldNameStopPoint`
- `allowNextHookTease`
- `doNotOpenFreshMajorFrontInClosure`
- `closureOverridesFreshPressure`

### 4. Policy enriched by macro closure

`gmPrepRuntime.interventionPolicy` now materially reuses `sessionClosureDiscipline`.

### 5. MJ output contract enriched by macro closure

`gmPrepRuntime.mjOutputContract` now reflects:

- the closure scale,
- the closure step,
- the aftermath mode,
- and the explicit separation guards between scene close, session stop, and adventure close.

### 6. Pipeline integration

The hidden GM pipeline now includes session-closure discipline in:

- `pipeline.compact`
- `pipeline.tableOutput`
- `pipeline.tableOutput.contract`
- `/gm-regie` digest
- hidden prep prompt summary line

### 7. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `sessionClosureRules`

and the hidden prep prompt now explicitly mentions:

- scene end,
- session end,
- adventure end,
- and the rule against collapsing them into the same closing gesture.

### 8. Medium-term regie reuse

`gmRegieMemory` now keeps compact closure summaries so the next beat can remember:

- whether the previous state was only a scene close,
- a session stop point,
- or an adventure close,
- and what minimal aftermath shape was justified.

## Points explicitly modified

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
- `docs/jdr_gm_session_closure_ending_criteria_and_aftermath_handoff_contract_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_runtime_turn_flow_guide.md`
- `docs/jdr_lab_notebook.md`
- `v191_session_closure_ending_criteria_and_aftermath_handoff_contract_pass_report.md`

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
- residual memory,
- or residual decay.

Those layers are consumed as inputs only.

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`

### Targeted v191 tests

Passed:

- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
  - result: `4 passed`

### GM-regie neighboring tests

Passed in blocks:

- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
- `tests/test_v190_gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge.py`
- `tests/test_v189_gm_successor_residual_memory_minimal_recall_and_no_double_status_guard.py`
- `tests/test_v188_gm_successor_line_normalization_protection_decay_and_clean_merge.py`
- `tests/test_v187_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard.py`
  - result: `17 passed`

- `tests/test_v186_gm_successor_line_birth_inheritance_and_minimal_succession_guard.py`
- `tests/test_v185_gm_primary_line_lifecycle_spend_retirement_and_successor_gate.py`
- `tests/test_v184_gm_line_arbitration_primary_line_and_dormant_guard.py`
- `tests/test_v183_gm_targeted_reentry_support_shape_and_non_mixing_guard.py`
- `tests/test_v182_gm_intervention_uptake_closure_and_release_discipline.py`
- `tests/test_v181_gm_intervention_effect_persistence_active_nudge_and_decay_discipline.py`
  - result: `23 passed`

- `tests/test_v180_gm_posture_continuity_hysteresis_and_scene_transition_discipline.py`
- `tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py`
- `tests/test_v178_gm_table_style_hierarchy_and_non_recommended_thresholds.py`
- `tests/test_v177_gm_capability_profiles_and_graceful_degradation.py`
- `tests/test_v176_gm_open_objectives_and_net_yield.py`
- `tests/test_v175_gm_useful_information_delta_and_support_fronts.py`
- `tests/test_v174_gm_multifront_continuity_and_soft_output.py`
- `tests/test_v173_gm_scene_window_payoff_memory_and_secondary_filtering.py`
  - result: `33 passed`

Total validated on the broad GM-regie neighborhood:

- `73 passed`

## Honest note

This pass still refuses to become a campaign-ending planner.

What it adds is smaller and more useful:

- a bounded macro-closure surface,
- a clean distinction between scene close, session stop, and adventure end,
- a minimal aftermath contract,
- explicit anti-collapse guards,
- and a cleaner refusal to open fresh major pressure while closing.

That is enough to give the project a **real stopping contract** without inflating the architecture.
