# LangSuite JDR Demo Branch — v108 Pass Report

## Scope of this pass

This pass focused on four grounded extensions to the existing JDR demo branch:

1. turning Character Studio exports into first-class branch-side character roster assets,
2. adding advisory compatibility warnings across world / ruleset / cast / scenario selection,
3. thickening actor sheets with equipment, wounds, persistent conditions, and progression,
4. improving local multiplayer truth from passive hotseat toward explicit local table synchronization.

The pass stayed additive and reused the existing branch seams:
- `projects` + `sessions` persistence,
- `branchDemo` payload extensions,
- the existing `/play` shell,
- the existing hidden-engine graph/state model,
- and the existing local-provider-first runtime path.

No second runtime family or parallel persistence model was introduced.

## What is now real

### 1. First-class character asset library

Character Studio rosters can now be saved as branch-side assets and reused during campaign bootstrap.

Implemented surfaces:
- built-in roster library under `branch_demo_content/character_rosters/`
- user roster library under `branch_demo_content/user_library/character_rosters/`
- API list/save endpoints
- campaign bootstrap support via `characterAssetId`

This allows:
- selecting a prepared roster instead of only ad hoc inline JSON,
- shipping starter parties per universe,
- and treating character exports as reusable branch assets rather than ephemeral browser state.

### 2. Advisory compatibility warnings

A compatibility evaluator now scores and warns on the selected mix of:
- world,
- ruleset,
- cast,
- scenario,
- and some session configuration choices.

These warnings are intentionally advisory rather than blocking, so cross-genre play remains possible. The system currently flags:
- tone mismatch,
- rules-tone tension,
- empty-table risks,
- and high-NPC-density friction under human GM modes.

### 3. Thicker actor sheets

Actors now persist richer sheet data:
- wounds,
- equipment (`equipped` / `bag`),
- inventory synchronized from equipment,
- persistent conditions,
- progression (`level`, `xp`, `advances`),
- and richer descriptive fields such as archetype/look/species/portrait.

Mechanical consequences added in this pass:
- harm creates wound entries,
- equipment items can be consumed from bag/equipped structures,
- condition refresh now reacts to wound count and harm,
- successful play grants XP,
- resolved scenes can grant bonus XP.

### 4. Better local table synchronization

The branch remains honest: this is still local multiplayer, not proven remote/network multiplayer.

However, the local table model is now stronger than passive hotseat:
- session state contains `tableSync`,
- seats can be explicitly claimed/released,
- clients can refresh table sync state,
- revisions update on actions / dice / sketches,
- and the play shell exposes the table sync state.

This gives a clearer base for “multiple people around one local table / machine cluster” without pretending websocket-grade synchronization already exists.

### 5. Less deterministic / less coercive session behavior

A truth issue was removed in this pass:
- `all_ai_table` no longer silently fabricates an AI party when the user explicitly selected `0` AI players.

Now the branch behaves explicitly:
- either the user chooses at least one AI player,
- or imports an AI roster,
- otherwise bootstrap fails with a clear validation error.

This preserves user control and avoids hidden table mutation.

## Key file changes

### Added
- `branch_demo/character_assets.py`
- `branch_demo/compatibility.py`
- `branch_demo_content/character_rosters/sunfall_starter_party.json`
- `branch_demo_content/character_rosters/black_lodge_investigators.json`
- `tests/test_v108_character_assets_compatibility_and_sync.py`

### Modified
- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo/router.py`
- `main.py` (already routed, no major new surfacing beyond branch wiring already present)
- `static/play.html`
- `static/play-assets/play.js`
- `static/character-studio.html`
- `static/play-assets/character-studio.js`
- `tests/test_v107_multiplayer_worlds_and_character_studio.py`

## Validation

Executed:

```bash
PYTHONPATH=. pytest -q \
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
- **30 tests passed**
- **1 warning** (`PendingDeprecationWarning` from `python_multipart`, unrelated to branch behavior)

Also checked:
- clean repo state without test-created user-library artifacts,
- loader tolerance for user-library assets,
- bootstrap and sync behavior through the play routes.

## Important limitations kept honest

Still **not** claimed as done:
- robust remote multiplayer,
- websocket/live collaborative table runtime,
- deep long-campaign progression systems,
- fully constrained world/rules/cast/scenario compatibility enforcement,
- image-model-generated portraits,
- multi-LLM orchestration as an actually running split pipeline.

The branch now has a stronger local synchronized table and first-class character assets, but remains a bounded demonstration path.

## Best next pass

Most valuable next pass would be:
1. persist Character Studio exports directly into the same reusable asset UX from both `/character-studio` and `/play`,
2. expose compatibility warnings more visibly in preflight and bootstrap summaries,
3. deepen actor sheets with recovery / encumbrance / advancement choices,
4. move from seat claims + revision sync toward a clearer multi-client local sync loop,
5. start adding party / roster editing after campaign creation without requiring re-bootstrap.
