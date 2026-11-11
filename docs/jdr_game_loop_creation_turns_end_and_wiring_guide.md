# v247 — Game loop creation, turns, scene end, and wiring smoke

This pass adds a bounded end-to-end game-loop probe for the paper-first JDR branch.

## Product truth

The probe does not claim a production browser QA pass. It verifies the backend/API wiring and the static handoff routes used by the real UI corridor:

```text
creation → staged lobby → join/chat/vote/ready → first scene handoff → player/table surfaces → turns → scene end → save slot
```

## What is verified

The v247 smoke path verifies that:

- a staged table can be created without external LLM/API calls;
- the lobby starts in `world_vote` with the scene held as `staged`;
- `/play?session=...` serves the launch room before `in_play`;
- two players can join distinct seats with the join code;
- lobby chat, world vote, rules vote, and ready flags are wired;
- actions before `in_play` do not mutate the turn counter;
- the host can advance through `rules_vote`, `character_build`, `ready_check`, and `in_play`;
- `/play?session=...` redirects to `/player?session=...` once the table is in play;
- `/player` and `/table` remain reachable;
- player actions can progress through several real turns;
- pending roll requests and reaction windows are handled when they appear;
- the scene can reach a terminal `resolved` state;
- saving after the scene end creates a new session snapshot and slot.

## New QA surfaces

### Pytest smoke

```bash
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q --assert=plain -p no:cacheprovider tests/test_v247_game_loop_creation_turns_end_and_wiring.py
```

This uses FastAPI `TestClient` and an isolated temporary SQLite database at `/tmp/jdr_test_v247_game_loop.db`.

### Real HTTP smoke client

```bash
python qa/jdr_game_loop_smoke_client.py --base http://127.0.0.1:8000
```

This exercises the same route chain against a running backend. It uses a local stub provider and an empty model, so it does not require OpenAI, Ollama, LM Studio, llama.cpp, or any external endpoint.

## Boundaries

This pass does not add:

- Playwright/browser visual QA;
- a production lobby state machine;
- a session-level epilogue/credits endpoint;
- full provider/model voting by players;
- real embeddings/RAG instantiation.

The “end” verified here is a scene-level terminal state (`resolved`) plus save-slot snapshot, not a full campaign finale system.
