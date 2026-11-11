# v259 — Turn loop player-table conductor pass report

## Summary

This pass continues the live game loop after the table handoff. It adds a compact turn-loop conductor to the backend and exposes it on `/table` so players can see who holds the turn, what is blocking the next step, and which actions are available without returning to the launch cockpit.

## Implemented

- Added backend `turnLoop` frame:
  - active actor;
  - active seat/display name;
  - viewer seat/actor relation;
  - pending rolls;
  - reaction window;
  - required next step;
  - turn order;
  - allowed skip / AI advance / reaction skip booleans.
- Exposed `turnLoop` in:
  - `/view`;
  - `/sync`.
- Added explicit skip endpoint:
  - `POST /api/play/sessions/{session_id}/turn/skip`.
- Added `/table` section:
  - **Tour de jeu**;
  - turn order strip;
  - `Faire avancer IA/PNJ`;
  - `Passer mon tour`;
  - `Passer la réaction`.
- The frontend disables these controls unless the backend says they are valid.
- Added test coverage for:
  - backend frame;
  - sync exposure;
  - skip endpoint;
  - table controls presence.

## Validation

```text
python -m py_compile branch_demo/engine.py branch_demo/router.py main.py
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/memory-studio.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v247_game_loop_creation_turns_end_and_wiring.py tests/test_v258_jdr_backend_only_install_launcher_and_table_transition.py tests/test_v259_turn_loop_player_table_conductor.py
```

Result:

```text
7 passed
```

## Limits

No browser Playwright QA was run. The pass improves turn-loop operability and table clarity, but it does not yet add a live SSE stream for in-play turn events or a full human-GM moderation panel.
