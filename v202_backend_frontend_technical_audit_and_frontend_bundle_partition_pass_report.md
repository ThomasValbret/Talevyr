# v202 — backend/frontend technical audit and frontend bundle partition pass report

## Summary

This pass performed a new technical audit of the backend, frontend, and backend↔frontend integration surface.

It also applied two bounded technical corrections where the evidence was already strong and the implementation risk was low:

- frontend bundle partitioning in Vite,
- dependency remediation in the frontend lockfile path.

No gameplay logic was changed in this pass.

## What changed

### 1. Frontend bundle partitioning

`client/vite.config.ts` now defines explicit Rollup `manualChunks(...)` groups:

- `react-vendor`
- `xyflow-vendor`
- `icons-vendor`
- `vendor`

This reduces the size of the main entry chunk without rewriting the React application.

### 2. Frontend dependency remediation

The frontend dependency resolution path was refreshed so the current audit state is now clean.

### 3. Technical audit documentation

The pass documents the current structural risks more explicitly:

- backend orchestration still concentrated in `branch_demo/engine.py`
- frontend state/configuration concentrated in a few large files
- eager loading still heavier than ideal even after chunk partitioning

## Main findings

### Backend

Largest backend concentration points observed during the audit:

- `branch_demo/engine.py` — 16353 lines
- `branch_demo/npc_runtime.py` — 2044 lines
- `branch_demo/campaign_studio.py` — 1395 lines
- `branch_demo/characters.py` — 1144 lines
- `branch_demo/router.py` — 1064 lines
- `branch_demo/generation_manifest.py` — 954 lines

Primary technical risk:

- orchestration centralization in `engine.py`

### Frontend

Largest frontend concentration points observed during the audit:

- `client/src/store.ts` — 2894 lines
- `client/src/components/StatePanelContent.tsx` — 2256 lines
- `client/src/nodeConfig.ts` — 2111 lines
- `client/src/components/RunPanel.tsx` — 1224 lines

Primary technical risks:

- large shared state surface
- heavy inspection/configuration panels
- eager loading pressure on the main bundle

## Build impact

### Before bundle partitioning

Main JS chunk observed around:

- `966.52 kB`

### After bundle partitioning

Current build output observed around:

- `index` — `598.08 kB`
- `react-vendor` — `142.95 kB`
- `vendor` — `101.06 kB`
- `xyflow-vendor` — `81.47 kB`
- `icons-vendor` — `43.02 kB`

The main chunk remains above Vite’s default warning threshold, but the build is materially healthier than before the partition.

## Validation

### Backend syntax

Passed:

- `python -m py_compile branch_demo/engine.py branch_demo/generation_manifest.py branch_demo/router.py main.py LangSuiteLauncher.py LangSuiteLauncher.pyw`

### Frontend production build

Passed:

- `cd client && npm run build`

### Frontend dependency audit

Passed:

- `cd client && npm audit --json`

Result:

- `0 vulnerabilities`

### Cross-cutting regression sanity block

Passed:

- `pytest -q tests/test_v149_frontend_free_dice_tray.py tests/test_v152_shared_frontend_free_dice.py tests/test_v153_physical_resolution_and_play_table_handoff.py tests/test_v179_gm_scene_posture_contract_and_intervention_policy.py tests/test_v191_gm_session_closure_ending_criteria_and_aftermath_handoff_contract.py tests/test_v201_gm_session_resume_guard_normalization_and_ordinary_backstage_contract.py`

Result:

- `23 passed`

## Honest note

This pass improves the frontend build and dependency hygiene, but it does not remove the deeper structural costs:

- backend orchestration is still monolithic,
- frontend heavy panels are still mostly eager,
- and the main JS entry chunk is still larger than ideal.

So v202 is a real hardening pass, not a disguised architectural rewrite.
