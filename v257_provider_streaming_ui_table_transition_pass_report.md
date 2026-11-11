# Passe v257 — Provider streaming UI and table transition

## Summary

This pass exposes provider streaming mode in the launch setup and stitches the launch-room stream state into the player-table transition.

## Implemented

- Added setup control `provider-streaming-mode` with modes:
  - `observe`
  - `auto`
  - `enabled`
  - `disabled`
- Sent `providerStreamingMode` through the bootstrap payload.
- Added `launchCorridor.providerStreaming` backend summary.
- Launch room now shows provider stream status even before tokens when streaming is `auto` or `enabled`.
- Launch room phase status now includes streaming mode, stream status and sequence.
- Table handoff now stores `play_table_launch_transition` in local storage.
- Player portal now displays a compact **Transition vers la table** card after handoff.
- Added v257 tests for backend exposure and static UI/handoff surfaces.
- Updated documentation and lab notebook.

## Validation

```bash
python -m py_compile branch_demo/providers.py branch_demo/engine.py branch_demo/router.py main.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/memory-studio.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q \
  tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py \
  tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py \
  tests/test_v247_game_loop_creation_turns_end_and_wiring.py \
  tests/test_v249_poor_embedding_summary_grep_fallback.py \
  tests/test_v250_provider_stability_party_code_and_launch_ambience.py \
  tests/test_v251_launch_progress_real_generation_truth.py \
  tests/test_v252_async_preparation_launch_worker.py \
  tests/test_v253_async_preparation_connector_consolidation.py \
  tests/test_v254_provider_recovery_first_scenario_plan.py \
  tests/test_v255_provider_budgets_npc_opening_branching.py \
  tests/test_v256_provider_streaming_preparation_contract.py \
  tests/test_v257_provider_streaming_ui_and_table_transition.py
```

Result:

```text
28 passed
```

## Limits

- No real browser Playwright pass.
- No true distributed queue.
- Streaming is still preparation-facing; live turn streaming is not yet connected.
