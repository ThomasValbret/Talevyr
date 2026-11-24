# JDR — frontend authoring trunk decoupling and node-config/store load shedding guide

## Goal

v204 removed several heavy closed-by-default surfaces from the initial frontend entry.

After that pass, the next remaining weakness was no longer an overlay or a side panel.
It was the **authoring trunk itself**.

The strongest remaining issue was:

- the active canvas still pulled too much node-configuration detail too early,
- especially through `CustomNode` and `store.ts`.

v205 adds a bounded split so the authoring shell keeps only the node metadata it truly needs on first paint,
while the heavier node field-editor schema is deferred.

## What v205 actually changes

## 1. Node configuration is no longer treated as one undifferentiated eager block

The frontend now distinguishes between:

### `nodeConfigCore.ts`

Used for the main authoring/runtime shell:

- labels
- icons
- categories
- colors
- handles
- default params
- lightweight runtime/editor flags

### `nodeFieldSchemas.ts`

Used for the heavier editing surface:

- `fields`
- `advancedFields`
- provider option lists
- rich form schema details

### `nodeValidationMeta.ts`

Used by validation/store logic when only a tiny required-field summary is needed.

### `nodeConfig.ts`

Kept as a full compatibility/source surface.
It still exposes the full literal node definitions, but the eager authoring trunk no longer has to rely on it.

## 2. `CustomNode` is now split into shell vs editor body

The eager `CustomNode.tsx` still owns what the live canvas really needs immediately:

- node shell
- handle rendering
- runtime state chips
- semantic/help chrome
- selection and hover behavior

The heavier editable form body moved into:

- `CustomNodeFieldEditor.tsx`

This body is loaded through a real dynamic import.

So the practical behavior is now:

- the node shell can render immediately,
- the heavier editor schema is fetched separately,
- and empty/very-light first entry no longer pays that cost upfront.

## 3. `store.ts` no longer needs the whole field schema for ordinary startup work

The store now relies on lighter metadata surfaces for the cases that do not require the full editor schema.

This matters because the store is part of the hot startup path.

The important truth is not that the store became small.
It did not.

The truthful improvement is:

- the store now depends less often on the all-in-one node editor registry.

## Why this is a real improvement

The improvement is real because the build now emits a dedicated lazy chunk for the node editor body:

- `CustomNodeFieldEditor-*.js`

and the main entry drops from about:

- `387.78 kB`

(after v204)

to about:

- `346.67 kB`

(after v205)

That is not a total architecture rewrite.
But it is a real load-shedding improvement in the authoring corridor.

## What v205 does not claim

v205 does **not** claim that:

- the canvas is now route-like or fully modular,
- the store is now small,
- the whole node system is dynamically pluggable,
- or the authoring shell can be unloaded independently of the graph runtime.

Important eager costs remain:

- React Flow and the visible canvas shell
- `store.ts`
- `Toolbar`
- node shell/status/help rendering
- always-visible editor chrome

## Trade-offs

## 1. `nodeConfig.ts` still exists as a full literal source surface

This is deliberate.

A first version turned it into a thin wrapper,
which would have been fine for runtime imports,
but it broke source-oriented tests and weakened inspectability.

So the pass keeps two truths at once:

- lighter active imports for startup,
- preserved literal source-of-truth surface for inspection/tests.

## 2. Graphs that open with many visible nodes will still fetch the node editor chunk early

This is expected.

The point is not that node editing vanishes.
The point is that the initial app entry no longer *bakes* the full editor schema into the first chunk.

So v205 improves **when** the cost is paid,
not whether node editing exists.

## 3. Validation still remains structurally centralized in the store

The store now uses lighter validation metadata,
but the validation corridor itself is still concentrated there.

So this pass improves coupling,
not the full validation architecture.

## Result after v205

The frontend loading corridor is now more honest and more layered:

- v202: build-level chunk partitioning
- v204: lazy-loading for closed-by-default panels and panel bodies
- v205: lighter authoring trunk, with node shell separated from node field-editor schema

That sequence matters.

v205 is the first pass that improves the **default editor trunk** itself,
not just the panels around it.

## Remaining structural weakness after v205

The next strongest frontend weakness after v205 was the always-visible authoring shell itself:

- `Toolbar`
- the still-large store surface
- always-visible graph/runtime navigation chrome
- and other shell-level helpers that remained eagerly present even before deeper editing began.

That corridor was then addressed in the bounded v206 pass:

- runtime path chrome moved to a lazy `RuntimePathOverlay`
- toolbar-only overlays such as `SettingsShell` and compile/validation banners were deferred

After v206, the remaining weakness is no longer the obvious overlay split.
It is the density of the visible shell and its store-fed chrome.
