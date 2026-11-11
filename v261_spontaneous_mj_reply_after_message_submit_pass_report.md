# Pass report — v261 spontaneous MJ reply after message submit

## Goal

Make the MJ respond automatically when a player or AI player submits an in-scene message/intervention, with the response shaped by the content of that message.

## Implemented

- Added deterministic message content signals:
  - question detection;
  - direct address;
  - quoted speech;
  - social pressure;
  - concrete action;
  - chosen response route.
- Added `message_submit_reaction_v1` frame.
- Added `state.lastMessageSubmitReaction`.
- Added `lastResolution.spontaneousReply` for:
  - non-mechanical roleplay messages;
  - mechanical action resolutions;
  - roll-gated social/information attempts.
- Changed the automatic conversation trigger from generic `utterance` to explicit `message_submit`.
- Preserved the manual `/conversation/continue` endpoint as a separate continuation tool.
- Exposed the spontaneous frame through `/view` and `/sync`.
- Updated the table card copy to identify automatic replies after message submit.

## Behavior

- A normal roleplay line to a PNJ produces:
  - player line;
  - MJ reaction;
  - PNJ/PJ IA answer when relevant.
- A social question that should not receive a free answer produces:
  - MJ arbitration / roll-gated pause;
  - no fake PNJ disclosure.
- A PJ IA action produced by `advance-ai` records its MJ consequence as an automatic reply to an AI message submit.

## Files touched

- `branch_demo/engine.py`
- `branch_demo_static/play-assets/table.js`
- `docs/jdr_spontaneous_mj_reply_after_message_submit_guide.md`
- `docs/jdr_lab_notebook.md`
- `tests/test_v261_spontaneous_mj_reply_after_message_submit.py`

## Validation

```bash
python3 -m py_compile branch_demo/engine.py branch_demo/router.py main.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/memory-studio.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py tests/test_v247_game_loop_creation_turns_end_and_wiring.py tests/test_v249_poor_embedding_summary_grep_fallback.py tests/test_v250_provider_stability_party_code_and_launch_ambience.py tests/test_v251_launch_progress_real_generation_truth.py tests/test_v252_async_preparation_launch_worker.py tests/test_v253_async_preparation_connector_consolidation.py tests/test_v254_provider_recovery_first_scenario_plan.py tests/test_v255_provider_budgets_npc_opening_branching.py tests/test_v256_provider_streaming_preparation_contract.py tests/test_v257_provider_streaming_ui_and_table_transition.py tests/test_v258_jdr_backend_only_install_launcher_and_table_transition.py tests/test_v259_turn_loop_player_table_conductor.py tests/test_v260_living_conversation_reaction_loop.py tests/test_v261_spontaneous_mj_reply_after_message_submit.py
```

Result:

```text
40 passed
```

## Not done

- No Playwright browser QA.
- No token streaming during live turns yet.
- No fully provider-backed autonomous dialogue planner; this pass strengthens the event contract and fallback behavior.
