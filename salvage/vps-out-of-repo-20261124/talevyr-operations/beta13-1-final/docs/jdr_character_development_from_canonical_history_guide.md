# Graphwrite-RPG v283 — Character development from canonical history

## Purpose

v283 connects mechanisms that already existed rather than defining a new personality ontology. Canonical truth remains in the v281 timeline/v282 consequence ledger. Character development is a **derived projection** used to make future decisions sensitive to history.

## Existing sources reused

| Existing source | v283 use |
|---|---|
| `relationshipMap` | one-time directional canonical relationship baseline |
| `relationshipArcSeeds` | private interpretive question/phase only |
| `privateObjective` | stable baseline objective |
| `socialPosture` | existing social-mechanics base posture |
| `actorBehaviorRuntime` | recent public-choice trajectory, unchanged |
| `actorBeliefRuntime` | determines which canonical consequences the actor may know |
| v282 `commitment` | active/fulfilled/broken current obligation |
| v282 `relationship` | directional trust/stance/conflict |
| v282 `injury` | current risk pressure |
| v282 `clue` | actor-known investigative opportunity |

`relationshipDramaModel` remains campaign-authoring guidance. Its useful pair-specific outputs are already materialized into `relationshipArcSeeds`; v283 consumes those seeds rather than creating a second global runtime drama engine.

## Truth hierarchy

```text
canonicalTimeline + canonicalFacts
        ↓
canonicalConsequenceLedger
        ↓
actorBeliefRuntime (what this actor can know)
        ↓
characterDevelopmentRuntime (derived)
```

`characterDevelopmentRuntime.truth` is:

```text
derived_projection_not_independent_canon
```

Never write game truth directly into the development runtime.

## Directional relationships

A pair has one canonical record but can carry two perspectives:

```json
{
  "actorIds": ["ai_bram", "ai_sable"],
  "perspectives": {
    "ai_bram": {"trust": 2, "stance": "warm"},
    "ai_sable": {"trust": -2, "stance": "strained"}
  }
}
```

This prevents a common false symmetry: Sable can distrust Bram even while Bram still trusts Sable.

## Commitment -> relationship rule

Only a transition to `fulfilled` or `broken` matters.

```text
fulfilled -> beneficiary perspective toward promisor +1 trust
broken    -> beneficiary perspective toward promisor -2 trust
```

Visibility is preserved. If the beneficiary could not observe a private commitment transition, their relationship state is not changed by it.

## Current goal stack

The baseline objective is never overwritten.

Derived priorities currently use conservative fixed classes:

```text
active commitment       88
broken commitment       82
injury pressure         70+
relationship conflict   74
baseline private goal   58
known clue              50
trusted coordination    43
```

These numbers order prompt attention; they are not psychological measurements.

When temporary pressures disappear, the baseline objective naturally returns to the top.

## Relationship arc seeds

Arc seeds do not predict or cause events. They only answer: *given the relationship state that canon already established, which existing authored dramatic question is currently relevant?*

Rough mapping:

```text
neutral/stable                  -> initial_balance
negative trust/conflict         -> stress_test
fulfilled commitment / high trust with commitment history -> reckoning
```

Every returned arc frame carries `derivedNotCanonical=true`.

## Social mechanics integration

Before a social resolution, the target's canonical perspective toward the acting character can override the base attitude:

```text
trust <= -3 / hostile -> hostile
trust < 0 / strained  -> wary
trust >= 2 / trusted  -> favorable
```

The existing social-posture modifier then handles the mechanical consequence. This means relationship history has an observable rules effect without inventing a separate relationship check system.

## Prompt integration

`character_development_prompt_frame()` adds a bounded frame to the normal actor call:

```text
Current character development ...
- priority 88: Honor the active commitment ...
- priority 74: Manage the strained relationship ...
Relationship state you currently know:
- Sable: trust=-3; stance=strained; ...
Adaptive posture: risk=cautious; cooperation=guarded.
```

No planner/critic/reflection call is added.

## Privacy

- raw development runtime is server-internal;
- player view receives only their own projection;
- derivation begins from actor-scoped beliefs;
- a Sable-only clue can affect Sable's goals without appearing in Bram's projection;
- private commitments cannot create trust changes for unaware beneficiaries.

## Compatibility and migration

`seed_relationship_baselines()` imports pre-existing directional `relationshipMap` data once. It does not overwrite an existing v282/v283 canonical relationship record.

Legacy v282 scalar relationship records remain readable until a directional update supplies explicit perspectives.

## QA

Primary tests:

```bash
python -m pytest -q tests/test_v283_character_development_from_canonical_history.py
python qa/jdr_character_development_probe.py
```

The synthetic probe is a wiring/causality regression, not a real-model psychological-quality benchmark.
