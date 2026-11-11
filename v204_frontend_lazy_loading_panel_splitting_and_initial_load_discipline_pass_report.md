# v204 — frontend lazy-loading, panel splitting, and initial load discipline pass report

## Summary

This pass performs the next bounded frontend priority identified by v202:

- inspect which UI surfaces are still loaded too early,
- implement real lazy-loading where it is justified,
- keep runtime truth intact,
- and document what still remains structurally eager.

No gameplay logic was changed.
No backend corridor was reopened.
No fake “frontend modularization” claim is made.

## What was inspected first

The pass first inspected the actual frontend loading corridor called out in the prompt:

- `client/src/store.ts`
- `client/src/components/StatePanelContent.tsx`
- `client/src/nodeConfig.ts`
- `client/src/components/RunPanel.tsx`
- `client/src/App.tsx`
- `client/src/components/SidePanelSystem.tsx`
- `client/src/components/ProjectManager.tsx`
- `client/src/components/CollabPanel.tsx`

## Honest findings

### 1. App shell still imported closed-by-default surfaces too early

`App.tsx` eagerly imported:

- `RunPanel`
- `ProjectManager`
- `CollabPanel`

Even though all three are closed by default.

That meant the initial entry bundle still paid for code that was not immediately needed.

### 2. Side panel composition still forced eager panel-body imports

`SidePanelSystem.tsx` eagerly imported:

- `BlocksPanelContent`
- `DebugPanelContent`
- `StatePanelContent`

This made the panel system itself a central eager composition point.

The strongest real win here was `StatePanelContent`, because it is both large and closed by default.

### 3. The authoring trunk is still structurally eager

The pass confirmed that some large surfaces cannot honestly be described as solved:

- `client/src/store.ts`
- `client/src/nodeConfig.ts`
- graph authoring runtime in the main editor shell
- node rendering/configuration corridor

These still sit on the startup path through active canvas behavior.

So the pass targeted the **closed-by-default surfaces** first, not the deeper authoring trunk.

## What changed

### 1. New explicit lazy-loading helper

Added:

- `client/src/lazyWithPreload.ts`

This keeps dynamic imports explicit and readable while also allowing bounded preload calls when a panel is being opened.

### 2. App-level overlays now lazy-load

`App.tsx` now lazy-loads:

- `RunPanel`
- `ProjectManager`
- `CollabPanel`

These modules are only loaded when their corresponding open flags become true.

### 3. Side-panel bodies now lazy-load

`SidePanelSystem.tsx` no longer eagerly imports the panel bodies.

It now lazy-loads:

- `BlocksPanelContent`
- `DebugPanelContent`
- `StatePanelContent`

The side-panel shell itself remains eager and truthful:

- tabs still exist,
- panel placement still works,
- drag/drop logic still works,
- sizing logic still works.

Only the heavy bodies were split.

### 4. Bounded preload behavior added

To avoid unnecessary interaction lag, the pass also adds bounded preloading:

- app overlays preload when their open flag becomes true,
- side-panel bodies preload when already-open panels are known,
- and panel bodies also preload on first tab interaction.

This keeps the code explicit and avoids hidden background behavior.

### 5. Project manager truth block restored explicitly

`ProjectManager.tsx` now reuses `ProjectPersistenceTruthBlock` again, which keeps the existing project persistence truth surface intact and preserves the related test expectations.

## Files changed

- `client/src/App.tsx`
- `client/src/components/SidePanelSystem.tsx`
- `client/src/components/ProjectManager.tsx`
- `client/src/lazyWithPreload.ts`
- `docs/jdr_backend_frontend_technical_audit_and_frontend_bundle_partition_guide.md`
- `docs/jdr_frontend_lazy_loading_panel_splitting_and_initial_load_discipline_guide.md`
- `docs/jdr_lab_notebook.md`
- `v204_frontend_lazy_loading_panel_splitting_and_initial_load_discipline_pass_report.md`

## Build impact

### Before v204

Production build after v202 bundle partitioning but before real lazy-loading:

- `index` — `598.08 kB`

### After v204

Current production build observed:

- `index` — `387.78 kB`
- `RunPanel` — `44.98 kB`
- `StatePanelContent` — `94.03 kB`
- `BlocksPanelContent` — `36.55 kB`
- `DebugPanelContent` — `14.28 kB`
- `ProjectManager` — `13.50 kB`
- `CollabPanel` — `5.26 kB`

The main entry chunk is now below Vite’s 500 kB warning threshold.

That is a real and inspectable startup improvement.

## Validation

### Frontend production build

Passed:

- `cd client && npm run build`

Observed split chunks include:

- `RunPanel-*.js`
- `StatePanelContent-*.js`
- `BlocksPanelContent-*.js`
- `DebugPanelContent-*.js`
- `ProjectManager-*.js`
- `CollabPanel-*.js`

### Selected frontend / UI regression block

Passed:

- `pytest -q tests/test_v73_interactive_runtime_navigation.py tests/test_v80_frontend_runtime_event_usage.py tests/test_v85_project_persistence_truth.py tests/test_v149_frontend_free_dice_tray.py tests/test_v152_shared_frontend_free_dice.py tests/test_v153_physical_resolution_and_play_table_handoff.py`

Result:

- `22 passed`

## Regressions encountered and corrections

### 1. Existing project persistence truth test failed after the first patch cycle

The lazy-loading work itself was fine, but `tests/test_v85_project_persistence_truth.py` exposed that `ProjectManager.tsx` no longer reused the shared `ProjectPersistenceTruthBlock` surface expected by the truth-layer tests.

Correction:

- reintroduced `ProjectPersistenceTruthBlock` inside `ProjectManager.tsx`
- preserved the project persistence truth wording surface while keeping the lazy-loading changes

### 2. No backend/runtime truth regression was introduced

This pass stayed entirely on frontend loading composition.

No backend payload shape was changed.
No runtime capability claim was changed.

## Honest note

This pass materially improves initial frontend load, but it does **not** solve the deeper authoring-trunk coupling.

Still eager on the startup path:

- `store.ts`
- `nodeConfig.ts`
- canvas/runtime authoring shell
- node rendering/configuration corridor

Also, `BlocksPanelContent` is now split into its own chunk, but because the blocks panel is open by default it is still loaded almost immediately in the normal user path.

So the truthful statement is:

- v204 removes several clearly avoidable eager loads,
- but it does not yet decouple the heavy authoring trunk.

## Resulting state

The frontend now has:

- real lazy-loading for closed-by-default heavyweight surfaces,
- panel-level splitting instead of fully eager panel-body composition,
- bounded preload behavior,
- a materially smaller main entry chunk,
- and unchanged runtime truth.

## Next structural weakness identified

The next frontend weakness is no longer the obvious modal/panel eager-loading problem.

It is now the startup cost of the authoring trunk itself, especially the coupling around:

- `store.ts`
- `nodeConfig.ts`
- graph canvas composition
- default-open authoring surfaces

## Recommended next pass title

**v205 — frontend authoring trunk decoupling and node-config/store load shedding**
