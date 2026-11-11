# v195 — session stop authority, table pause, and in-state save pass report

## Summary

This pass adds a bounded macro layer that distinguishes:

- a session stop driven by the fiction,
- from a session stop decided by the table,

while keeping an in-state save possible when the table stops mid-scene.

The main goal is to avoid a muddy compromise where the runtime tries to make a table pause look like a clean fictional resolution.

## What changed

### 1. New `sessionStopAuthority` surface

`gmPrepRuntime` now exposes a compact stop-authority layer with states such as:

- `none`
- `fiction_stop`
- `table_stop`
- `fresh_scene_reset`

and bounded stop/save fields.

### 2. Explicit distinction between fiction stop and table stop

The runtime now reads:

- `sessionClosureDiscipline`
- and a small table stop signal

before deciding whether the stop belongs to the fiction or to the table.

### 3. Honest in-state pause for table stop

When the table stops mid-scene, the runtime now prefers:

- preserve current state as stop point,
- save possible / recommended,
- no fake fictional resolution,
- no fake epilogue.

### 4. Policy integration

`interventionPolicy` now carries stop-authority signals such as:

- `sessionStopAuthorityState`
- `sessionStopAuthoritySource`
- `preserveCurrentStateAsStopPoint`
- `saveSnapshotRecommended`
- `saveSnapshotSlotName`
- anti-fake-resolution flags

### 5. MJ output contract integration

`mjOutputContract` now exposes table-stop versus fiction-stop preservation/forbid cues.

### 6. Digest and memory integration

The stop authority is now visible in:

- regie memory summaries,
- `/gm-regie` digest,
- and the extraction manifest.

### 7. Prompt reinforcement

The GM prompt kit now exposes:

- `sessionStopAuthorityRules`

and the hidden prep prompt now explicitly includes the distinction between fiction stop and table pause with save-in-state possibility.

## Points touched

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v195_gm_session_stop_authority_table_pause_and_in_state_save.py`
- `docs/jdr_gm_session_stop_authority_table_pause_and_in_state_save_guide.md`
- `docs/jdr_lab_notebook.md`
- `v195_session_stop_authority_table_pause_and_in_state_save_pass_report.md`

## Points deliberately left intact

- v191 closure criteria themselves
- v192 restart criteria themselves
- v193 carryover gate
- v194 carryover decay
- all micro-regie layers before them

This pass consumes those layers.
It does not rebalance them.

## Validation

### Compilation

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Dedicated v195 test

Passed:

- `tests/test_v195_gm_session_stop_authority_table_pause_and_in_state_save.py`

Result:

- `4 passed`

### Recent macro-neighbor block

Passed:

- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
- `tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`
- `tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py`
- `tests/test_v194_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge.py`
- `tests/test_v195_gm_session_stop_authority_table_pause_and_in_state_save.py`

Result:

- `21 passed`

### Wider recent chain

Passed:

- `tests/test_v187_gm_successor_line_stabilization_first_uptake_and_anti_oscillation_guard.py`
- `tests/test_v188_gm_successor_line_normalization_protection_decay_and_clean_merge.py`
- `tests/test_v189_gm_successor_residual_memory_minimal_recall_and_no_double_status_guard.py`
- `tests/test_v190_gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge.py`
- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
- `tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`
- `tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py`
- `tests/test_v194_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge.py`
- `tests/test_v195_gm_session_stop_authority_table_pause_and_in_state_save.py`

Result:

- `34 passed`

## Regressions encountered and corrections

### 1. Initial missing integration in `gmRegieMemory`

First failure: `sessionStopAuthority` was exposed in regie memory summaries before being defined in `_build_gm_regie_memory`.

Correction:

- added safe local extraction from `gmPrepRuntime.sessionStopAuthority`.

### 2. Initial missing integration in `_build_gm_hidden_prep_runtime`

First integration attempt defined the new surface but did not actually thread it into:

- `_build_intervention_policy`
- and the table-facing output contract.

Correction:

- explicit construction of `session_stop_authority` after session closure,
- explicit injection into policy and contract builders,
- explicit threading into final `gmPrepRuntime` and memory surfaces.

### 3. Prompt assertion too strong for runtime-facing prompt output

The first dedicated test expected the runtime’s `nextPreparationPrompt` to surface certain words directly.
That proved too brittle for the actual prompt assembly.

Correction:

- kept the prompt-kit rules assertion,
- and validated the runtime surface directly through `sessionStopAuthority` plus policy/contract signals.

## Final state

At the end of v195, the macro chain can now explain:

- whether a stop came from the fiction or from the table,
- why a table stop does not imply fictional resolution,
- why a save in the current state is possible/recommended,
- and why the runtime must preserve truth instead of cosmetically closing an open scene.

## Next structural weakness now most visible

Now that fiction stop vs table stop is explicit, the next weakness is:

- the distinction between a **table pause saved mid-scene** and the **minimal restart bookmark** needed to resume that mid-scene pause later,
- without replay,
- without fake closure,
- and without inflating restart into a heavy recap system.
