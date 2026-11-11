# v110 — Non-monolithic GM structure + human substitution support

## Summary

This pass makes the AI GM architecture less monolithic in a way that is real in code, not just described in prose.
The table can still experience a unified GM voice, but the hidden engine now makes it more explicit that world, campaign, rules, perception, NPC direction, companion direction, narration, and table-facing presentation are separate responsibilities.

It also adds a first practical human-substitution path:
- a human can take over the presenter role,
- while backend-authoritative mechanics remain authoritative,
- and while NPC/rules/support prompts remain available as a bounded assist bundle.

## What changed

### 1. Director stack clarified

`branch_demo/director_stack.py`
- director stack version bumped to `director_stack_v2`
- per-role controller defaults added
- memory planes added per role
- `supportsHumanSubstitution` added
- `facadeRole` added (`gm_presenter`)
- `controllerSummary` added
- human-substitution-sensitive `handoffSurface` added

This keeps the GM non-monolithic at the functional level while preserving a unified façade at the table level.

### 2. Human GM assist bundle

`branch_demo/engine.py`
- prompt dossier now materializes:
  - `gmAssistPrimer`
  - `presentationPolicy`
  - `rulesCueCards`
  - `npcPromptKits`
  - `companionPromptKits`
- custom prompt bundle now supports `npcPromptOverrides` and `humanGmNotes`
- debug preview now exposes the assist-oriented prompt surfaces
- new public session accessor:
  - `get_human_gm_assist_bundle(session_id)`

This is especially useful for:
- `human_facilitated`
- `human_gm_ai_team`
- `co_gm_ai_support`

### 3. Hidden engine truth updated

`branch_demo/engine.py`
- hidden engine plan bumped to `play_hidden_engine_plan_v5`
- hidden play graph bumped to `hidden_play_graph_v5`
- `gm_assist_bundle` is now an explicit node in the hidden graph/plan
- human-presenter-assisted active mode is made explicit

### 4. API surface

`branch_demo/router.py`
- added `GET /api/play/sessions/{id}/gm-assist`

### 5. UI shell

`static/play.html`
`static/play-assets/play.js`
- new GM assist panel in `/play`
- fetches and renders the session GM assist bundle
- auto-refreshes for human/co-GM modes

## Validation

Ran:

```bash
PYTHONPATH=. pytest -q \
  tests/test_v110_human_gm_substitution_and_prompt_kits.py \
  tests/test_v109_director_stack_world_campaign_and_private_views.py \
  tests/test_v108_character_assets_compatibility_and_sync.py \
  tests/test_v107_multiplayer_worlds_and_character_studio.py \
  tests/test_v106_table_dice_voice_and_sketches.py \
  tests/test_v105_hidden_graph_assets_and_slots.py \
  tests/test_v104_jdr_campaign_prep_and_slots.py \
  tests/test_v103_jdr_demo_branch.py \
  tests/test_v94_branch_seam_and_installer.py \
  tests/backend_session_workspace_smoke.py
```

Result:
- **37 tests passed**
- **1 warning** (`python_multipart`, non-blocking)

Manual smoke:
- `/play` → 200
- `/api/play/bootstrap` in `human_gm_ai_team` mode → 200
- `/api/play/sessions/{id}/gm-assist` → 200
- `/api/play/sessions/{id}/debug` → 200

## Honest limitations

- The director stack is still not a fully parallel multi-provider orchestration fabric.
- Human substitution is strongest at the presenter/support level for now, not yet as a full live control console.
- The GM assist panel is useful and real, but still mostly a JSON/debug-style operational surface rather than a polished GM dashboard.
- NPCs remain best handled through GM mediation policies; there is not yet a full per-NPC live control board.

## Best next pass

- turn the GM assist bundle into a more ergonomic live GM dashboard
- allow per-role provider/model overrides from the UI
- add a true live NPC control surface for human GM modes
- expose more seat-private information in the UI without breaking mediation rules
