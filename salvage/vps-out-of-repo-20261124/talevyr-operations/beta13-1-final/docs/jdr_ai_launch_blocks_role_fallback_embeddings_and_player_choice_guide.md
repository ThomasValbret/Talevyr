# Table Vivante AI launch blocks, role fallback, and embedding declaration guide

## Goal

The v245 launch surface supports the normal case where the table has one AI GM, but it no longer assumes that every AI responsibility must be hidden inside one provider/model field.

The creator can now declare:

- one primary AI;
- optional specialized AIs;
- which role each AI should carry;
- an estimated power tier;
- optional hyperparameters;
- whether the AI setup was discussed with players;
- and a memory/embedding launch profile.

## Primary AI

The primary AI appears when `gmMode = ai_gm`.

Its default role is:

```text
all · MJ généraliste
```

This means one validated AI is enough to start and carry the table.

The primary AI is still bound to the existing provider validation gate. When the normal AI-GM path is used, the selected provider/model must answer the validation probe before launch.

## Specialized AI slots

The creator can add specialized AI slots.

Each slot has:

- provider;
- endpoint / base URL;
- API key env name;
- model;
- specialized role;
- estimated power tier;
- optional hyperparameters;
- test button.

A secondary slot can be planned but absent. Absence does not stop the table as long as the primary validated generalist can carry uncovered roles.

## Role fallback

The backend file `branch_demo/ai_launch_plan.py` computes the launch plan.

The effective role mapping is built from:

1. explicit validated/configured specialized role assignments;
2. uncovered roles assigned to the strongest generalist.

The power order is:

```text
API / haute capacité > local B élevé > local B moyen > local B faible > inconnu
```

This keeps the game from stopping when an expected specialist is missing.

## Director-stack bridge

`director_stack_request_from_plan(...)` converts the AI launch plan into the existing director-stack contract:

- `providerPool`;
- `routing.perRoleSlot`;
- `providers` per role.

The UI does not need to expose the graph/cockpit to feed this deeper runtime routing layer.

## Embedding launch block

The memory/embedding block declares:

- enabled / disabled;
- memory mode;
- provider;
- model;
- retrieval mode;
- top K;
- chunk size.

This is intentionally not a hard dependency. A missing embedding provider does not block launch.

## Player discussion marker

The checkbox `Configuration IA discutée avec les joueurs` sets:

```text
aiSelectionDelegatedToPlayers = true
```

This is a product-level marker and a backend-plan field. It is not yet a full player-side provider/model vote system.

## Truth boundary

This pass adds a truthful launch contract and UI surface for AI orchestration.

It does not yet provide:

- a full player vote flow for AI providers/models;
- a complete RAG pipeline;
- browser QA evidence;
- production monitoring of model availability.
