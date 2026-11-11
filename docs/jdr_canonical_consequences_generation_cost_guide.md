# Graphwrite-RPG v282 — Canonical consequences and generation-cost control

## Purpose

v281 established the distinction between canonical history, current canonical facts and actor-scoped beliefs. v282 uses that substrate for the campaign changes that most directly affect character identity and future decisions, while making the generative cost of recognizing/enriching those changes an explicit policy.

The design rule is:

> Deterministic state changes become canonical without a model. Semantic enrichment may share an already-required GM call, but must not create a hidden extraction pipeline by default.

## Canonical consequence families

The canonical key is `consequence.<family>.<stable-id>`. Updating the same key supersedes the previous fact version rather than destroying its history.

### `commitment`

Used for promises, debts, oaths and explicit obligations.

Typical data:

```json
{
  "promisorActorId": "ai_bram",
  "beneficiaryActorIds": ["human_1"],
  "text": "Get Alice back alive.",
  "status": "active"
}
```

Useful statuses include `active`, `fulfilled`, `broken`, `released` or campaign-specific values.

### `possession`

Used for ownership, holding and transfers. Runtime inventory snapshots are actor-private by default because an inventory is not automatically shared knowledge.

```json
{
  "itemLabel": "Black key",
  "ownerActorId": "ai_sable",
  "holderActorId": "ai_bram",
  "quantity": 1,
  "status": "transferred"
}
```

### `injury`

Used for harm, wounds and healing. The deterministic health runtime can synchronize this family directly.

```json
{
  "actorId": "human_1",
  "label": "Arm wound",
  "severity": 2,
  "status": "active"
}
```

### `clue`

Used for discovered evidence/information. Visibility is essential: a private clue can be visible only to the discoverer and therefore affect only that actor's temporal beliefs.

```json
{
  "label": "Service passage",
  "status": "discovered",
  "discoveredByActorIds": ["ai_sable"]
}
```

### `relationship`

Used for durable social shifts and conflicts. The current social-resolution kernel can synchronize simple stance/trust changes without generation.

```json
{
  "actorIds": ["ai_bram", "ai_sable"],
  "stance": "tense",
  "trust": -1,
  "conflict": "protect versus rush"
}
```

### `npc_status`

Used for life/presence/attitude state.

```json
{
  "npcId": "npc_guard",
  "lifeStatus": "alive",
  "presence": "departed",
  "attitude": "hostile"
}
```

### `location_state`

Used for accessibility and physical transformations.

```json
{
  "locationId": "archive",
  "accessible": true,
  "condition": "breached",
  "transformations": ["outer door collapsed", "maintenance opening exposed"]
}
```

## Three paths to canon

### 1. Deterministic runtime path — preferred

When Graphwrite-RPG already knows the state transition, it writes it directly. Examples include current harm/conditions, inventory state and structured social resolution. This costs zero model calls.

### 2. Explicit authoritative path

An operator/kernel may commit a structured consequence through the authoritative command API. This is the escape hatch for house rules, private discoveries and semantic changes that are known to the table but not inferable deterministically.

### 3. Same-call GM proposal path

Balanced/Rich profiles may ask the **existing** GM response for a small auxiliary proposal block. No second extractor is called.

The block is removed before generic output normalization so structured metadata cannot replace or corrupt the public GM prose.

A proposal may auto-commit only if all of these are true:

- the profile allows grounded auto-commit;
- the consequence is shared/public;
- the family is supported;
- required IDs/fields have a structurally valid shape;
- the proposal contains a short `evidence` phrase;
- that exact phrase, after case/whitespace normalization, occurs in the current public GM prose; only `commitment` may additionally ground in the player's own current promise/utterance. Attempted physical actions never prove a world change by themselves.

Private/scoped proposals never auto-commit through this path. Ungrounded or malformed proposals remain `pending`.

This is not a proof that the model is infallible. It is a bounded kernel rule saying that the AI GM may structure a durable change it has just publicly established, while the model cannot silently create unrelated canonical facts in a hidden block.

## Generation-cost policy

Generation cost is stored in `config.generationCostPolicy`; usage is stored separately in `generationCostRuntime`.

The truth contract is intentionally limited:

- the runtime counts generation allowances/attempt records;
- it counts **requested output-token ceilings**, not exact provider usage;
- it does not know exact prompt/input tokens for every provider;
- it does not claim provider billing or euro/dollar cost;
- durable effect replay can make actual external provider invocations differ from engine-level attempt accounting.

### Economy

- pre-game provider enrichment tasks: none;
- pre-game max provider calls: `0`;
- live max calls per turn: `1`;
- live max calls per round: `16`;
- live requested-output ceiling per turn: `420`;
- provider attempts per role: `1`;
- GM output cap: `420` tokens;
- canonicalization: deterministic only;
- same-call semantic consequence proposals: `0`.

This is the lowest-latency/lowest-generation preset and the clearest baseline for evaluating whether extra generation actually improves play.

### Balanced

- pre-game tasks: scenario plan, NPC/cast, opening frame;
- pre-game max calls: `3`;
- pre-game requested-output ceiling: `3000`;
- live max-call ceiling per turn: `6`;
- live requested-output ceiling per turn: `3600`;
- provider attempts per role: `2`;
- GM output cap: `720` tokens;
- same-call consequence proposals: max `1` per GM call;
- exact-grounded shared proposal may auto-commit.

The six-call live ceiling is a safety/compatibility ceiling, not the normal v279 path. A normal direct GM resolution remains one GM call; the higher ceiling preserves explicit legacy/fallback paths without silently breaking them.

### Rich

- pre-game max calls: `6`;
- pre-game requested-output ceiling: `7200`;
- live max-call ceiling per turn: `10`;
- live requested-output ceiling per turn: `8000`;
- provider attempts per role: `3`;
- GM output cap: `1200` tokens;
- same-call consequence proposals: max `3` per GM call;
- exact-grounded shared proposals may auto-commit.

Rich deliberately buys more context/output/recovery margin. It does not enable extra hidden agents.

### Custom

The API can independently tune `preGame`, `live` and `canonicalization`.

Example:

```json
{
  "profile": "custom",
  "preGame": {
    "providerTasks": ["opening_frame"],
    "maxCalls": 1,
    "maxRequestedTokens": 700,
    "maxTokensPerCall": 700
  },
  "live": {
    "maxCallsPerTurn": 2,
    "maxRequestedTokensPerTurn": 1200,
    "maxProviderAttemptsPerRole": 1,
    "roleMaxTokens": {"gm_presenter": 600}
  },
  "canonicalization": {
    "mode": "same_call_bounded",
    "maxProposalsPerGmCall": 1,
    "autoCommitGroundedShared": false
  }
}
```

A named profile switch (`balanced` -> `economy`, for example) reloads the target preset from a clean base. Usage counters are intentionally preserved.

## API

Read current policy/usage:

```text
GET /api/play/sessions/{session_id}/generation-cost
```

Update future limits through the authoritative command boundary:

```text
PATCH /api/play/sessions/{session_id}/generation-cost
X-Table-Capability: ...
X-Command-Id: ...
X-Expected-Revision: ...
```

Read canonical consequences:

```text
GET /api/play/sessions/{session_id}/canonical-consequences
GET /api/play/sessions/{session_id}/canonical-consequences?actorId=...
```

The actor-scoped form requires a capability for that actor and returns only consequences represented in that actor's belief state.

Explicit commit:

```text
POST /api/play/sessions/{session_id}/canonical-consequences
```

This uses the same OCC/idempotent authoritative boundary introduced in v277.

## UI

At `/play`, the setup screen exposes Economy/Balanced/Rich before launch. In live GM regie the profile can be changed for future generation. The status panel displays:

- current profile;
- pre-game calls used/max;
- cumulative live calls;
- current-turn calls/max;
- current-turn requested output tokens/ceiling;
- consequence-capture mode and maximum same-call proposals;
- an explicit disclaimer that provider billing/input-token cost is not known.

## QA

`tests/test_v282_canonical_consequences_and_generation_cost.py` covers all seven families, versioning, private visibility, deterministic hooks, named/custom budgets, mid-game switching, authoritative APIs, UI surfaces, same-call parsing, grounded auto-commit and private/ungrounded pending proposals.

`python qa/jdr_consequence_cost_probe.py` verifies all seven families in one synthetic campaign, private clue isolation, commitment fulfillment, possession transfer, healing, NPC departure, location reopening, Economy/Rich budget behavior and same-call grounded commit with **zero additional provider calls for canonicalization**.
