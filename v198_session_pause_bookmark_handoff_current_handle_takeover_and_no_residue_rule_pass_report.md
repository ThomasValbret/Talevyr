# v198 — session pause bookmark handoff, current-handle takeover, and no-residue rule

## Summary

This pass fixes the last small visible residue left by v196–v197.

v196 introduced a minimal mid-scene pause bookmark.
v197 made that bookmark special only briefly, then absorbable or flattenable.

The remaining weakness was this:

- once the bookmark was already absorbed,
- the runtime still lacked a bounded rule for the exact moment where visible wording should stop talking about the old bookmark and keep only the current handle.

v198 adds that missing handoff.

## What changed

### 1. Explicit post-absorption handoff surface

`gmPrepRuntime` now exposes:

- `sessionPauseBookmarkHandoff`

with bounded states:

- `none`
- `handoff_to_current_handle`
- `current_handle_only`
- `fresh_scene_reset`

### 2. One-beat transition only

The runtime now allows **at most one** explicit handoff beat after bookmark absorption.

That transition names:

- only the current handle,
- not the old bookmark plus the current handle as parallel visible anchors.

### 3. No-residue rule

After the handoff beat, the runtime now explicitly prefers:

- current handle only,
- no old bookmark wording,
- no lingering transition language.

### 4. Policy integration

`interventionPolicy` now carries:

- `sessionPauseBookmarkHandoffState`
- `currentHandleHint`
- `handoffBookmarkToCurrentHandle`
- `currentHandleOnly`
- `clearOldBookmarkMention`
- `doNotMentionOldBookmarkAgain`
- `handoffMustStayBrief`

### 5. MJ contract integration

`mjOutputContract` now reflects the same handoff distinction so the table-facing layer can:

- name only the current handle once after absorption,
- then keep only the current handle,
- forbid re-mentioning the old bookmark.

### 6. Prompt dossier reinforcement

`gmSystemPromptKit` now exposes:

- `sessionPauseBookmarkHandoffRules`

so the hidden GM prompt can explicitly reason about the terminal handoff after bookmark absorption.

### 7. Digest / manifest / memory integration

The new surface is now present in:

- manifest runtime mechanisms,
- compact pipeline / table output payloads,
- medium-term regie memory,
- `/gm-regie` digest style summaries.

## Small extra corrections made in the same lane

Two local fixes were applied while doing v198:

- removal of a duplicated bookmark-validity clause in the MJ contract builder,
- explicit surfacing of the new handoff fields in the table-output contract payload so the layer is inspectable end to end.

These do not reopen older equilibrium questions.

## Files changed

- `branch_demo/engine.py`
- `branch_demo/generation_manifest.py`
- `tests/test_v198_gm_session_pause_bookmark_handoff_current_handle_takeover_and_no_residue_rule.py`
- `docs/jdr_gm_session_pause_bookmark_handoff_current_handle_takeover_and_no_residue_rule_guide.md`
- `docs/jdr_lab_notebook.md`
- `v198_session_pause_bookmark_handoff_current_handle_takeover_and_no_residue_rule_pass_report.md`

## Validation

### Compilation / syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Targeted + neighboring macro-session tests

Passed:

- `tests/test_v198_gm_session_pause_bookmark_handoff_current_handle_takeover_and_no_residue_rule.py`
- `tests/test_v197_gm_session_pause_bookmark_validity_absorption_and_flattening_rule.py`
- `tests/test_v196_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure.py`
- `tests/test_v195_gm_session_stop_authority_table_pause_and_in_state_save.py`
- `tests/test_v194_gm_session_carryover_decay_brief_anchor_and_ordinary_state_merge.py`
- `tests/test_v193_gm_session_carryover_gate_explicit_anchor_and_no_middle_state.py`
- `tests/test_v192_gm_session_restart_minimal_resume_and_light_recap_contract.py`
- `tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py`

Result:

- `33 passed`

## Honest note

This pass does not invent a richer restart system.
It adds only one narrow terminal rule:

- after bookmark absorption, one explicit bridge to the current handle is allowed,
- then the runtime must stop talking about the old bookmark.

That is enough to remove the visible residue without creating a new counterposed status.
