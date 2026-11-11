# Pass v255 — Provider budgets, NPC/cast branch, opening branch

## Summary

v255 continues the recovery-first launch corridor. The pass adds local-model-friendly provider call budgets and branches two additional async preparation tasks onto real provider calls: `npc_and_cast` and `opening_frame`.

## Implemented

- Added optional timeout/token support to `branch_demo.providers.call_chat_provider`.
- Provider validation now uses a longer bounded timeout for local/OpenAI-compatible providers.
- Added `_provider_call_budget` in `branch_demo.engine`.
- Added bounded provider helper that remains compatible with older test monkeypatches.
- `scenario_plan` now records its effective provider budget in provider binding metadata.
- `npc_and_cast` now calls the provider through the `npc_director` role when NPC preparation is required.
- `opening_frame` now calls the provider through the `gm_presenter` role.
- Provider failures in those tasks now produce `failed_recoverable` and block scene opening.
- Provider recovery now resets `scenario_plan`, `npc_and_cast`, `memory_seed`, and `opening_frame`.
- Launch room recovery UI now says it relaunches provider tasks, not just `scenario_plan`.
- Launch room surfaces the last provider budget and task connector budgets.
- Added v255 tests for budgets and provider branching.

## Files touched

- `branch_demo/providers.py`
- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v254_provider_recovery_first_scenario_plan.py`
- `tests/test_v255_provider_budgets_npc_opening_branching.py`
- `docs/jdr_provider_budgets_npc_opening_branching_guide.md`
- `v255_provider_budgets_npc_opening_branching_pass_report.md`
- `docs/jdr_lab_notebook.md`

## Validation

```text
python -m py_compile branch_demo/providers.py branch_demo/router.py branch_demo/engine.py main.py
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
  tests/test_v255_provider_budgets_npc_opening_branching.py
```

Result:

```text
24 passed
```

## Limits

- No real browser QA.
- No streaming provider output.
- No distributed queue.
- Embeddings remain on the poor fallback unless a real adapter is later wired.
- World generation is still pack/bootstrap projected rather than provider-generated.
