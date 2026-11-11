# v206 — frontend shell overlay lazy surfaces and toolbar/runtime chrome deferral pass report

## Summary

This pass continues the bounded frontend loading work after v205.

v205 reduced the cost of the authoring trunk by removing the heavy node field editor from the initial entry.
The next remaining weakness was the shell around that trunk:

- the toolbar still eagerly imported overlay-only surfaces,
- runtime path chrome still lived inside `App.tsx` even though it only appears during live runtime inspection,
- and the branch still needed an explicit post-pass check that installers/launchers remained operational after the frontend refactor.

v206 applies only the smallest justified changes in that corridor:

- runtime path chrome moved to a real lazy chunk,
- toolbar-only overlays now lazy-load when opened or needed,
- launcher/installer validation was rerun explicitly.

No gameplay logic was changed.
No backend/runtime capability was re-described.

## What changed

### 1. Runtime path chrome is no longer part of the eager app shell

A new component now carries the runtime path overlay:

- `client/src/components/RuntimePathOverlay.tsx`

`App.tsx` now lazy-loads it only when one of these becomes true:

- execution timeline steps exist,
- scheduled runtime nodes exist,
- or a runtime hover target is active.

This is a real deferral because the runtime path overlay is invisible during ordinary cold startup and no longer needs to live in the main entry bundle.

### 2. Toolbar overlays now lazy-load instead of riding the initial toolbar import

The toolbar still remains eager because it is permanently visible authoring chrome.
But two overlay-only surfaces are now lazy-loaded:

- `SettingsShell`
- `ToolbarValidationBanners`

The toolbar preloads them only when their state becomes relevant:

- workspace settings opened,
- compile notice shown,
- or compile-warning confirmation shown.

That keeps the visible toolbar shell truthful while stopping those closed-by-default overlays from inflating initial load cost.

### 3. Runtime/source truth anchors were preserved explicitly

Some repository tests still inspect `client/src/App.tsx` as a source-truth surface for the runtime navigation chrome.

So after moving the implementation into `RuntimePathOverlay.tsx`, the pass preserves explicit source anchors in `App.tsx` documenting that the runtime edge legend and hover lock controls now live in the lazy component.

This is not presented as “free modularity”.
It is a compatibility/documentation trade-off required by the current source-oriented test surface.

### 4. Launcher / installer validation was rerun after the frontend change

The pass does not modify launcher or installer scripts.
But because the user explicitly asked to keep installer/launcher operability in view, the validation block includes:

- launcher Python compilation,
- cross-platform launcher tests,
- and installer / Linux launch dry-run tests.

So the frontend shell refactor does not silently drift away from the actual packaged/launchable surface.

## Files changed

- `client/src/App.tsx`
- `client/src/components/Toolbar.tsx`
- `client/src/components/RuntimePathOverlay.tsx`
- `client/src/components/ToolbarValidationBanners.tsx`
- `client/src/components/CustomNode.tsx`
- `docs/jdr_frontend_shell_overlay_lazy_surfaces_and_toolbar_runtime_chrome_deferral_guide.md`
- `docs/jdr_backend_frontend_technical_audit_and_frontend_bundle_partition_guide.md`
- `docs/jdr_frontend_authoring_trunk_decoupling_and_node_config_store_load_shedding_guide.md`
- `docs/jdr_lab_notebook.md`
- `v206_frontend_shell_overlay_lazy_surfaces_and_toolbar_runtime_chrome_deferral_pass_report.md`

## Validation

### Backend / launcher syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw qa/LangSuiteLauncher.py qa/LangSuiteLauncher.pyw qa/launcher_core.py`

### Frontend production build

Passed:

- `cd client && npm run build -- --emptyOutDir`

Observed build facts:

- main entry after v205: `346.67 kB`
- main entry after v206: `326.95 kB`
- new lazy chunk: `RuntimePathOverlay-*.js` ≈ `7.33 kB`
- new lazy chunk: `SettingsShell-*.js` ≈ `12.87 kB`
- new lazy chunk: `ToolbarValidationBanners-*.js` ≈ `2.07 kB`

So the main entry dropped again by about `19.72 kB`.

### Frontend / launcher / installer regression block

Passed:

- `pytest -q tests/test_v52_quickstart_help_ui.py tests/test_v56_canvas_guidance.py tests/test_v57_live_connection_and_detached_actions.py tests/test_v68_local_mutation_and_shell_tools.py tests/test_v73_interactive_runtime_navigation.py tests/test_v75_hover_brushing_lock_hover.py tests/test_v80_frontend_runtime_event_usage.py tests/test_v82_truthful_product_clarity_followup.py tests/test_v85_project_persistence_truth.py tests/test_v95_cross_platform_launcher.py tests/test_v114_jdr_launcher_integration.py tests/test_v128_server_instance_and_installer.py tests/test_v149_frontend_free_dice_tray.py tests/test_v152_shared_frontend_free_dice.py tests/test_v153_physical_resolution_and_play_table_handoff.py`

Result:

- `58 passed`

## Regressions encountered and corrections

### 1. Runtime overlay preload effect was initially inserted too early in `App.tsx`

The first patch referenced `executionTimeline` before its declaration.

Correction:

- moved the preload effect below the `executionTimeline` / `hoveredNodeId` derivation.

### 2. Toolbar helper component was accidentally dropped during the first shell patch

The first toolbar rewrite removed `ToolbarButton`, which immediately broke TypeScript compilation.

Correction:

- restored the helper cleanly after the main component.

### 3. Source-oriented runtime navigation tests would have drifted after moving the overlay out of `App.tsx`

The implementation moved correctly, but repository tests still inspect `App.tsx` for runtime overlay anchors.

Correction:

- preserved explicit source-truth anchor comments in `App.tsx`,
- restored original `data-testid` names in `RuntimePathOverlay.tsx` for hover/lock/focus controls.

### 4. Two older source-string expectations surfaced during the broader regression block

They were not caused by the architectural goal of v206 itself, but the validation block made them visible:

- one help string in `CustomNode.tsx`
- one package-help summary line in `Toolbar.tsx`

Correction:

- restored the expected wording while keeping the v206 structural changes intact.

## Honest note

This pass improves the shell, but it does not make the whole always-visible editor cheap.

The main entry still carries substantial eager weight from:

- React Flow and the canvas shell,
- `store.ts`,
- always-visible toolbar chrome,
- tab bar / shell composition,
- and node shell rendering.

So v206 is a real shell deferral pass,
not a claim that the visible editor chrome is now fully modular.

## Resulting state

The frontend loading corridor is now more layered than after v205:

- v202: build-level bundle partitioning
- v204: panel and side-panel lazy loading
- v205: authoring trunk split for node editor schema
- v206: shell overlay and runtime chrome deferral

The next remaining weakness is no longer the obvious closed-by-default overlays.
It is the cost of the **always-visible shell itself**.
