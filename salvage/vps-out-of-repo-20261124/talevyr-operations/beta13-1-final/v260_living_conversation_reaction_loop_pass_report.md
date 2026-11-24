# v260 — Living conversation reaction loop

## Summary

Implemented a living discussion loop so roleplay utterances no longer merely appear in the transcript. The GM can answer, and a relevant PNJ/PJ IA can react, while preserving the current turn owner and avoiding unwanted action-budget spend.

## Implemented

- Added `state.conversationLoop` with `lastBeat`.
- Non-mechanical roleplay utterances now trigger a GM reaction.
- Addressed or scene-relevant NPC/AI actors can produce a response line.
- Added provider-aware generation through existing role fault containment:
  - `gm_presenter`;
  - `npc_director`;
  - `companion_director`.
- Added deterministic fallback lines when no provider is configured.
- Added endpoint:
  - `POST /api/play/sessions/{session_id}/conversation/continue`.
- Exposed `conversationLoop` through:
  - `/view`;
  - `/sync`;
  - `turnLoop.conversationLoop`.
- Added table UI button:
  - `Faire répondre MJ/PNJ`.
- Table turn card displays the last GM/PNJ conversational beat.

## Files touched

- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo_static/table.html`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`
- `docs/jdr_living_conversation_reaction_loop_guide.md`
- `docs/jdr_lab_notebook.md`
- `tests/test_v260_living_conversation_reaction_loop.py`

## Validation

```bash
/usr/bin/python3 -m py_compile branch_demo/providers.py branch_demo/ai_launch_plan.py branch_demo/router.py branch_demo/engine.py branch_demo/content.py main.py tests/test_v260_living_conversation_reaction_loop.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/memory-studio.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py tests/test_v247_game_loop_creation_turns_end_and_wiring.py tests/test_v249_poor_embedding_summary_grep_fallback.py tests/test_v250_provider_stability_party_code_and_launch_ambience.py tests/test_v251_launch_progress_real_generation_truth.py tests/test_v252_async_preparation_launch_worker.py tests/test_v253_async_preparation_connector_consolidation.py tests/test_v254_provider_recovery_first_scenario_plan.py tests/test_v255_provider_budgets_npc_opening_branching.py tests/test_v256_provider_streaming_preparation_contract.py tests/test_v257_provider_streaming_ui_and_table_transition.py tests/test_v258_jdr_backend_only_install_launcher_and_table_transition.py tests/test_v259_turn_loop_player_table_conductor.py tests/test_v260_living_conversation_reaction_loop.py
```

Result:

```text
37 passed
```

## Limits

- No Playwright browser QA.
- Conversation streaming is not yet wired.
- Social information extraction remains roll-gated by design before the NPC commits to consequential disclosure.
