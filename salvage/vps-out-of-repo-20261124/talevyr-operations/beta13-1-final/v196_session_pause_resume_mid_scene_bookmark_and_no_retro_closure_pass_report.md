# v196 — session pause-resume, mid-scene bookmark, and no-retro-closure pass report

## Summary

This pass corrects the next macro weakness after v195.

v195 already taught hidden GM regie to distinguish:

- a fiction-driven stop,
- and a table-driven stop with possible save-in-state.

The remaining gap was the resume side of that table pause.

Without another layer, the runtime could still resume clumsily by:

- replaying the interrupted scene,
- turning a pause into a recap block,
- or pretending the open scene had been cleanly closed after the fact.

v196 adds a bounded pause-resume bookmark discipline.

## What changed

### 1. Explicit `sessionPauseResumeBookmark` surface

`gmPrepRuntime` now exposes `sessionPauseResumeBookmark`.

This compact surface distinguishes:

- `bookmark_saved`
- `resume_from_mid_scene_bookmark`
- `resume_with_one_line_bookmark`
- `fresh_scene_reset`
- `none`

and carries fields such as:

- `bookmarkKind`
- `bookmarkHandleHint`
- `bookmarkSaveSlotName`
- `bookmarkSaved`
- `resumeFromMidSceneBookmark`
- `resumeWithOneLineBookmark`
- `bookmarkMustStayMinimal`
- `handBackToNextPlayableDecision`
- `pauseResumeSoftensFreshPressure`
- `doNotReplayPausedScene`
- `doNotClaimRetroactiveSceneClosure`
- `doNotTurnPauseIntoFakeSessionClose`

### 2. One-bookmark resume instead of replay

The runtime now explicitly prefers:

- one small bookmark,
- one handle,
- and an immediate return to the next playable decision.

### 3. No retroactive fake closure

If the table paused in an open scene, the resume contract now explicitly refuses to:

- replay the whole paused scene,
- claim that the scene had actually closed,
- or recast the pause as a clean fictional ending.

### 4. Light pressure softening after pause

When resuming from a mid-scene bookmark, a too-fresh pressure push can now soften into `clarify_lightly`.

This does not rewrite pressure logic globally.
It only prevents abrupt restacking right after a pause bookmark.

### 5. Policy integration

`gmPrepRuntime.interventionPolicy` now materially reuses `sessionPauseResumeBookmark`.

### 6. MJ output contract integration

`gmPrepRuntime.mjOutputContract` now reflects pause-resume constraints such as:

- save one minimal mid-scene bookmark without closing the scene,
- resume the open scene from the saved bookmark,
- name one bookmark line then return to play,
- keep the bookmark minimal,
- return quickly to the next playable decision,
- forbid replay and retroactive fake closure.

### 7. Prompt reinforcement

`gmSystemPromptKit` and the hidden prep prompt now explicitly mention:

- mid-scene bookmark resume,
- no replay,
- no retroactive closure.

### 8. Pipeline and digest integration

The pass now threads pause-resume state through:

- `pipeline.compact`
- table-output prep
- regie memory
- digest-style summaries

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v196_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure.py`
- `docs/jdr_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure_guide.md`
- `docs/jdr_lab_notebook.md`
- `v196_session_pause_resume_mid_scene_bookmark_and_no_retro_closure_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py tests/test_v196_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted v196 test

Passed:

- `tests/test_v196_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure.py`

Result:

- `4 passed`

### Recent macro chain

Passed:

- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`
- `tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`
- `tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py`
- `tests/test_v194_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge.py`
- `tests/test_v195_gm_session_stop_authority_table_pause_and_in_state_save.py`
- `tests/test_v196_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure.py`

Result:

- `25 passed`

### Recent broad chain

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
- `tests/test_v196_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure.py`

Result:

- `38 passed`

## Honest note

This pass stays small on purpose.

It does not create another recap manager.
It does not reopen macro session closure logic.
It does not convert a pause bookmark into a new story memory subsystem.

What it adds is narrower and more useful:

- save one minimal bookmark,
- resume from one minimal bookmark,
- forbid replay,
- forbid retroactive fake closure,
- and hand the scene back quickly.

That is enough to make mid-scene pause/resume materially cleaner without inflating the architecture.
