# v247 — Game loop creation, turns, scene end, and wiring smoke

## Intent

Simulate a complete playable loop from the current v246 branch and verify the concrete branch wiring:

```text
creation → lobby → votes/chat/ready → handoff → a few turns → scene end → save
```

## Implemented

- Added a real pytest smoke test:
  - `tests/test_v247_game_loop_creation_turns_end_and_wiring.py`
- Added a real HTTP smoke client:
  - `qa/jdr_game_loop_smoke_client.py`
- Added a guide:
  - `docs/jdr_game_loop_creation_turns_end_and_wiring_guide.md`
- Incremented the lab notebook.

## What the loop checks

The v247 test verifies:

- staged launch creates a `world_vote` lobby and keeps the scene `staged`;
- `/play?session=...` serves the launch room before the table is opened;
- two players join with distinct seat IDs;
- lobby chat, world vote, rules vote and ready flags work;
- an action before `in_play` is ignored by the engine and does not mutate `turn`;
- host phase advancement reaches `in_play` through the expected corridor;
- `/play?session=...` redirects to `/player?session=...` after `in_play`;
- `/player` and `/table` remain reachable;
- multiple player actions can run through the backend action endpoint;
- reaction windows and pending roll branches are resolved/skipped when they appear;
- the scene reaches `resolved`;
- save creates a new session snapshot and exposes the new save slot.

## Non fait

- No Playwright/browser visual QA.
- No session-level epilogue/credits flow.
- No production multiplayer hardening.
- No real external LLM/API call in the smoke loop.

## Validation

Passed:

```bash
/usr/bin/python3 -m py_compile branch_demo/providers.py branch_demo/ai_launch_plan.py branch_demo/router.py branch_demo/engine.py branch_demo/content.py main.py qa/jdr_game_loop_smoke_client.py tests/test_v247_game_loop_creation_turns_end_and_wiring.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q --assert=plain -p no:cacheprovider tests/test_v247_game_loop_creation_turns_end_and_wiring.py
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q --assert=plain -p no:cacheprovider tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py tests/test_v242_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook.py tests/test_v243_ai_mj_provider_join_token_and_setup_truth.py tests/test_v244_launch_gate_provider_validation_waiting_room_and_identity.py tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py tests/test_v247_game_loop_creation_turns_end_and_wiring.py
```

Result:

```text
v247 test: 1 passed
v240-v247 targeted tests: 30 passed
```
