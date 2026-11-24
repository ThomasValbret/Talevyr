# Graphwrite-RPG v285 — Deterministic Outcomes & AI Economy

## Mission

Optimize deterministic outcomes and reduce AI/provider use without flattening semantic gameplay, inventing missing causality, or undoing the v277–v284 truth and durability boundaries.

## Baseline audit of existing behavior

Before changing routing, v284-2 already had:

- deterministic `TurnResolution` for several rule families;
- deterministic progress/threat/harm/item application;
- physical outcome translation and public exposition;
- opposed-social deterministic resolution and public exposition;
- canonical consequences, temporal beliefs and durable-development evidence;
- Economy/Balanced/Rich generation-cost profiles.

The main inefficiency was that many resolved physical/social actions still performed a GM provider call **before** emitting deterministic public exposition, so the model frequently narrated a result the runtime already knew and then the local exposition narrated it again.

Reactions were different: they still needed a local visible fallback before their GM call could safely be skipped.

## Implemented architecture

### Deterministic outcome routing

New `branch_demo/deterministic_outcomes.py` decides only whether generative enrichment is useful after the deterministic result exists.

It never changes dice, rules, clocks, harm or canon.

Default profile behavior:

| Profile | Provider policy |
|---|---|
| Economy | local for complete non-semantic mechanics; provider for semantic uncertainty |
| Balanced | local for routine mechanics; provider for semantic actions + major outcomes |
| Rich | provider on every resolution |

Semantic defaults are `search`, `investigate`, `interrogate`, `parley`, plus freeform. Opposed social work remains semantic.

### No duplicate public bridge

When generation is skipped, a compact internal deterministic bridge maintains local continuity. `_append_scene_outputs` does not expose it as another GM paragraph; the later physical/social/reaction exposition is the public output.

### Reaction exposition

Added a deterministic reaction sentence from known trigger/source/outcome, with no invented motive or world fact.

### Causal harm where genuinely known

Added per-incident injury consequence recording. The ordinary action-failure path records harm without inventing an attacker. A failed reaction to a reaction window whose trigger is `attack` and whose source actor is explicit can safely record that source as `causedByActorId` / `hostile_actor`.

This makes a real engine path capable of feeding v284-2 repeated-hostile-injury evidence without an inference call.

### Cost accounting

`generation_cost_runtime_v2` adds `avoidedCalls` and `avoidedTokenCeiling`. Migration from v1 is additive and preserves accumulated pre-game/live usage, by-turn/by-round counters and records.

Avoided-token ceiling is an allowance that was not requested, not measured provider billing.

## Behavior probe

Synthetic four-outcome fixture:

```text
resist success
sneak mixed success
search success
force failure
```

Observed:

```text
Economy  provider=1  avoided=3  avoided ceiling=1260
Balanced provider=2  avoided=2  avoided ceiling=1440
Rich     provider=4  avoided=0  avoided ceiling=0
```

The search call remains generative in Economy because a success band does not define the clue itself.

A separate real reaction path confirms that an Economy reaction to a known attack:

- performs zero provider calls;
- emits local public reaction exposition;
- records the actual source actor on the injury incident;
- keeps `causeType=hostile_actor`.

## Safety/truth choices

v285 intentionally does not:

- infer a hostile cause from a generic failure;
- assume that the target of a failed attack counterattacked;
- replace search/parley/freeform semantic content with a generic template merely to save calls;
- interpret `avoidedTokenCeiling` as actual tokens or euros saved;
- remove the fully-generative Rich escape hatch.

## QA

Development validation after implementation:

- supported historical/security/privacy block: **103/103** after final versioning;
- v277 through v285 modern block: **93/93** after final versioning;
- probes v279 through v285: all `ok`;
- `node --check branch_demo_static/play-assets/play.js`: success;
- real HTTP smoke under **Graphwrite-RPG 0.2.85**: `status=ok`, 5 turns, scene resolved, progress 4/4, save successful.

The monolithic release script remains available and now includes the v285 test/probe stage; the selected blocks above were also executed independently so a harness-level outer timeout cannot be mistaken for a product regression.

## Outcome

v285 changes the default question from:

> “Can the GM model narrate this result?”

into:

> “Does the model still have semantic information to add that the game kernel does not already know?”

This preserves AI where it is part of the play experience and removes it where it was mostly repeating deterministic state.
