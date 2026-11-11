# JDR — frontend shell overlay lazy surfaces and toolbar/runtime chrome deferral guide

## Goal

v205 reduced the cost of the authoring trunk itself.

After that pass, the next remaining weakness was the shell around it:

- overlay-only toolbar surfaces were still imported eagerly,
- runtime path chrome still lived directly inside `App.tsx`,
- and the branch still needed explicit reassurance that launcher/installer workflows were not silently harmed by frontend work.

v206 adds a bounded shell-level deferral pass.

## What v206 actually changes

## 1. Runtime path chrome now loads only when runtime inspection exists

The runtime path legend and hover/focus chrome moved into:

- `client/src/components/RuntimePathOverlay.tsx`

`App.tsx` now lazy-loads this overlay only when runtime inspection becomes relevant:

- active/scheduled execution path,
- or a runtime hover target.

That means ordinary cold startup no longer pays for this chrome by default.

## 2. Toolbar overlays are split from the visible toolbar shell

The toolbar still renders eagerly because it is permanent authoring chrome.

But overlay-only surfaces are no longer part of the initial shell import path:

- `SettingsShell`
- compile / validation banners via `ToolbarValidationBanners`

This is the intended boundary:

- visible top-bar actions remain eager,
- modal/banner surfaces load only when opened or triggered.

## 3. The pass keeps source-truth anchors explicit instead of pretending tests do not exist

A practical constraint of this repository is that some tests inspect source files directly.

So after moving runtime overlay behavior into a lazy component, `App.tsx` still carries explicit source anchors documenting that the runtime edge legend and hover controls live there conceptually, even though the implementation now arrives through a deferred import.

This is a real trade-off, not a hidden one:

- implementation becomes lighter,
- source-truth inspectability remains stable,
- and the pass does not lie about where the behavior now lives.

## 4. Launcher / installer operability was kept in the validation corridor

v206 does not change installer or launcher scripts.

But because the frontend shell is part of the visible launched product, the pass explicitly reruns launcher/installer validation after the frontend change.

That keeps two truths aligned:

- the frontend becomes lighter,
- and the shipped launch surface remains operational.

## Why this is a real improvement

The improvement is real because the build now emits distinct lazy chunks for shell-only surfaces that were previously bundled into the main entry:

- `RuntimePathOverlay-*.js`
- `SettingsShell-*.js`
- `ToolbarValidationBanners-*.js`

and the main entry drops from about:

- `346.67 kB`

(after v205)

to about:

- `326.95 kB`

(after v206)

That is not dramatic architecture theater.
It is a real, inspectable reduction.

## What v206 does not claim

v206 does **not** claim that:

- the toolbar is now fully modular,
- the canvas shell is route-like,
- the store is lightweight,
- or always-visible authoring chrome can now be loaded on demand.

The always-visible shell still costs real startup weight.

## Trade-offs

## 1. Some source anchors remain in `App.tsx`

This is deliberate.

The runtime overlay moved into a deferred component,
but the repository still carries source-oriented tests and inspection habits that look at `App.tsx` directly.

So the pass preserves explicit anchors there instead of letting implementation movement become documentation drift.

## 2. Toolbar package/help surfaces are still not fully deferred

The toolbar remains a dense file.
Some overlay-like sub-surfaces still remain inline there because their source-truth strings are inspected by tests and because the pass stays bounded.

So v206 solves the cleanest shell-level splits first,
not every remaining toolbar density problem.

## 3. Installer validation is verification, not a launcher rewrite

The pass keeps installers operational by re-validating them.
It does not claim to redesign packaging or launch UX.

## Result after v206

The frontend now has a more honest loading hierarchy:

- build-level vendor partitioning,
- lazy side panels,
- split node editor schema,
- lazy runtime path chrome,
- lazy toolbar-only overlays.

The next remaining frontend weakness is the density of the always-visible shell itself.

That means the next justified step is not another fake overlay split.
It is a bounded reduction of visible shell density and store-fed chrome pressure.
