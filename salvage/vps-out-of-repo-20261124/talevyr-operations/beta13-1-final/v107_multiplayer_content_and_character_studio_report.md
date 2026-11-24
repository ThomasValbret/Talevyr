# LangSuite JDR Demo Branch — v107 pass report

## Pass goal

Extend the bounded JDR demo branch without mutating trunk semantics:
- strengthen local multiplayer truth,
- widen the built-in universe/rules shelf,
- add a separate character studio,
- allow zero-human / AI-heavy table starts,
- and preserve the hidden-engine approach.

## Repository truth reused

Still reused, not replaced:
- `projects` + `sessions` persistence substrate
- branch overlay / module-library content seam
- FastAPI app + static shell routing
- hidden play shell over the existing repository
- provider path already used by the branch for local-model-first play

Still intentionally untouched:
- compiler / authored editor runtime family
- graph-editor trunk UX as the primary play surface
- DB model family beyond branch payload additions
- general trunk product definitions

## Main implemented changes

### 1. Expanded built-in content bank
Added new built-in worlds:
- `sunfall_realms_high_fantasy`
- `grimreach_old_world`
- `voidfront_transhuman`
- `imperium_night_sector`
- `black_lodge_mythos`
- `velvet_nocturne_court`

Added new rulesets:
- `rapid_d6`
- `investigator_d100`

Added new cast packs:
- `sunfall_adventuring_band`
- `void_ops_cell`
- `night_sector_retinue`
- `velvet_coterie`

Added new scenarios:
- `vault_under_sapphire_way`
- `breach_at_burn_scar`
- `hive_choir_silence`
- `the_blood_ledger`

### 2. GM / table-mode expansion
Catalog now exposes bounded GM modes:
- `ai_gm`
- `co_gm_ai_support`
- `human_gm_ai_team`
- `human_facilitated`
- `all_ai_table`

Bootstrap now allows:
- `humanPlayers` from 0 to 6
- `aiPlayers` from 0 to 6
- all-AI tables in a bounded way
- human-GM with AI-team starts

### 3. Character studio
Added a separate page:
- `/character-studio`

Added backend routes:
- `GET /api/play/character/options`
- `POST /api/play/character/generate`

Added branch module:
- `branch_demo/characters.py`

What the studio does now:
- lists world/rules-compatible archetypes
- generates balanced player / AI / NPC rosters
- produces deterministic SVG portrait sketches
- derives rules-family stat views
- exports rosters back to campaign studio through local browser storage

### 4. Campaign studio integration
The campaign studio now supports:
- importing latest character-studio export
- pasting explicit player / AI / NPC roster JSON
- automatic balanced roster generation when explicit rosters are absent

### 5. Branch-side user library
Added a bounded branch-side user library for:
- worlds
- rulesets
- casts
- scenarios

Added route:
- `POST /api/play/library/{kind}`

The loader is tolerant of malformed old user-library files and reconstructs missing module metadata rather than crashing the whole catalog.

### 6. AI table advancement
Added route:
- `POST /api/play/sessions/{id}/advance-ai`

This allows bounded automatic advancement for AI / NPC-controlled turns, especially useful for:
- `all_ai_table`
- `human_gm_ai_team`

### 7. Rules support widened
The hidden engine now handles:
- `d20_light`
- `edge_2d6`
- `rapid_d6`
- `investigator_d100`

This affects:
- initiative formula selection
- auto-roll generation
- success/failure band resolution
- support-turn resolution

## Files added

- `branch_demo/characters.py`
- `branch_demo_content/worlds/sunfall_realms_high_fantasy.json`
- `branch_demo_content/worlds/grimreach_old_world.json`
- `branch_demo_content/worlds/voidfront_transhuman.json`
- `branch_demo_content/worlds/imperium_night_sector.json`
- `branch_demo_content/worlds/black_lodge_mythos.json`
- `branch_demo_content/worlds/velvet_nocturne_court.json`
- `branch_demo_content/rulesets/rapid_d6.json`
- `branch_demo_content/rulesets/investigator_d100.json`
- `branch_demo_content/casts/sunfall_adventuring_band.json`
- `branch_demo_content/casts/void_ops_cell.json`
- `branch_demo_content/casts/night_sector_retinue.json`
- `branch_demo_content/casts/velvet_coterie.json`
- `branch_demo_content/scenarios/vault_under_sapphire_way.json`
- `branch_demo_content/scenarios/breach_at_burn_scar.json`
- `branch_demo_content/scenarios/hive_choir_silence.json`
- `branch_demo_content/scenarios/the_blood_ledger.json`
- `static/character-studio.html`
- `static/play-assets/character-studio.js`
- `tests/test_v107_multiplayer_worlds_and_character_studio.py`

## Files modified

- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo/router.py`
- `main.py`
- `static/play.html`
- `static/play-assets/play.js`

## Validation

Executed:

```bash
PYTHONPATH=. pytest -q \
  tests/test_v103_jdr_demo_branch.py \
  tests/test_v104_jdr_campaign_prep_and_slots.py \
  tests/test_v105_hidden_graph_assets_and_slots.py \
  tests/test_v106_table_dice_voice_and_sketches.py \
  tests/test_v107_multiplayer_worlds_and_character_studio.py \
  tests/test_v94_branch_seam_and_installer.py \
  tests/backend_session_workspace_smoke.py
```

Result:
- 25 tests passed

## Honest limitations

Still not overclaiming:
- remote multiplayer robustness is not proven
- the all-AI table is bounded autoplay, not a full autonomous campaign engine
- character exports are browser-mediated, not yet a full account-level shared asset system
- portrait sketches are deterministic SVGs, not model-generated artwork
- the user library is branch-side JSON storage, not a fully permissioned authoring CMS
- universe/rules compatibility is broadened, but not deeply enforced at every combinatorial edge

## Best next pass

Strong next steps would be:
1. make character exports first-class branch assets instead of browser-only exchange
2. add compatibility hints / warnings between worlds, cast packs, scenarios, and rulesets
3. add richer player-sheet state (XP, wounds, load, conditions with timers)
4. add bounded networked hotseat / local-multiplayer synchronization truth if the repo can honestly support it
5. make hidden-graph debug show character studio and AI-table nodes explicitly inside the editor-side inspection surface
