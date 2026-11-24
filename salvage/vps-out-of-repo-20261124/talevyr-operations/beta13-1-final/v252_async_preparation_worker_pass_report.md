# v252 pass report — Async preparation worker

## Summary

The launch corridor now has a real server-side preparation loop. The waiting-room bar no longer depends only on player movement or host phase clicks: staged sessions carry `asyncPreparation`, advanced by a background worker and safe lobby/session ticks.

## Changed

- Added async preparation task specs for:
  - world context;
  - rules context;
  - scenario plan;
  - cast / NPC dressing;
  - memory seed indexing;
  - opening frame.
- Added `state.asyncPreparation` with task statuses, dependencies, progress, timestamps and events.
- Added a background daemon worker:
  - `start_async_preparation_worker(...)`
  - `_async_preparation_worker(...)`
- Added a safe tick path:
  - `_tick_async_preparation_state(...)`
  - `advance_async_preparation_for_session(...)`
- Added QA endpoint:
  - `POST /api/play/sessions/{session_id}/preparation/tick`
- Added `lobby.launchCorridor.asyncPreparation` summary.
- Added `activeAsyncProgressStep` while preserving `activeProgressStep` as phase-facing state.
- First-scene handoff now refuses to open while blocking async preparation tasks remain.
- Launch room frontend now auto-refreshes during preparation and disables first-scene opening while async blockers remain.
- Added `asyncPreparationSpeed` to bootstrap config for deterministic tests / fast smoke runs.

## Important design choice

This pass does not pretend to have true LLM token telemetry. It creates the runtime seam: asynchronous task state, dependencies, background/tick advancement, frontend refresh, and handoff gating.

Real provider calls, long world generation, vector indexing, or scenario-polishing jobs can now be attached to the same contract later.

## Files touched

- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v247_game_loop_creation_turns_end_and_wiring.py`
- `tests/test_v251_launch_progress_real_generation_truth.py`
- `tests/test_v252_async_preparation_launch_worker.py`
- `docs/jdr_async_preparation_worker_guide.md`
- `docs/jdr_lab_notebook.md`

## Validation

```bash
/usr/bin/python3 -m py_compile branch_demo/providers.py branch_demo/ai_launch_plan.py branch_demo/router.py branch_demo/engine.py branch_demo/content.py main.py tests/test_v252_async_preparation_launch_worker.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/memory-studio.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py tests/test_v247_game_loop_creation_turns_end_and_wiring.py tests/test_v249_poor_embedding_summary_grep_fallback.py tests/test_v250_provider_stability_party_code_and_launch_ambience.py tests/test_v251_launch_progress_real_generation_truth.py tests/test_v252_async_preparation_launch_worker.py
```

Result:

```text
18 passed
```

## Not done

- No Playwright/browser QA.
- No real distributed job queue.
- No live LLM/provider token-progress telemetry.
- No true long-running vector indexing yet; the async scaffold is ready for that later.
