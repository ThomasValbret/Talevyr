# v254 — Provider recovery first scenario plan pass report

## Summary

This pass replaces the previous “deterministic fallback” framing for provider scenario planning with a recovery-first launch doctrine.

If `scenario_plan` is provider-backed and the provider fails, the preparation becomes `blocked_recoverable` instead of pretending the local compiled plan is sufficient. The host can then replace the provider and retry the blocked preparation tasks.

## Implemented

- Real provider branch for `scenario_plan` through `_apply_provider_scenario_plan_branch`.
- JSON-only scenario planner prompt with a normalized provider plan shape.
- `preparedScenario.providerScenarioPlan` and `scenarioGenerationPlan.providerBinding` on success.
- Recoverable provider failure state:
  - `state.providerRecovery`
  - `asyncPreparation.status = blocked_recoverable`
  - failed task labels exposed in the corridor.
- New recovery endpoint:
  - `POST /api/play/sessions/{session_id}/provider/recover`
- Runtime provider replacement:
  - updates `state.provider`;
  - updates config provider fields;
  - updates AI launch plan slot truth;
  - updates director runtime role assignments;
  - updates provider routing slot for recovery.
- Retry semantics:
  - clears checkpoints for `scenario_plan`, `memory_seed`, `opening_frame`;
  - requeues those tasks;
  - restarts the async worker.
- Launch room provider-recovery card.

## Validation

```bash
python -m py_compile branch_demo/providers.py branch_demo/ai_launch_plan.py branch_demo/router.py branch_demo/engine.py branch_demo/content.py main.py tests/test_v254_provider_recovery_first_scenario_plan.py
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
  tests/test_v254_provider_recovery_first_scenario_plan.py
```

Result:

```text
22 passed
```

## Limits

- The provider call is not yet streamed.
- No token-level telemetry.
- No browser Playwright QA.
- Only `scenario_plan` is wired to the recovery-first provider branch; `npc_and_cast` and `opening_frame` remain next candidates.
