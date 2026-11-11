# JDR v253 — Async preparation connector consolidation

## Purpose

v252 made launch preparation advance on the server instead of depending only on player movement. v253 consolidates that layer so each async preparation task now has an explicit connector checkpoint.

The goal is to prepare the next real wiring pass without lying to the UI:

- tasks still advance asynchronously;
- each task declares the runtime subsystem it prepares;
- safe local effects are applied idempotently when a task completes;
- provider/vector calls are not faked;
- the next branch to replace is visible per task.

## New runtime contract

`state.asyncPreparation.tasks[*].connector` now carries:

- `target` — the runtime surface prepared by the task;
- `kind` — current binding type;
- `nextBinding` — the real adapter branch intended later;
- `bindingStatus` — currently `waiting_for_task_completion` or `effect_applied`.

The top-level state also carries:

```text
state.preparationArtifacts
```

This object records idempotent side effects/checkpoints applied by completed tasks.

## Task connector map

| task | current target | current binding | future branch |
|---|---|---|---|
| `world_context` | `content.world` | bootstrap pack projection | `provider_world_generator` |
| `rules_context` | `content.ruleset` | bootstrap pack projection | `rules_adapter_or_pack_loader` |
| `scenario_plan` | `preparedScenario.scenarioGenerationPlan` | compiled plan checkpoint | `provider_scenario_planner` |
| `npc_and_cast` | `actors.cast` | cast projection checkpoint | `provider_npc_cast_builder` |
| `memory_seed` | `memoryCluster` | poor/vector memory index | `embedding_adapter_or_vector_store` |
| `opening_frame` | `openingSceneFrame` | opening frame checkpoint | `provider_opening_scene_writer` |

## Applied effects today

Current effects are intentionally safe:

- world/rules/scenario/cast/opening tasks checkpoint already-built runtime artifacts;
- `memory_seed` exercises the current memory backend before scene opening;
- with no embedding provider, memory uses the poor fallback: classified summaries + grep retrieval;
- `lastMemoryContext` is populated by the async memory seed checkpoint.

This means the asynchronous layer is no longer only a timer. It now touches the runtime state in controlled, observable places.

## Exposed summaries

The following surfaces expose the connector truth:

- `lobby.launchCorridor.asyncPreparation.branching`
- `lobby.launchCorridor.preparationBranching`
- `lobby.launchCorridor.preparationArtifacts`
- `state.preparationArtifacts`
- `/api/play/sessions/{session_id}/preparation/tick`
- `/api/play/sessions/{session_id}/memory`

The launch room also displays a compact line:

```text
Branchements : X/Y checkpoint(s) appliqué(s) · provider prêt/fallback · mémoire backend
```

## What this deliberately does not do yet

- No long-running distributed queue.
- No fake token telemetry.
- No fake vector store.
- No hidden provider generation calls during tests.
- No replacement of the deterministic/bootstrap content path yet.

## Next implementation target

The next useful branch is one of:

1. replace `scenario_plan` checkpoint with a provider-backed scenario polishing call;
2. replace `memory_seed` poor fallback with an embedding adapter when provider/model are configured;
3. replace `opening_frame` checkpoint with a provider-backed opening scene writer.

The safest next branch is likely `scenario_plan`, because it can remain bounded and can fall back cleanly to the compiled plan if the provider fails.
