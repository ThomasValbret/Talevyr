# v253 — Async preparation connector consolidation

## Summary

This pass consolidates the async preparation worker introduced in v252 and prepares the next real provider/memory wiring step.

The important change is that async preparation is no longer only a time/status layer. Each task now declares which subsystem it prepares and writes an idempotent checkpoint when it completes.

## Implemented

- Added per-task connector metadata:
  - `target`
  - `kind`
  - `nextBinding`
  - `bindingStatus`
- Added `state.preparationArtifacts`.
- Added idempotent task-effect application:
  - world checkpoint;
  - rules checkpoint;
  - scenario plan checkpoint;
  - cast/PNJ checkpoint;
  - memory seed checkpoint;
  - opening frame checkpoint.
- The `memory_seed` task now actively exercises the current memory backend and stores `lastMemoryContext` before opening.
- Added `preparationBranching` summary for the launch corridor.
- Exposed connector truth through:
  - async preparation summary;
  - launch corridor;
  - frontend launch room status line.
- Added v253 tests.
- Added guide and lab notebook entry.

## Key runtime contracts

- `state.asyncPreparation.tasks[*].connector`
- `state.preparationArtifacts`
- `lobby.launchCorridor.preparationBranching`
- `lobby.launchCorridor.preparationArtifacts`

## Validation

```bash
python3 -m py_compile branch_demo/providers.py branch_demo/ai_launch_plan.py branch_demo/memory_cluster.py branch_demo/engine.py branch_demo/router.py main.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/memory-studio.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q \
  tests/test_v249_poor_embedding_summary_grep_fallback.py \
  tests/test_v250_provider_stability_party_code_and_launch_ambience.py \
  tests/test_v251_launch_progress_real_generation_truth.py \
  tests/test_v252_async_preparation_launch_worker.py \
  tests/test_v253_async_preparation_connector_consolidation.py
```

Result:

```text
10 passed
```

## Limits

- Provider generation is still not called by async tasks.
- Vector embeddings are still not called.
- This is a consolidation and branch-point pass, not the full provider/vector adapter pass.
- No real browser QA was performed.

## Next branch

Recommended next pass: wire `scenario_plan` to a bounded provider-backed scenario polishing call with deterministic fallback to the existing compiled plan.
