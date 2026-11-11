# v243 — AI MJ provider wiring, join-token preservation, and setup truth pass report

## Summary

This pass corrects launch/setup truth for the multiplayer AI-MJ path.

The cockpit remains frozen. The pass focuses on the real product path:

- host prepares a session,
- players join through `/player`,
- the AI MJ is the default table manager,
- providers are either truly wired or not shown,
- setup options explain their gameplay impact.

## What changed

### 1. Join token preservation

Live handoff from `/play` now uses `/player` and preserves the join code.

The backend `/play?session=...` redirect also preserves `joinCode` when the session is already live.

### 2. Provider truth

The JDR provider catalog is now restricted to providers actually wired to the branch-side AI MJ call path.

OpenAI native chat-completions support was added to `branch_demo/providers.py`.

### 3. Setup clarity

The setup shell now includes:

- `setup-truth-summary`,
- `provider-truth-summary`,
- inline explanations for human players, AI players, GM mode, staged lobby, NPCs, randomization, and model/provider consequences.

### 4. No cockpit work

No cockpit panels, helpers, guidance rows, or operator layers were added.

## Files changed

- `main.py`
- `branch_demo/providers.py`
- `branch_demo/content.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v243_ai_mj_provider_join_token_and_setup_truth.py`
- `docs/jdr_ai_mj_provider_join_token_and_setup_truth_guide.md`
- `docs/jdr_lab_notebook.md`
- `v243_ai_mj_provider_join_token_and_setup_truth_pass_report.md`

## Validation

Passed:

- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- `python -m py_compile branch_demo/providers.py branch_demo/content.py main.py branch_demo/engine.py branch_demo/router.py tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py tests/test_v242_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook.py tests/test_v243_ai_mj_provider_join_token_and_setup_truth.py`
- `pytest -q tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py tests/test_v242_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook.py tests/test_v243_ai_mj_provider_join_token_and_setup_truth.py`
  - result: `15 passed`

Also executed the real HTTP multiplayer smoke client against a local backend on `127.0.0.1:18478`.

Observed result:

- `status: ok`
- `playerUrlWithCode: /player?...&joinCode=tabletest`
- `lastMutation.kind: roll_resolution`
- `tableResolutionTruth.consequenceBearing: true`

## Honest note

This pass did not perform manual browser visual QA. It also does not prove that every provider endpoint is reachable on the user's machine; it only ensures that the listed providers are actually wired to the branch-side AI MJ call path.
