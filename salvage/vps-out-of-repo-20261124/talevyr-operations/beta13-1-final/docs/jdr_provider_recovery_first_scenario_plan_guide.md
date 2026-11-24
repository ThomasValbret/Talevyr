# JDR v254 — Provider recovery first for `scenario_plan`

## Purpose

v254 corrects the launch-preparation doctrine: a provider failure during the scenario-planning task must not be silently hidden behind a fake “everything is fine” fallback.

The engine still keeps the local compiled scenario seed because the runtime needs a stable internal scaffold, but if the table explicitly launches with an AI provider and that provider fails during `scenario_plan`, the launch corridor now exposes a recoverable blockage.

## Runtime contract

`scenario_plan` now has three meaningful outcomes:

1. `provider_enriched`
   - the configured provider answered;
   - the response was parsed as JSON;
   - a normalized `providerScenarioPlan` was attached to `preparedScenario`;
   - the preparation can continue.

2. `not_required`
   - no provider-backed AI scenario planning is required;
   - local/human/bootstrap preparation remains acceptable.

3. `failed_recoverable`
   - the configured provider failed, returned unusable content, or produced invalid JSON;
   - the task status becomes `failed`;
   - `asyncPreparation.status` becomes `blocked_recoverable`;
   - the first scene remains blocked;
   - `providerRecovery` explains how to replace the provider and retry.

## Recovery endpoint

```http
POST /api/play/sessions/{session_id}/provider/recover
```

Payload:

```json
{
  "managerCode": "MJ254",
  "provider": "ollama",
  "model": "better-model",
  "baseUrl": "http://127.0.0.1:11434",
  "apiKeyEnv": "",
  "temperature": 0.35,
  "worldSeed": "optional"
}
```

The endpoint:

- checks the manager code;
- probes the replacement provider;
- updates the active runtime provider;
- updates role assignments for the relevant director roles;
- clears dependent preparation checkpoints;
- requeues `scenario_plan`, `memory_seed`, and `opening_frame`;
- restarts the async preparation worker.

## Frontend surface

The launch room now exposes a **Dépannage provider** card when recovery is needed. It shows:

- failed task;
- failure reason;
- last failed provider/model;
- replacement provider/model/base URL/API env fields;
- a button: `Brancher et relancer scenario_plan`.

## Important distinction

This pass does not try to make the game indestructible. It makes the failure explicit and recoverable.

A broken provider can still suspend the party. The intended path is:

```text
provider failure → blocked_recoverable → replace provider → retry scenario_plan → continue launch
```

## Files touched

- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v254_provider_recovery_first_scenario_plan.py`
