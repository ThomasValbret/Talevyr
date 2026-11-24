# v251 pass report — Real launch preparation progress

## Summary

The launch progress bar now corresponds to concrete preparation tasks instead of only decorative ambience phases.

## Changed

- Added backend task model:
  - `_launch_generation_task_rows(...)`
  - `_launch_progress_summary(...)`
- Added `launchCorridor.progressTruth`.
- Added `launchCorridor.remainingPreparation` and `launchCorridor.blockingPreparation`.
- Reworked `progressSteps` into task rows with `kind`, `status`, `blocksOpening`, `facts`, and `remainingDetail`.
- Kept previous `launch_corridor_v2` version for compatibility.
- Updated launch-room frontend copy:
  - “Préparation réelle de la table”;
  - generated/remaining/blocking counters;
  - explicit “à finir” list;
  - per-step status and blocking marker.
- Added CSS for real progress truth chips, skipped tasks, task kinds, and remaining preparation box.
- Added v251 tests.

## Important design choice

The system does not pretend to run a hidden async LLM generation pipeline during the waiting room.

Most preparation is currently synchronous during session bootstrap. The waiting room now says this honestly: many generation tasks are already done; the remaining steps are often table validation, player joining, character finalization, ready check, and scene handoff.

## Files touched

- `branch_demo/engine.py`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v251_launch_progress_real_generation_truth.py`
- `docs/jdr_real_launch_preparation_progress_guide.md`
- `docs/jdr_lab_notebook.md`

## Validation

```bash
/usr/bin/python3 -m py_compile branch_demo/providers.py branch_demo/ai_launch_plan.py branch_demo/router.py branch_demo/engine.py branch_demo/content.py main.py tests/test_v251_launch_progress_real_generation_truth.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/memory-studio.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py tests/test_v247_game_loop_creation_turns_end_and_wiring.py tests/test_v249_poor_embedding_summary_grep_fallback.py tests/test_v250_provider_stability_party_code_and_launch_ambience.py tests/test_v251_launch_progress_real_generation_truth.py
```

Result:

```text
16 passed
```

## Not done

- No Playwright/browser QA.
- No true async generation worker.
- No live progress streaming from an LLM provider.
