# LangSuite JDR demo branch — v112 AI MJ regie widgets pass

## Scope

This pass removed the JSON-first feel from the player-facing GM regie workflow while preserving the core design constraint:

- the MJ remains an AI-driven facade,
- the hidden MJ logic remains decomposed by role,
- UI controls do not collapse that stack back into a single monolithic human-operated prompt.

## What changed

### Player-facing /play shell

The `/play` shell now exposes structured widgets instead of raw JSON editors for the main MJ-facing controls:

- AI director runtime workshop during campaign preparation
- live GM regie controls during play
- live NPC regie form during play
- private seat-view inspection summary
- human-readable GM assist bundle cards

Raw JSON is no longer the primary surface for:

- director stack preparation
- director runtime updates
- NPC live overrides

A raw regie artifact remains available only as a secondary debug surface.

### Backend truth surfaces

Catalog now exposes UI-safe director metadata:

- `directorRoles`
- `runtimeAllocationModes`
- `npcMediationModes`

GM regie bundle now exposes:

- `gmMode`
- `facadeRole`
- `controllerSummary`
- `runtimeControls`

This lets the UI remain structured and branch-truthful without hardcoding the whole orchestration model as ad hoc frontend assumptions.

## Files changed

- `branch_demo/director_stack.py`
- `branch_demo/content.py`
- `branch_demo/engine.py`
- `static/play.html`
- `static/play-assets/play.css`
- `static/play-assets/play.js`
- `tests/test_v111_gm_regie_runtime_and_private_views_ui.py`
- `tests/test_v112_regie_widgets_and_ai_mj_console.py`

## Validation

Executed:

```bash
python -m py_compile branch_demo/*.py main.py api/*.py db/*.py core/*.py
node --check static/play-assets/play.js
PYTHONPATH=. pytest -q \
  tests/test_v112_regie_widgets_and_ai_mj_console.py \
  tests/test_v111_gm_regie_runtime_and_private_views_ui.py \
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

- 42 tests passed
- 1 non-blocking warning (`python_multipart`)

## Honest limitations

- Character roster editing is still JSON-oriented in some advanced prep paths.
- World/rules/scenario authoring still retains JSON-heavy advanced paths.
- Role-runtime hot unload remains an orchestration/runtime-level truth, not a backend-agnostic guarantee of physical model eviction.
- GM regie is now widgetized, but still relatively operator-facing rather than fully polished as a rich tabletop console.

## Best next pass

- Replace remaining JSON-heavy prep islands (rosters, custom packs) with bounded authoring widgets.
- Add runtime cost/latency hints per role.
- Add richer visual widgets for NPC pacing, density, and mediation policy.
- Push private seat views further toward a multi-client local play experience.
