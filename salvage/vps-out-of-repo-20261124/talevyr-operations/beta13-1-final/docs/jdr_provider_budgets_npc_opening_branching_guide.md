# JDR v255 — Provider budgets, NPC/cast branch, opening branch

## Purpose

v255 continues the provider recovery-first corridor introduced in v254.

The pass changes the launch preparation contract from:

```text
scenario_plan -> provider branch
npc_and_cast  -> checkpoint only
opening_frame -> checkpoint only
```

to:

```text
scenario_plan -> bounded provider call -> recoverable block on failure
npc_and_cast  -> bounded provider call -> recoverable block on failure
opening_frame -> bounded provider call -> recoverable block on failure
```

The goal is not to make the game impossible to break. If a required provider fails, the table should be suspended in a recoverable state so the host can connect a stronger or more appropriate provider and retry the blocked preparation tasks.

## Provider call budgets

Launch preparation is allowed to wait longer than a normal turn because local models may be slow.

Default local / OpenAI-compatible budgets:

| Task | Timeout | Token cap |
| --- | ---: | ---: |
| `scenario_plan` | 180 s | 1200 |
| `npc_and_cast` | 150 s | 900 |
| `opening_frame` | 150 s | 900 |
| provider recovery probe | 90 s | 96 |
| validation probe | 90 s | 96 |

Default cloud API budgets:

| Task | Timeout | Token cap |
| --- | ---: | ---: |
| `scenario_plan` | 75 s | 1200 |
| `npc_and_cast` | 60 s | 900 |
| `opening_frame` | 60 s | 900 |
| provider recovery probe | 35 s | 96 |
| validation probe | 30 s | 96 |

`asyncPreparationSpeed = test` keeps budgets shorter for tests, but the production defaults remain local-friendly.

The effective budget is surfaced through task connectors as `callBudget`.

## Runtime behavior

### `scenario_plan`

The campaign architect role calls the provider and expects a compact JSON scenario plan:

```json
{
  "title": "...",
  "summary": "...",
  "tone": "...",
  "openingPressure": "...",
  "fronts": [{"name": "...", "pressure": "..."}],
  "beats": [{"label": "...", "purpose": "..."}],
  "npcHooks": ["..."],
  "memorySeeds": ["..."]
}
```

If valid, the result is stored in:

```text
state.preparedScenario.providerScenarioPlan
state.preparedScenario.scenarioGenerationPlan.providerOverlay
state.preparedScenario.scenarioGenerationPlan.providerBinding
```

### `npc_and_cast`

The NPC director role calls the provider and expects compact cast enrichment:

```json
{
  "npcUpdates": [
    {
      "id": "existing id when possible",
      "name": "...",
      "role": "...",
      "voice": "...",
      "hook": "...",
      "agenda": "...",
      "secret": "..."
    }
  ],
  "castNotes": ["..."],
  "memorySeeds": ["..."]
}
```

The branch updates existing NPCs first. It does not attempt to build an AAA-scale cast subsystem or invent a parallel roster manager. Enriched fields are added onto existing actor rows and recorded in:

```text
state.preparedScenario.providerNpcCast
state.actors.npcs[*].providerCastBinding
```

### `opening_frame`

The GM presenter role calls the provider and expects a compact opening frame:

```json
{
  "title": "...",
  "text": "2 or 3 compact GM paragraphs",
  "openingPressure": "...",
  "firstChoices": ["..."],
  "memorySeeds": ["..."]
}
```

If valid, the frame becomes the active opening frame:

```text
state.openingSceneFrame.providerBinding
state.openingSceneFrame.providerOverlay
state.preparedScenario.providerOpeningFrame
```

## Failure model

If a provider branch fails by timeout, empty response, invalid JSON, too-thin JSON, or transport error:

```text
task.status = failed
asyncPreparation.status = blocked_recoverable
launchCorridor.providerRecovery.status = blocked_recoverable
```

The first scene remains blocked. The host can use:

```http
POST /api/play/sessions/{session_id}/provider/recover
```

to wire a stronger provider. Recovery now resets:

```text
scenario_plan
npc_and_cast
memory_seed
opening_frame
```

This prevents stale downstream checkpoints from surviving a provider replacement.

## UI

The launch room now surfaces:

- the last failed provider task;
- last failure reason;
- last provider budget;
- provider call budgets in the branching line;
- a button labeled `Brancher et relancer les tâches provider`.

## Not done

- No streaming provider call.
- No token-level telemetry.
- No distributed queue.
- No browser Playwright QA.
- No attempt to make the game survive every provider failure silently.
