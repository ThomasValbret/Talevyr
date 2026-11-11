# JDR — frontend lazy-loading, panel splitting, and initial load discipline guide

## Goal

v202 reduced the main frontend bundle with build-time partitioning, but it deliberately did **not** add real runtime lazy-loading.

The next remaining frontend weakness was straightforward:

- several heavy surfaces were still imported by the app shell even when they were closed by default,
- side-panel content was still pulled through eager panel composition,
- and initial load still paid for editor/support UI that the user had not opened yet.

v204 adds **real lazy-loading at panel/modal level** without pretending that the whole frontend is now modular.

## What v204 actually changes

## 1. Closed-by-default heavyweight surfaces stop loading on initial app entry

The following app-level surfaces are no longer eagerly imported from `App.tsx`:

- `RunPanel`
- `CollabPanel`
- `ProjectManager`

They now load through explicit dynamic imports only when their corresponding store flags open them.

That means the initial app entry no longer pays for these modules when:

- the run drawer is closed,
- the collaboration panel is closed,
- and the project manager modal is closed.

## 2. Side-panel content no longer comes from a fully eager registry

`SidePanelSystem.tsx` used to import these panel bodies eagerly:

- `BlocksPanelContent`
- `DebugPanelContent`
- `StatePanelContent`

v204 replaces that with explicit lazy content modules.

The side-panel chrome itself stays eager:

- tab rails,
- drag/drop placement behavior,
- open/close behavior,
- sizing logic,
- placement state.

Only the **panel content bodies** are split.

This is important because it keeps the panel system truthful:

- the UI still knows which panels exist,
- but closed panels do not force their full content into the initial entry chunk.

## 3. Preload behavior stays explicit and bounded

v204 does not introduce hidden heuristics.

A tiny helper `lazyWithPreload(...)` is used so the code stays readable and the loading behavior remains inspectable.

The current preload behavior is intentionally simple:

- app-level overlays preload when their open flag becomes true,
- side-panel content preloads when a panel is already open,
- and side-panel content also preloads on the first panel tab interaction.

That keeps interaction lag bounded without forcing everything back into eager load.

## 4. Suspense fallbacks are present but intentionally lightweight

The pass adds small loading placeholders for:

- the run drawer,
- the collaboration panel,
- the project manager modal,
- and lazy side-panel bodies.

These fallbacks are intentionally plain.

This pass is about **initial load discipline**, not a visual redesign.

## What v204 does not claim

v204 does **not** claim that the frontend is now fully modular.

Important eager surfaces still remain:

- `client/src/store.ts`
- `client/src/nodeConfig.ts`
- `CustomNode`
- parts of the sidebar / graph authoring corridor
- React Flow authoring runtime

Those remain structurally central because the active canvas still depends on them.

So the truthful statement is:

- **some heavyweight closed-by-default surfaces are now lazy-loaded**,
- but the authoring trunk is still eager and still carries significant startup cost.

## Why the main bundle improves materially

Before v204, the build already had vendor partitioning from v202, but the app entry still pulled panel/modal code too early.

After v204, the production build emits separate chunks such as:

- `RunPanel`
- `ProjectManager`
- `CollabPanel`
- `StatePanelContent`
- `DebugPanelContent`
- `BlocksPanelContent`

and the main entry chunk drops from roughly:

- `598.08 kB`

to roughly:

- `387.78 kB`

The absolute size will drift with future edits, but the structural point is stable:

**the app entry no longer pays for several heavyweight surfaces before they are needed.**

## Honest trade-offs

## 1. Blocks panel is split, but not truly deferred in the user journey

`BlocksPanelContent` now lives in its own chunk, but the blocks panel is open by default.

So its code is no longer baked into the main entry chunk, yet it is still requested almost immediately on the normal first render path.

This still helps entry size and parse cost, but it is not the same thing as a rarely-open surface.

## 2. `StatePanelContent` remains coupled to the large editor/store corridor

The state panel is now lazy-loaded, which is a real win because it is closed by default.

But once opened, it still pulls through a dense corridor involving:

- store state,
- workspace helpers,
- execution timeline helpers,
- and memory-surface labeling.

So v204 improves *when* the cost is paid, not the total structural complexity of that panel.

## 3. `nodeConfig.ts` remains a central eager registry

This file is still eagerly reached by the main authoring corridor through:

- the store,
- the canvas,
- node rendering,
- and library/configuration surfaces.

v204 deliberately does not fake a solution here.

## 4. No routing claim is being made

This project still does not rely on a route-level split architecture for the main editor shell.

The splitting done here is **panel/modal-level**, which matches the real structure of the product.

## Files directly affected by the implementation

- `client/src/App.tsx`
- `client/src/components/SidePanelSystem.tsx`
- `client/src/components/ProjectManager.tsx`
- `client/src/lazyWithPreload.ts`

## Validation truths for this pass

The relevant validation for v204 is:

- frontend production build,
- confirmation that split chunks are actually emitted,
- selected frontend/UI regression tests,
- and honest documentation of what is still eager.

There is no claim here that a full browser interaction test suite now exists for every lazy-opened surface.

So the truthful validation posture is:

- the build proves real chunk splitting,
- regression tests stay green on selected UI corridors,
- and the remaining eager authoring trunk is documented rather than hidden.

## Remaining structural bottleneck after v204

The strongest frontend bottleneck is now less about obviously closed panels and more about the authoring trunk itself:

- `store.ts`
- `nodeConfig.ts`
- graph canvas composition
- and default-open library/editor surfaces.

So the next justified frontend pass is no longer “add any lazy-loading somewhere”.
It is more specifically:

**v205 — frontend authoring trunk decoupling and node-config/store load shedding**

That pass should stay bounded too:

- separate runtime-neutral metadata from heavier node configuration where possible,
- reduce eager dependence on the whole node registry,
- and only split the authoring trunk where the coupling is real and inspectable.


## Follow-up after v205

v205 extended the lazy-loading discipline into the authoring trunk itself.

What is now additionally true:

- the active editor shell no longer imports the full node field-editor schema through `CustomNode` on initial entry,
- `CustomNode` now loads its editor body through a dedicated `CustomNodeFieldEditor` lazy chunk,
- `store.ts` now consumes lighter validation metadata instead of the full field schema for ordinary startup work,
- and the main entry dropped again from about `387.78 kB` to about `346.67 kB`.

What remains true from v204:

- panel/modal lazy-loading is still real,
- the side-panel chrome remains eager by design,
- and the main bottleneck is now the always-visible editor shell rather than obviously closed panels.
