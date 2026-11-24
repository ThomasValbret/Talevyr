# LangSuite JDR demo branch — v104 campaign studio / prompt-dossier pass

## Scope of this pass

This pass continued the bounded JDR/demo branch rather than widening trunk.
The goal was to strengthen the playable slice already built in v103 by:

- moving prompt preparation fully **before** play,
- removing the need for any visible prompt-editing surface during active play,
- adding a **campaign studio** setup flow,
- introducing **prompt profile** library support,
- allowing **inline custom world/rules/cast/scenario/prompt bundle JSON** at bootstrap,
- generating **NPC prompt cards on the fly** during AI-GM preparation,
- strengthening the hidden-engine shape into a more explicit authored internal orchestration plan,
- adding **save slots**,
- enriching mechanics/state with **initiative / harm / inventory / scene tags**,
- and exposing a bounded **debug inspection** route for the hidden project without making the editor the play surface.

## Repository truth reused

This pass still reuses the same real LangSuite seams as v103:

- `projects` + `sessions` SQLite substrate
- module-library / branch-overlay seam from v93/v94
- `prompt_strips` resolution model
- provider contracts for local-first runtime selection
- FastAPI app + static play shell mounting

No new runtime family, no second persistence system, no new compiler rail.

## Main implementation changes

### 1. Campaign studio instead of visible play-time prompt editing

The `/play` setup surface is now a **campaign studio** with:

- campaign name
- initial save-slot name
- library picks for world / rules / cast / scenario
- inline JSON authoring for custom world / rules / cast / scenario
- prompt profile selection from a bounded library
- optional custom prompt bundle JSON
- prep notes
- local provider settings

Prompt work is done **before** the session starts.
There is no in-play prompt editing surface in the active play panel.

### 2. Prompt profile library

Added bounded prompt profile assets under:

- `branch_demo_content/prompt_profiles/structured_ai_gm.json`
- `branch_demo_content/prompt_profiles/grim_clockwork.json`

The backend now exposes these through `/api/play/catalog`.

### 3. Heavy AI-GM prompt dossier generation

At bootstrap, the backend now generates a `promptDossier` containing:

- `gmMasterPrompt`
- `narratorPrompt`
- `rulesPrompt`
- `npcDirectorPrompt`
- `companionDirectorPrompt`
- `scenarioFrame`
- prompt cards for AI companions
- prompt cards for active NPCs

The NPC prompt cards are synthesized **at campaign preparation time**, not edited live during play.

### 4. Hidden engine plan made more explicit

The backend now stores a `hiddenEnginePlan` describing an authored internal orchestration shape:

- scene bootstrap
- narrator
- rules arbiter
- NPC director
- companion conductor
- GM writer

This is still truthful: the live play loop remains one bounded backend-driven path, with deterministic backend authority over mechanics and an optional provider-backed GM writer.

### 5. Save slots

Added:

- `POST /api/play/sessions/{session_id}/save`

This creates a new persisted session snapshot under the same project and records it in branch-demo project metadata.

### 6. Mechanics/state enrichment

Rules/content/state now include or expose:

- initiative order
- harm tracking
- inventory
- scene tags
- companion support effects
- NPC pressure effects

The backend remains authoritative for dice, progress, threat, harm, initiative, and saves.

### 7. Hidden debug inspection

Added:

- `GET /api/play/sessions/{session_id}/debug`

This returns:

- hidden engine plan
- prompt dossier preview
- runtime module ids
- scene state
- turn order

This supports editor/debug visibility **without** making the editor the default play interface.

## Files changed

### Added

- `branch_demo_content/prompt_profiles/structured_ai_gm.json`
- `branch_demo_content/prompt_profiles/grim_clockwork.json`
- `tests/test_v104_jdr_campaign_prep_and_slots.py`
- `v104_jdr_campaign_studio_report.md`

### Modified

- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo_content/worlds/emberfall_low_fantasy.json`
- `branch_demo_content/worlds/noir_mirage_city.json`
- `branch_demo_content/rulesets/d20_light.json`
- `branch_demo_content/rulesets/edge_2d6.json`
- `branch_demo_content/casts/frontier_company.json`
- `branch_demo_content/casts/noir_crew.json`
- `branch_demo_content/scenarios/watchtower_relic.json`
- `branch_demo_content/scenarios/debt_ledger.json`
- `static/play.html`
- `static/play-assets/play.css`
- `static/play-assets/play.js`
- `tests/test_v103_jdr_demo_branch.py`

## Validation

### Automated

Executed:

```bash
PYTHONPATH=. pytest -q \
  tests/test_v103_jdr_demo_branch.py \
  tests/test_v104_jdr_campaign_prep_and_slots.py \
  tests/test_v94_branch_seam_and_installer.py \
  tests/backend_session_workspace_smoke.py
```

Result:

- 12 tests passed

### Route smoke

Verified with a live FastAPI TestClient run:

- `GET /play` → 200
- `GET /api/play/catalog` → 200
- `POST /api/play/bootstrap` → 200
- `POST /api/play/sessions/{id}/action` → 200
- `POST /api/play/sessions/{id}/save` → 200
- `GET /api/play/sessions/{id}/debug` → 200

## Honest limitations after this pass

Still intentionally bounded:

- the hidden engine plan is **descriptive and truthful**, but not yet exposed as a first-class editable hidden graph artifact in the editor
- AI GM still resolves through **one provider call** when a local model is configured, not a true multi-LLM concurrent orchestration runtime
- remote multiplayer is still not claimed
- no voice / drawing path
- no full combat subsystem, status effects, or long-campaign progression model yet
- custom inline content is campaign-scoped bootstrap input, not yet a persisted authoring library in the editor
- companion/NPC policy is more serious now, but still intentionally light and bounded

## Recommended next pass

Best next pass:

1. materialize the hidden engine plan as a real inspectable authored subgraph/debug artifact linked from the project
2. persist campaign-authored inline assets as optional branch-side module packs
3. deepen rules authority with explicit initiative phases / condition tracks / inventory use
4. make AI companion and NPC policies selectable by rules/profile
5. add a bounded campaign journal and recap generator for long-session continuity
