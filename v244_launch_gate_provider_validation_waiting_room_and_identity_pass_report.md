# v244 — launch gate provider validation, waiting-room lock, player-delegated choices, and Table Vivante identity

## Summary

This pass corrects the product flow around AI GM launch.

The selected provider is not assumed to work and OpenAI is not treated as mandatory. Instead, the selected provider/model must answer one first bounded AI GM request before the normal AI-MJ launch path unlocks.

The pass also locks the setup after launch and moves the creator into a waiting-room surface instead of leaving launch controls visible after the party has been created.

## Main changes

### 1. Provider validation endpoint

Added:

- `POST /api/play/provider/validate`

It calls the selected provider/model through the existing provider path and returns a validation token only after a non-empty AI GM response.

### 2. Bootstrap launch gate

When `gmMode = ai_gm` and a model is configured, `/api/play/bootstrap` now requires a matching validation token.

This is provider-family agnostic:

- Ollama
- LM Studio
- llama.cpp server
- OpenAI-compatible endpoint
- OpenAI

### 3. Setup readiness UI

The `Créer la partie` button is disabled until:

- provider validation is OK;
- setup choices are selected or explicitly delegated to players.

### 4. Player-delegated category voting

Added creator checkboxes for delegating large categories to players.

The player portal can now render delegated parameter votes, not only world/rules votes.

### 5. Waiting-room lock

After launch:

- setup panel is hidden;
- setup/regie toggles are disabled;
- a waiting-room panel shows the player URL, progress state, and chat.

### 6. Lobby chat

Added backend state and endpoint for bounded lobby chat:

- `append_lobby_chat_message(...)`
- `POST /api/play/sessions/{session_id}/lobby/chat`

### 7. Identity cleanup

Normal user-facing surfaces now identify as **Table Vivante** rather than LangSuite/JDR demo.

The underlying technical folders were not renamed in this pass to avoid a risky import-wide migration.

## Files changed

- `branch_demo/providers.py`
- `branch_demo/router.py`
- `branch_demo/engine.py`
- `branch_demo_static/play.html`
- `branch_demo_static/table.html`
- `branch_demo_static/character-studio.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`
- `qa/jdr_multiplayer_smoke_client.py`
- `tests/test_v244_launch_gate_provider_validation_waiting_room_and_identity.py`
- `docs/jdr_launch_gate_provider_validation_waiting_room_and_identity_guide.md`
- `docs/jdr_lab_notebook.md`
- `v244_launch_gate_provider_validation_waiting_room_and_identity_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/providers.py branch_demo/router.py branch_demo/engine.py main.py tests/test_v244_launch_gate_provider_validation_waiting_room_and_identity.py`
- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py tests/test_v242_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook.py tests/test_v243_ai_mj_provider_join_token_and_setup_truth.py tests/test_v244_launch_gate_provider_validation_waiting_room_and_identity.py`
  - result: `20 passed`
- backend boot on `127.0.0.1:18476`
- `python qa/jdr_multiplayer_smoke_client.py --base http://127.0.0.1:18476`
  - result: `status: ok`

## Honest notes

- Browser visual QA was not performed.
- The underlying Python package path `branch_demo` was not renamed because that would be a high-risk import migration. User-facing identity was changed instead.
- The smoke client uses deterministic fallback for QA bootstrap; the normal UI path requires provider validation for provider-backed AI GM launch.

## Next weakness

The next weakness is visual/interaction QA of the new waiting-room flow:

- provider validation states;
- locked launch button;
- waiting-room chat;
- player-delegated votes;
- transition from waiting room to character creation or first scene.
