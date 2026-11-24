# JDR — backend/frontend technical audit and frontend bundle partition guide

## Goal

This pass does not introduce a new gameplay mechanic.

Its purpose is to audit the current technical state of the project across:

- backend runtime architecture,
- frontend build/runtime ergonomics,
- dependency hygiene,
- and the backend↔frontend integration surface.

The pass also applies a **small technical hardening** where the evidence is already clear and low-risk:

- frontend production bundle partitioning,
- and dependency remediation for the current Vite toolchain.

## What was actually inspected

### Backend

The audit focused on the execution-critical corridor rather than on cosmetic cleanup:

- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo/generation_manifest.py`
- `branch_demo/runtime_kernel.py`
- supporting runtime/state files around world, campaign, characters, and NPC logic.

The main conclusion is clear:

- the project is still structurally centered on a **large orchestration monolith** in `engine.py`.

That is not a correctness bug by itself.
But it is now the main technical concentration risk.

### Frontend

The audit focused on:

- `client/src/store.ts`
- `client/src/components/StatePanelContent.tsx`
- `client/src/nodeConfig.ts`
- `client/src/components/RunPanel.tsx`
- the Vite build configuration
- the dependency graph and production bundle output.

The frontend currently behaves correctly at build time, but it still pays a cost for loading too much too early.

## Concrete findings

## 1. Backend concentration risk

Current large backend files include approximately:

- `branch_demo/engine.py` — 16353 lines
- `branch_demo/npc_runtime.py` — 2044 lines
- `branch_demo/campaign_studio.py` — 1395 lines
- `branch_demo/characters.py` — 1144 lines
- `branch_demo/router.py` — 1064 lines
- `branch_demo/generation_manifest.py` — 954 lines

The strongest technical smell is not duplication in isolation.
It is **centralization of orchestration**:

- hidden prep runtime,
- intervention policy,
- MJ output contract,
- regie memory,
- pipeline payloads,
- and digest/debug output

all still converge through the same large engine surface.

That increases the cost of safe changes because each new corridor has many required wiring points.

## 2. Frontend state and panel concentration risk

Current large frontend files include approximately:

- `client/src/store.ts` — 2894 lines
- `client/src/components/StatePanelContent.tsx` — 2256 lines
- `client/src/nodeConfig.ts` — 2111 lines
- `client/src/components/RunPanel.tsx` — 1224 lines

This means the frontend is not primarily blocked by rendering correctness.
It is blocked by **state and configuration density**.

The practical consequences are:

- harder targeted refactors,
- larger hot-path imports,
- heavier initial bundle pressure,
- and more coupling between inspection UI, run UI, and store behavior.

## 3. Initial bundle pressure was real

Before partitioning the build, the main frontend JS chunk was about:

- `966.52 kB` minified

That is too large for a comfortable main-entry chunk.

The audit did not find any active `import()`-based lazy loading corridor in `client/src`, which explains why a large amount of UI/state code is still loaded eagerly.

## 4. Dependency hygiene issue was real but shallow

The frontend dependency audit initially reported high-severity issues in the Vite toolchain path.

After remediation, the resolved audit state is:

- `0 vulnerabilities`

This is a dependency hygiene improvement, not a gameplay/runtime redesign.

## What changed in this pass

## 1. Frontend bundle partitioning

`client/vite.config.ts` now uses explicit `manualChunks(...)` partitioning.

Current split strategy:

- `react-vendor`
- `xyflow-vendor`
- `icons-vendor`
- `vendor`

This keeps the change deliberately small and build-level only.
No React runtime behavior was rewritten.

## 2. Dependency remediation

The frontend dependency tree was refreshed through the current lockfile resolution path so that the build now runs on a clean audit state.

## 3. No risky architectural rewrite hidden inside the audit

This pass does **not** pretend to solve the monolith problem.
It documents it clearly and applies only low-risk hardening where the evidence is already strong.

## Observed effect on the frontend build

After bundle partitioning, the production build currently emits roughly:

- `index` main chunk — `598.08 kB`
- `react-vendor` — `142.95 kB`
- `vendor` — `101.06 kB`
- `xyflow-vendor` — `81.47 kB`
- `icons-vendor` — `43.02 kB`

This is materially better than the original single large main bundle.

However, the project still triggers the Vite warning for chunks over `500 kB`.
So the hard truth remains:

- bundle partitioning improved the frontend,
- but the main entry is still too heavy.

## What this pass deliberately did not do

This pass did **not**:

- split `store.ts` into domain stores,
- move large panel content behind lazy imports,
- redesign the React component hierarchy,
- split `engine.py` into corridor modules,
- or normalize backend pipeline contracts.

Those are real next steps, but they are not low-risk “audit pass” changes.

## Recommended next technical moves

## Backend

The next backend refactor with the best cost/benefit ratio is:

- extract the restart/session corridor builders from `engine.py` into a dedicated module while keeping the runtime payload shape stable.

That would reduce wiring risk without changing game behavior.

## Frontend

The next frontend refactor with the best cost/benefit ratio is no longer the original panel split alone.
That corridor has now been partially addressed by later passes:

- v204 moved closed-by-default panels and panel bodies behind real lazy imports,
- v205 split the node editor schema from the lighter authoring trunk,
- v206 deferred runtime path chrome and toolbar-only overlays.

The strongest remaining frontend technical weakness is now the **always-visible shell**:

- `Toolbar.tsx`
- `store.ts`
- React Flow canvas chrome
- and shell-level helpers that still remain eagerly present even before deeper authoring begins.

## Why this pass matters

Without this pass, the codebase could still look “fine” because tests pass.
But two technical truths would remain under-described:

- backend change cost is dominated by a central orchestration monolith,
- and frontend startup cost is still dominated by eager state/panel loading.

This pass makes both facts explicit, improves the frontend build immediately, and leaves a cleaner baseline for the next structural refactors.


## Follow-up after v204

The lazy-loading recommendation identified here has now been partially executed by v204.

What is now genuinely improved:

- `RunPanel` no longer loads on initial app entry when closed
- `ProjectManager` no longer loads on initial app entry when closed
- `CollabPanel` no longer loads on initial app entry when closed
- `StatePanelContent` and `DebugPanelContent` no longer load eagerly through `SidePanelSystem`
- panel bodies are split from the side-panel chrome
- the main entry chunk dropped from about `598.08 kB` to about `387.78 kB`

What this guide still describes correctly after v204:

- the authoring trunk remains structurally eager
- `store.ts` remains large and central
- `nodeConfig.ts` remains a high-coupling registry on the startup path
- the deepest remaining startup cost is now less about closed panels and more about default-open authoring/editor corridors

So this guide is still relevant, but its “next frontend move” should now be read one level deeper:

- no longer “add real lazy loading somewhere”
- now more specifically “reduce eager coupling in the authoring trunk itself.”


## Follow-up after v205

A later bounded frontend pass has now reduced one part of the eager authoring trunk too.

What is now genuinely improved beyond v204:

- the active editor/runtime path now uses `nodeConfigCore.ts` for lighter node metadata,
- field/advanced-field editor schema moved into `nodeFieldSchemas.ts`,
- `store.ts` uses `nodeValidationMeta.ts` for required-field summaries instead of always depending on the full editor schema,
- `CustomNode` now lazy-loads its heavy form body through `CustomNodeFieldEditor`,
- and the main entry dropped again from about `387.78 kB` to about `346.67 kB`.

What this guide still describes correctly even after v205:

- the store remains large,
- the always-visible authoring shell is still eager,
- and frontend concentration risk has been reduced, not eliminated.
