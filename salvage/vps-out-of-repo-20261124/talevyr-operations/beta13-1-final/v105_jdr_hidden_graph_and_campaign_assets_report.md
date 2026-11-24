# LangSuite JDR demo branch — v105 hidden graph, campaign assets, slots, and prep shelf

## Scope of this pass

This pass stayed repository-constrained and branch-bounded.
It did **not** create a second runtime family or a second persistence model.
It extended the existing JDR demo seam using:

- existing `projects` + `sessions` persistence,
- existing branch/module overlay logic,
- existing runtime settings + prompt-strip composition,
- existing FastAPI/static shell routing,
- and the existing local-provider-first path.

## What is now real

### 1. Hidden play graph is materially inspectable

The hidden play loop now has a structured graph artifact persisted in both:

- session state (`state.hiddenEngineGraph`)
- project payload (`branchDemo.hiddenEngineGraph`)

This graph includes:

- bootstrap
- turn intake
- backend rules referee
- narrator layer
- GM writer
- AI companion ring
- NPC pressure ring
- persistence/save-slot layer

It is intentionally **not** the default player-facing surface.
But it is now available for debug/editor-side inspection as a truthful branch artifact.

### 2. Campaign asset library is persisted

Inline custom content is no longer only ephemeral setup text.
When inline assets are used at bootstrap, they are captured into:

- `branchDemo.assetLibrary`
- `state.assetLibrary`

Supported captured asset families in this pass:

- worlds
- rulesets
- casts
- scenarios
- prompt bundles

This gives the branch a bounded persistence seam for authored campaign material without inventing a new storage subsystem.

### 3. Save slots are now more usable

The branch now supports:

- slot listing
- loading a specific slot
- overwriting an existing slot name cleanly
- slot metadata exposure in debug and play UI

New routes:

- `GET /api/play/sessions/{session_id}/slots`
- `POST /api/play/sessions/{session_id}/load-slot`

### 4. Rules/mechanics are slightly deeper and still backend-authoritative

Added/measured in this pass:

- actor conditions (`wounded`, `broken`, `shaken`)
- inventory item-use detection from live action text
- bounded item effects (progress / threat / healing / consumption)
- initiative out-of-order detection note
- slightly more policy-shaped companion behavior
- NPC pressure metadata includes policy/exposure hints

This remains intentionally light, but it is now more clearly mechanical rather than merely narrative.

### 5. Campaign studio is more practical

The setup side now includes a **local prep shelf** in browser storage.
This allows the user to:

- save a named prep draft
- reload a draft into the campaign studio
- delete drafts

This is intentionally local and lightweight.
It improves branch usability without adding server-side authoring complexity prematurely.

### 6. Play shell exposes branch-specific inspection surfaces

The play shell now shows or can refresh:

- save slots
- asset library
- hidden graph artifact
- full debug payload

This still keeps the player-facing runtime distinct from the graph editor.

## File-level changes

### Backend

- `branch_demo/engine.py`
  - hidden graph artifact generation
  - campaign asset capture
  - save slot listing/loading helpers
  - asset-library endpoint backing helpers
  - inventory use effects
  - actor conditions
  - richer companion/NPC policy details

- `branch_demo/router.py`
  - added routes for slots, slot loading, and asset library

### Content

- `branch_demo_content/casts/frontier_company.json`
- `branch_demo_content/casts/noir_crew.json`
- `branch_demo_content/scenarios/watchtower_relic.json`
- `branch_demo_content/scenarios/debt_ledger.json`

These now include a bit more gameplay-facing policy/inventory support.

### Player-facing UI

- `static/play.html`
  - prep shelf
  - slot list
  - asset library view
  - hidden graph view

- `static/play-assets/play.js`
  - local prep draft persistence
  - slot loading
  - asset/graph/debug refresh logic

- `static/play-assets/play.css`
  - small UI extensions for the new sections

### Tests

- `tests/test_v103_jdr_demo_branch.py`
  - widened accepted branch type to include v3

- `tests/test_v105_hidden_graph_assets_and_slots.py`
  - new tests for hidden graph persistence
  - asset library persistence
  - slot listing/loading
  - item-use + healing/consumption behavior

## Validation

### Automated

Run:

```bash
PYTHONPATH=. pytest -q \
  tests/test_v103_jdr_demo_branch.py \
  tests/test_v104_jdr_campaign_prep_and_slots.py \
  tests/test_v105_hidden_graph_assets_and_slots.py \
  tests/test_v94_branch_seam_and_installer.py \
  tests/backend_session_workspace_smoke.py
```

Result:

- **15 passed**

### Extra smoke

Checked successful 200 responses for:

- `GET /play`
- `GET /api/play/catalog`
- `GET /api/play/sessions/{sid}/slots`
- `GET /api/play/sessions/{sid}/assets`
- `GET /api/play/sessions/{sid}/debug`
- `POST /api/play/sessions/{sid}/action`

## Honest limitations

Still not overclaimable:

- hidden graph is inspectable, but not yet a first-class editor panel inside trunk UI
- campaign asset library is persisted at project/session level, but not yet a full reusable global authored library before bootstrap
- browser prep shelf is local-only, not multi-user shared
- multi-LLM hidden orchestration is still represented as graph/plan/prompt decomposition, not yet executed as separate concurrent providers
- rules are deeper than before, but still far from a complete tabletop engine
- remote multiplayer is still not claimed

## Best next pass

The strongest next pass would be:

1. expose the hidden graph artifact through an editor-side bounded debug pane,
2. allow persisted campaign assets to be reselected directly in pre-bootstrap studio,
3. deepen item/rule handling into explicit tags/conditions/equipment classes,
4. make companion/NPC policy packs user-selectable per campaign,
5. add a compact campaign journal / recap layer based on session history.
