# LangSuite v103 — tabletop / JDR demo branch first playable slice

## Scope

This pass does **not** redefine trunk and does **not** add a second runtime family.
It adds a **bounded JDR demo branch slice** on top of existing LangSuite truths:

- existing `projects` + `sessions` persistence,
- existing module-library / branch-overlay seam from v93/v94,
- existing provider-contract metadata,
- existing static SPA serving path,
- and existing FastAPI app/router structure.

## Reused repository truths

### Reused directly

- `db/projects.py` + `db/sessions.py`
  - the play branch stores game continuity in the **existing project/session substrate**.
- `core/schemas.py`
  - module-library entries remain validated through the existing bounded `ModuleLibraryEntry` schema.
- `core/prompt_strips.py`
  - GM prompt composition reuses the real prompt-strip/subagent resolution logic.
- `core/provider_contracts.py`
  - play setup surfaces local-model-first provider options from the existing provider contract layer.
- v94 branch seam
  - the new content bank is intentionally implemented as **branch-overlay modules** rather than a speculative parallel engine contract.

### Intentionally left untouched

- graph compiler semantics,
- runtime truth/event semantics for the editor runner,
- artifact kind taxonomy,
- main editor UX,
- package/export truth,
- trunk mode contracts.

## Added branch slice

### Player-facing overlay

A distinct `/play` route now serves a **retro tabletop shell** instead of the graph editor.
It provides:

- session bootstrap,
- local-model configuration,
- turn submission,
- quick dice rolls,
- session resume,
- progress/threat clocks,
- cast display,
- transcript display.

### Bounded content bank

Added `branch_demo_content/` with bounded, incrementable JSON packs for:

- worlds,
- rulesets,
- cast packs,
- starter scenarios.

Each pack carries a `module` payload using the **existing branch-overlay module seam**.
Those module entries can be materialized into runtime prompt strips / subagent prompts / runtime context without adding a new core artifact family.

### Hidden orchestration path

Bootstrap creates a **real LangSuite project row** and **real LangSuite session row**.
The project stores:

- `artifactType: graph`,
- `executionProfile: langgraph_async`,
- `projectMode: langgraph`,
- `runtimeSettings` derived from the selected branch-overlay modules,
- bounded `branchDemo` metadata.

The session stores the playable state in the existing `workspace_state` column.

This is therefore a **hidden play runtime over the existing substrate**, not a second persistence system.

### Real mechanics

Implemented real mechanics in backend code:

- explicit `/roll XdY+M` parsing,
- automatic action-based dice resolution,
- `d20_light` ruleset,
- `edge_2d6` ruleset,
- outcome bands,
- visible progress/threat clocks,
- bounded GM consequence guidance.

### AI GM path

Primary mode is `ai_gm`.

- If a local provider + model is configured, the backend attempts a **real provider-backed GM call** via:
  - Ollama native chat API,
  - OpenAI-compatible local endpoints (LM Studio / llama.cpp / compatible servers).
- If no model is configured or provider call fails, the system falls back to a **deterministic bounded GM** so the slice remains playable and testable.

### Human-facilitated bounded secondary mode

A bounded `human_facilitated` mode is also present.
It does **not** fake AI narration; it emits a GM baton / consequence handoff using the same real mechanics.

## Main files added

- `branch_demo/content.py`
- `branch_demo/module_runtime.py`
- `branch_demo/providers.py`
- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo_content/worlds/*.json`
- `branch_demo_content/rulesets/*.json`
- `branch_demo_content/casts/*.json`
- `branch_demo_content/scenarios/*.json`
- `static/play.html`
- `static/play-assets/play.css`
- `static/play-assets/play.js`
- `tests/test_v103_jdr_demo_branch.py`

## Main files changed

- `main.py`
  - includes the new play router,
  - mounts play assets,
  - serves `/play`.

## Validation

### Automated

- `PYTHONPATH=. pytest -q tests/test_v103_jdr_demo_branch.py tests/test_v94_branch_seam_and_installer.py tests/backend_session_workspace_smoke.py`
- result: **9 passed**

### Manual smoke

Real FastAPI startup plus HTTP requests validated:

- `/api/play/catalog`
- `/play`
- `/api/play/bootstrap`
- `/api/play/sessions/{id}/action`

Result: **manual_smoke_ok**

## Honest limitations

This pass does **not** claim:

- public graph-runner execution of the play loop,
- remote multiplayer robustness,
- deep rules correctness for arbitrary systems,
- voice / drawing,
- polished party-sheet authoring,
- campaign-scale world simulation,
- or merge-ready trunk product direction changes.

The current slice is intentionally:

- branch-specific,
- bounded,
- local-first,
- and honest about fallback behavior.

## Recommended next pass

1. Add a hidden authored graph shell that mirrors the play orchestration phases more explicitly.
2. Add save-slot / campaign naming and clearer resume UX.
3. Expand rules packs through bounded contracts (initiative, harm, inventory, scene tags).
4. Add optional editor-side inspection of the hidden play project for debugging without making it the default play surface.
5. Add richer AI companion/NPC turn policies while keeping mechanics authoritative in backend code.
