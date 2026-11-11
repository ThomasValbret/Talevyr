# LangSuite JDR demo branch — v106 table dice, browser voice bridge, and scene sketches

## Pass scope

This pass focused on play-surface credibility rather than broad new abstraction:

- add a visible **table dice tray** with backend-authoritative manual rolls
- add a bounded **browser voice bridge** for dictation and optional GM read-aloud
- add persistent **scene sketch cards** rendered as retro SVG tableau snapshots
- keep the hidden-engine / project / session seams intact

## What became real

### 1. Visible table dice

The play shell now exposes:

- free formula input (`1d20+1`, `2d6`, etc.)
- label input (`attack`, `search`, etc.)
- quick buttons for `d20` and `2d6`
- a rendered dice tray showing the rolled dice and total
- recent table-roll history

The roll is backend-authoritative through `POST /api/play/sessions/{id}/roll` and is persisted into the session state.

### 2. Browser voice bridge

The live play shell now exposes:

- browser dictation into the action textarea
- a stop button
- optional GM read-aloud via browser speech synthesis
- status feedback in the play panel

This is intentionally implemented as a browser bridge, not falsely claimed as universal provider-native audio.

### 3. Scene sketch gallery

The session now stores a bounded `sceneSketches` gallery containing SVG scene cards.

The backend renders an initial tableau on campaign bootstrap, and can capture more through:

- manual capture in the UI
- automatic capture on some major beats (first decisive move, momentum shift, danger spike, status change, key gear swing)

The shell now renders:

- the latest sketch prominently
- a gallery of the recent scene sketches

### 4. Hidden-engine truth was extended, not replaced

The hidden graph / hidden plan now explicitly include:

- `dice_table`
- `scene_sketch_artist`
- `voice_bridge`

This keeps the branch truthful: the play shell is not “just themed UI”, it is an alternate UX layer over explicit hidden-engine responsibilities.

## Files changed

- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo/router.py`
- `static/play.html`
- `static/play-assets/play.css`
- `static/play-assets/play.js`
- `tests/test_v106_table_dice_voice_and_sketches.py`

## Validation

### Automated

```bash
PYTHONPATH=. pytest -q \
  tests/test_v103_jdr_demo_branch.py \
  tests/test_v104_jdr_campaign_prep_and_slots.py \
  tests/test_v105_hidden_graph_assets_and_slots.py \
  tests/test_v106_table_dice_voice_and_sketches.py \
  tests/test_v94_branch_seam_and_installer.py \
  tests/backend_session_workspace_smoke.py
```

Result: **19 passed**.

### Manual smoke

Validated against a running app instance:

- `GET /play` → 200
- `GET /api/play/catalog` → 200
- `POST /api/play/bootstrap` → 200
- `POST /api/play/sessions/{id}/roll` → 200
- `GET /api/play/sessions/{id}/scene-sketch` → 200

## Honest limitations

- browser voice is real, but provider-native audio orchestration is **not** broadly claimed here
- scene sketches are deterministic SVG tableau cards, not full AI illustration generation
- no live multiplayer synchronized dice board yet
- no streaming voice conversation loop with VAD / interruptions / provider handoff
- no true image-model scene generation pipeline yet

## Best next pass

- optional provider-backed transcription / TTS where the chosen local stack truly supports it
- campaign journal linking sketch captures, GM turns, and save slots
- richer sketch motifs keyed by scene assets and scenario landmarks
- shared multiplayer-visible dice / sketch events if and when collaboration truth is ready
