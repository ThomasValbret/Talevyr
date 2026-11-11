# JDR reachable-endpoint model truth, role-bearing slot confidence, and no-fake-load-telemetry discipline guide

## Goal

This pass refines the truth surface one step beyond v216.

v216 could now say:

- a slot is configured,
- a slot is reachable at launch or runtime,
- and a slot should not be treated as a monitoring target.

What still remained too blurry was the truth boundary between:

- **an endpoint that can be reached**,
- **a named model configured on that path**,
- and **a slot that can honestly be treated as the current role-bearing path**.

This pass therefore adds a bounded **slot model-truth** layer.

## Core rule

The branch now distinguishes three different claims and refuses to collapse them:

1. **Configured model truth**
   - a provider/model pair is named on the slot.

2. **Endpoint reachability truth**
   - a bounded probe reached or failed to reach the endpoint.

3. **Role-bearing confidence**
   - the slot is currently the strongest bounded path for the active or standby hidden GM role.

The branch still refuses fake load telemetry.

That means:

- a reachable endpoint does **not** automatically prove the named model is loaded,
- a configured cloud/API path does **not** automatically become “hot”,
- and the shell does **not** pretend to know GPU residency, exact model warmth, or live first-token latency.

## New bounded slot model-truth surface

The runtime now exposes `slotModelTruth` rows.

Each row carries:

- `modelTruthState`
- `modelTruthLabel`
- `modelTruthBand`
- `roleBearingConfidence`
- `roleBearingConfidenceLabel`
- `roleBearingConfidenceBand`
- `boundedModelTruthGuidance`
- `noFakeLoadTelemetry`

### Main bounded states

- `role_bearing_confident`
- `role_bearing_limited`
- `reachable_endpoint_model_unconfirmed`
- `configured_model_only`
- `unreachable_role_path`
- plus the already-blocking cases:
  - `missing_provider`
  - `missing_model`
  - `blocked_missing_api_key`
  - `blocked_missing_base_url`

### Interpretation

#### `configured_model_only`

The slot names a provider/model path, but the branch still has no honest reason to claim the model is really loaded now.

#### `reachable_endpoint_model_unconfirmed`

The endpoint answered a bounded probe, but that still does **not** prove that the named model is the one actually loaded or hot behind that endpoint.

#### `role_bearing_limited`

The slot plausibly carries a routed role, but the branch still keeps confidence bounded.

#### `role_bearing_confident`

This is the strongest bounded claim available.
It only appears when the slot is both:

- active or clearly role-bearing in the current runtime,
- and backed by the strongest bounded truth already available.

Even there, the branch still avoids fake load telemetry.

## Regie/runtime exposure

The GM regie bundle now exposes:

- `slotModelTruth`
- enriched `directorRoles[*].slotModelTruthState`
- enriched `directorRoles[*].roleBearingConfidence`

This lets the operator inspect:

- whether a slot is merely configured,
- merely reachable,
- plausibly role-bearing,
- or the strongest bounded path right now.

## Shell exposure

The prep/regie shell now includes a dedicated model-truth summary.

This summary remains:

- short,
- bounded,
- and non-telemetric.

It does **not** show fake GPU/load dashboards.

## Important game-surface rule

The ordinary game surface should not start naming hidden technical causes.

So this pass also keeps the following discipline:

- the **play surface** may show that the table is waiting,
- the **player portal** may show that the world is answering,
- but these waiting signals must stay fiction-compatible and generic.

They do **not** name:

- the model,
- the provider,
- or the hidden LLM presence itself.

Examples of acceptable wording:

- “Le MJ prépare la suite…”
- “Le monde répond…”
- “Actualisation de la table…”

Examples rejected by this pass:

- “LLM loading…”
- “qwen2.5:7b is thinking…”
- “Ollama endpoint warming model…”

## Waiting truth without model leakage

The shell now includes lightweight runtime-activity banners on:

- `/play`
- `/table`

These banners are only shown while a bounded request is actually pending long enough to matter.

They exist to reflect **waiting truth** without technical leakage.

They are not telemetry panels.

## What this pass does not do

This pass does **not**:

- prove model residency,
- prove exact model identity behind a generic endpoint,
- benchmark latency,
- poll continuously,
- expose a model-monitoring dashboard,
- or allow the ordinary play surface to drift into “LLM ops UI”.

## Why this matters

Without this pass, the branch risked conflating:

- “configured model”,
- “reachable endpoint”,
- and “live role-bearing confidence”.

That would create misleading operator trust.

With this pass, the branch stays honest:

- the regie can inspect bounded truth,
- the play surface can reflect waiting,
- and the table still does not have to read hidden model telemetry in the middle of play.
