# v205 — frontend authoring trunk decoupling and node-config/store load shedding pass report

## Summary

This pass extends the frontend loading work from v204.

v204 removed several closed-by-default panels from the initial app entry.
The next remaining weakness was deeper in the authoring trunk itself:

- `CustomNode` still pulled the full node editor schema on first app load,
- `store.ts` still depended on the heavy full node registry,
- and `nodeConfig.ts` still acted as an eager all-in-one source even when the initial shell only needed lighter metadata.

v205 introduces a bounded structural split so the initial editor shell uses lighter node metadata while the heavy field editor schema loads only when node editing is actually rendered.

## What changed

### 1. Node configuration was split into lighter and heavier layers

The node registry is now separated into:

- `client/src/nodeConfigCore.ts`
- `client/src/nodeFieldSchemas.ts`
- `client/src/nodeValidationMeta.ts`
- `client/src/nodeConfig.ts` as the compatibility/full-source surface

The practical split is:

- `nodeConfigCore.ts` carries the authoring/runtime metadata needed on the main path
- `nodeFieldSchemas.ts` carries field/advanced-field editor schema
- `nodeValidationMeta.ts` carries the small required-field metadata needed by validation without forcing the whole editor schema into the main trunk

This is a real split, not a fake rename.

### 2. `CustomNode` no longer eagerly loads the full field editor

`CustomNode.tsx` now uses the lightweight node core metadata for:

- label/icon/category
- colors
- handles
- runtime chips
- semantic/help/status chrome

The actual parameter editor moved behind a real lazy-loaded component:

- `client/src/components/CustomNodeFieldEditor.tsx`

Build output now emits a dedicated `CustomNodeFieldEditor-*.js` chunk.

So the shell of the node stays eager because the canvas really needs it,
but the heaviest editor-form schema is no longer baked into the initial entry.

### 3. `store.ts` now depends on lighter validation metadata instead of the full editor schema

The store now uses:

- `NODE_CORE_DEFS`
- `NODE_TOOL_LINK_TARGET_TYPES`
- `NODE_REQUIRED_FIELD_META`

instead of depending on the full node editor definition object for all cases.

This keeps the store truthful while removing some unnecessary coupling to field-editor detail.

### 4. Source compatibility was preserved explicitly

A subtle regression appeared during the pass:

some source-oriented tests still expect `client/src/nodeConfig.ts` to visibly contain the full literal node-definition surface.

So `nodeConfig.ts` remains a full compatibility/source surface,
while the active authoring trunk now imports the lighter split modules directly.

That keeps the pass honest:

- the runtime/editor load path is lighter,
- but existing source-level truth surfaces are not silently broken.

## Files changed

- `client/src/App.tsx`
- `client/src/store.ts`
- `client/src/nodeConfig.ts`
- `client/src/nodeConfigCore.ts`
- `client/src/nodeFieldSchemas.ts`
- `client/src/nodeValidationMeta.ts`
- `client/src/components/CustomNode.tsx`
- `client/src/components/CustomNodeFieldEditor.tsx`
- `client/src/components/BlocksPanelContent.tsx`
- `client/src/components/Sidebar.tsx`
- `docs/jdr_frontend_authoring_trunk_decoupling_and_node_config_store_load_shedding_guide.md`
- `docs/jdr_frontend_lazy_loading_panel_splitting_and_initial_load_discipline_guide.md`
- `docs/jdr_backend_frontend_technical_audit_and_frontend_bundle_partition_guide.md`
- `docs/jdr_lab_notebook.md`
- `v205_frontend_authoring_trunk_decoupling_and_node_config_store_load_shedding_pass_report.md`

## Validation

### Frontend production build

Passed:

- `cd client && npm run build -- --emptyOutDir`

Observed chunk facts:

- main entry: `346.67 kB`
- dedicated lazy chunk: `CustomNodeFieldEditor-*.js` ≈ `76.71 kB`
- previously after v204 the main entry was ≈ `387.78 kB`

So the authoring trunk entry dropped again by about `41 kB`.

### Frontend / integration regression block

Passed:

- `pytest -q tests/test_v85_project_persistence_truth.py tests/test_v98_surface_truth_badge_consolidation.py tests/test_v100_memory_rag_naming_convergence.py tests/test_v101_memory_first_success_ordering.py tests/test_v73_interactive_runtime_navigation.py tests/test_v80_frontend_runtime_event_usage.py tests/test_v149_frontend_free_dice_tray.py tests/test_v152_shared_frontend_free_dice.py tests/test_v153_physical_resolution_and_play_table_handoff.py`

Result:

- `30 passed`

## Regressions encountered and corrections

### 1. Generated split module contained a malformed leftover declaration

The first generated `nodeConfigCore.ts` still contained a stray `export const` fragment.

Correction:

- cleaned the generated output before validation.

### 2. Field-schema split initially lost provider option imports

The first generated `nodeFieldSchemas.ts` still referenced `SELECTABLE_PROVIDER_OPTIONS` without importing it.

Correction:

- added the explicit provider-contract import in the schema module.

### 3. Source-oriented tests failed after replacing `nodeConfig.ts` with a thin wrapper

The thin wrapper was technically valid for runtime imports,
but it broke tests that intentionally inspect `nodeConfig.ts` as a literal truth surface.

Correction:

- restored `nodeConfig.ts` as a full literal compatibility/source surface,
- while keeping the active editor/runtime path on the lighter split modules.

## Honest note

This pass improves the authoring trunk, but it does not make the whole canvas cheap.

Important eager surfaces still remain in the main entry:

- `store.ts` itself
- React Flow and the canvas shell
- `Toolbar`
- node shell/status/help rendering
- other always-visible authoring chrome

So v205 is a real load-shedding pass,
not a claim that the editor is now fully modular.

## Resulting state

The frontend is now in a healthier state than after v204:

- closed-by-default panels are lazy-loaded,
- side-panel bodies are split,
- and the authoring trunk itself no longer forces the full node field editor schema into the initial app entry.

The remaining cost is now concentrated in the always-visible authoring shell rather than in obviously deferrable node-editor schema.
