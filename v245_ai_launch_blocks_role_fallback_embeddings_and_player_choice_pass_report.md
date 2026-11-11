# v245 — AI launch blocks, role fallback, embeddings, and player-choice delegation

## Summary

This pass reconstructs the requested v245 work from the available v244 archive.

The normal AI-GM launch surface now exposes a real AI launch plan instead of a single opaque provider/model pair. The host can keep one validated generalist AI, add specialized AI slots, declare memory/embedding preferences, and mark the AI configuration as player-discussable without making the table depend on every planned AI being present.

## Main changes

### 1. AI launch blocks in the setup UI

When `gmMode = ai_gm`, the setup surface shows a **Configuration IA du MJ** section with:

- primary AI role, defaulting to `all · MJ généraliste`;
- estimated power tier;
- optional hyperparameters block;
- secondary specialized AI slots;
- player-discussion checkbox;
- launch plan summary.

Secondary AI slots include:

- provider;
- endpoint / base URL;
- API key environment variable;
- model;
- specialized role;
- estimated power;
- optional hyperparameters;
- a real provider test button.

### 2. Backend launch-plan contract

Added:

- `branch_demo/ai_launch_plan.py`

It normalizes launch slots and computes:

- configured slots;
- validated slots;
- planned but missing slots;
- explicit role assignments;
- fallback roles;
- effective role assignments;
- strongest generalist slot;
- normalized embedding plan.

### 3. Role fallback rule

The fallback rule is explicit:

```text
API / haute capacité > local B élevé > local B moyen > local B faible > inconnu
```

If specialized AI roles are absent, invalid, or unconfigured, they do not stop the table. The strongest available generalist carries uncovered roles.

### 4. Primary AI role now reaches the backend

The primary AI role is not just a UI label. The frontend sends the full `aiLaunchSlots` array, including `primary_ai`; the router uses that slot to preserve selected roles and hyperparameters while still enforcing the validated provider token for the main AI-GM path.

### 5. Embedding / memory declaration block

Added a launch-time memory/embedding block with:

- enabled flag;
- memory mode;
- embedding provider;
- embedding model;
- retrieval mode;
- top K;
- chunk size.

This remains a declarative, non-blocking launch contract. It does not pretend to be a complete mandatory RAG pipeline.

### 6. Director-stack bridging

The AI launch plan can be converted into the existing director-stack routing request:

- provider pool;
- per-role slot routing;
- provider/model hints per role.

This lets the new launch UI feed the deeper runtime routing contract without making the frontend expose a graph/cockpit.

### 7. Player-choice delegation marker

The setup now carries `aiSelectionDelegatedToPlayers` into the backend plan. This marks that AI configuration was discussed/delegated to players without yet implementing a full player-side provider vote system.

## Files changed

- `branch_demo/ai_launch_plan.py`
- `branch_demo/router.py`
- `branch_demo/engine.py`
- `branch_demo/content.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py`
- `docs/jdr_ai_launch_blocks_role_fallback_embeddings_and_player_choice_guide.md`
- `docs/jdr_lab_notebook.md`
- `v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice_pass_report.md`

## Validation

Passed:

- `/usr/bin/python3 -m py_compile branch_demo/providers.py branch_demo/ai_launch_plan.py branch_demo/router.py branch_demo/engine.py branch_demo/content.py main.py`
- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py`
  - result: `6 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py tests/test_v242_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook.py tests/test_v243_ai_mj_provider_join_token_and_setup_truth.py tests/test_v244_launch_gate_provider_validation_waiting_room_and_identity.py tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py`
  - result: `26 passed`

## Honest notes

- Browser visual QA was not performed.
- Secondary AI validation is available through a per-slot test button, but launch still only hard-requires the primary AI-GM validation token.
- The embedding block is declarative and non-blocking; it does not yet instantiate a full vector store or retrieval pipeline.
- Player discussion of AI configuration is marked in the backend plan, but player-side voting on providers/models is not yet implemented.

## Next weakness

The next pass should perform the browser corridor QA and tighten transitions:

```text
provider validated → create button unlocked → generation locked → waiting room → votes/chat → character creation or first scene
```
