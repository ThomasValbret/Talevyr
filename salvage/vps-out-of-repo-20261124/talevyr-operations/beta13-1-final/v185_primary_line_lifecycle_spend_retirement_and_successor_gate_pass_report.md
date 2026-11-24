# v185 — primary-line lifecycle, spend, retirement, and successor gate pass report

## Summary

This pass extends the hidden GM regie after v184.

v184 already made the runtime better at deciding:

- which recent line is currently primary,
- which secondary traces should remain in the background,
- and which dormant line should not be revived.

The remaining weakness was temporal rather than structural.
Even with a good primary-line choice, the runtime still lacked a compact way to decide:

- whether that primary line is still genuinely alive,
- whether the table is simply carrying it,
- whether it has already been spent,
- whether it was retired because the scene overtook it,
- and whether a successor line may now legitimately open.

v185 adds that missing lifecycle discipline.

## What changed

### 1. Explicit primary-line lifecycle surface

`gmPrepRuntime` now exposes `interventionLineLifecycle`.

This bounded surface reads the current temporal state of the selected primary line and exposes fields such as:

- `lifecycleInferenceMode`
- `currentPrimaryLine`
- `primaryLineSpendState`
- `primaryLineLifecycleReason`
- `primaryLineLifecycleDirective`
- `keepPrimaryLineUntilSpent`
- `retirePrimaryLine`
- `allowSuccessorLine`
- `doNotDragSpentLine`
- `successorLineMustWait`

### 2. Bounded lifecycle states

The pass introduces a small state set:

- `none`
- `live`
- `carried`
- `spent`
- `retired_overtaken`
- `retired_by_scene_break`

This is not a scene scheduler.
It is only a compact reading of whether the current primary line should still constrain regie behavior.

### 3. Real distinction between carried and spent

The runtime now separates two cases that were previously too close together:

- the table is **carrying** the current primary line,
- the table has already **spent** it enough that the line should be retired cleanly.

This matters because “players are carrying it” does not always mean “open a new line now”.

### 4. Successor-line gate

v185 adds an explicit guard preventing the runtime from opening a successor line too early.

The pass now makes inspectable distinctions such as:

- keep the current primary line until it is really spent,
- retire a spent line instead of dragging it forward,
- allow a successor only once the current line has been spent or retired,
- keep a successor waiting while the current line is still alive or merely carried.

### 5. Policy enriched by lifecycle state

`gmPrepRuntime.interventionPolicy` now reuses lifecycle signals such as:

- `primaryLineSpendState`
- `primaryLineLifecycleReason`
- `primaryLineLifecycleDirective`
- `keepPrimaryLineUntilSpent`
- `retirePrimaryLine`
- `allowSuccessorLine`
- `doNotDragSpentLine`
- `successorLineMustWait`

### 6. MJ output contract enriched by lifecycle discipline

`gmPrepRuntime.mjOutputContract` now reflects lifecycle constraints as well.

This allows the contract to express cues such as:

- keep the current primary line until it is really spent,
- retire a spent primary line cleanly,
- do not drag a spent line forward,
- do not open a successor line before the current one is spent,
- a successor line is only allowed once the current line has been spent.

### 7. Medium-term regie reuse preserved

The pass keeps the existing memory-economy rule.

Instead of introducing a new ledger of line progress, it reuses:

- `interventionEffectState`
- `interventionUptakeState`
- `interventionSupportShape`
- `interventionLineArbitration`
- `gmRegieMemory`

and threads the resulting lifecycle reading into the next beat.

### 8. Prompt-dossier reinforcement

`gmSystemPromptKit` now exposes:

- `primaryLineLifecycleRules`

and the hidden GM prep prompt now explicitly mentions:

- that a primary line may still be alive,
- that it may be carried but not yet spent,
- that a spent line should be retired cleanly,
- and that a successor line should not open prematurely.

## Documentation added / updated

Added:

- `docs/jdr_gm_primary_line_lifecycle_spend_retirement_and_successor_gate_guide.md`

Updated:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_lab_notebook.md`
- `branch_demo/generation_manifest.py`

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v185_gm_primary_line_lifecycle_spend_retirement_and_successor_gate.py`
- `docs/jdr_gm_primary_line_lifecycle_spend_retirement_and_successor_gate_guide.md`
- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_lab_notebook.md`
- `v185_primary_line_lifecycle_spend_retirement_and_successor_gate_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v185 + neighboring GM-regie tests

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

## Regressions encountered and corrected

### 1. Lifecycle leakage into medium-term regie memory

A first integration mistakenly referenced lifecycle data inside `gmRegieMemory` before rebuilding or loading it locally.
That produced a runtime failure during bootstrap.

Correction:

- rebuild `interventionLineArbitration` and `interventionLineLifecycle` explicitly inside `gmRegieMemory` when absent,
- then thread them cleanly into policy, contract, summaries, and memory output.

### 2. Incomplete propagation of lifecycle fields

An earlier version propagated lifecycle state into some contract surfaces but not through all intermediate builders.

Correction:

- pass `interventionLineLifecycle` explicitly into `_build_intervention_policy` and `_build_mj_output_contract`,
- expose the new bounded cues in both places.

### 3. Temporary worktree loss during long validation

The derived working directory was lost during a previous long validation run.

Correction:

- rebuild the v185 worktree from the intact v184 archive,
- reapply the pass cleanly,
- and rerun validation from that reconstructed state.

## Honest note

This pass still refuses to become a scheduler for GM lines.

It does not decide a full sequence of upcoming lines.
It only makes one additional thing inspectable and operational:

- whether the current primary line still lives,
- whether it is merely being carried,
- whether it is already spent,
- whether it was retired,
- and whether a successor line is now legitimately allowed.

That is enough to improve continuity and restraint without inflating the architecture.
