# v246 — Launch corridor host controls and staged-launch truth

## Intent

Complete the launch corridor after the v245 AI launch reconstruction, using the user's constraints: the game must run with one validated AI, handle missing specialized AIs by fallback, expose waiting-room chat/votes, and pass toward character creation or first scene without reopening setup.

## Implemented

- Added a host-side `launch-room-corridor` block in `/play` after session creation.
- Added phase status, active vote status, manager-code field, and bounded phase buttons.
- Added frontend rendering for:
  - current launch phase;
  - player joined/waiting/ready counts;
  - active vote categories and tallies;
  - validated AI slots and fallback role count;
  - declared embeddings state.
- Added `advanceLaunchRoomPhase()` using the existing backend `/lobby/advance` endpoint.
- Fixed the frontend bootstrap payload so the `Lobby avant scène` checkbox is respected instead of hardcoding `stagedLaunch: true`.
- Added backend `launchCorridor` summary inside lobby state.
- Added v246 tests and documentation.

## Not done

- No full browser QA with Playwright.
- No full provider/model vote by players.
- No production-grade lobby system.
- No real RAG/embedding instantiation beyond the declared launch contract.

## Validation

Passed:

```bash
/usr/bin/python3 -m py_compile branch_demo/providers.py branch_demo/ai_launch_plan.py branch_demo/router.py branch_demo/engine.py branch_demo/content.py main.py tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py tests/test_v242_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook.py tests/test_v243_ai_mj_provider_join_token_and_setup_truth.py tests/test_v244_launch_gate_provider_validation_waiting_room_and_identity.py tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py
```

Result:

```text
3 passed
29 passed
```
