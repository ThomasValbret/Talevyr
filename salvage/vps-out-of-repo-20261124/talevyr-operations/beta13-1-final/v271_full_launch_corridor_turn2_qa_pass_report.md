# v271 — Full launch corridor QA to turn 2

## Scope

This pass adds an automated QA corridor for the tabletop RPG demo path:

**provider → lobby → préparation → in_play → tour 2**

The scenario follows a realistic launch with:

- provider validation before game creation;
- staged launch;
- 1 human player and 1 AI player;
- random character option selection for `simpleCharacterProfile`;
- player vote path for `adversityMode`;
- lobby join, votes and ready state;
- first async preparation/generation tick;
- transition to `in_play`;
- first live turn intersection between play output and generation/regie work;
- continuation until round 2.

## Main QA findings

- The correct manager phase transition endpoint is `/api/play/sessions/{sessionId}/lobby/advance`.
- Provider validation and bootstrap token reuse remain functional for the AI GM path.
- Async preparation correctly blocks the launch if provider generation is malformed or incomplete; with valid provider JSON, `forceComplete` reaches `done` and unlocks `in_play`.
- A roleplay utterance is intentionally not a turn-consuming action. It can trigger MJ/PNJ streaming, conversation-loop output, hidden/regie computation and table-buffer events while keeping the same active actor.
- Reaching round 2 requires a mechanical action, roll resolution, AI advance, or explicit skip after the speech-only beat.
- Legal player actions must be read from `turnLoop.turnOrder[*].legalActionIds`; hardcoding an action such as `search` can produce a correct 422 when that actor does not currently have that action.
- Table buffer events remain visible as genuine table beats and do not expose provider/generation internals.

## Files added

- `tests/test_v271_full_launch_corridor_turn2_qa.py`
- `docs/jdr_full_launch_corridor_turn2_qa_guide.md`
- `v271_full_launch_corridor_turn2_qa_pass_report.md`

## Validation

Targeted validation command:

```bash
pytest -q \
  tests/test_v268_turn_compute_amortization_and_hidden_regie.py \
  tests/test_v269_live_turn_streaming_mj_pnj.py \
  tests/test_v270_table_buffer_events_and_low_load_regie.py \
  tests/test_v271_full_launch_corridor_turn2_qa.py
```

Expected result after this pass: all targeted tests pass.

## Remaining limits

- This is an API-level corridor test, not a full browser/Playwright UI test.
- It uses a deterministic fake provider. It verifies provider wiring and recovery contracts, not real Ollama/OpenAI latency.
- It does not yet cover the complete visual state transitions of the lobby/table frontend.
