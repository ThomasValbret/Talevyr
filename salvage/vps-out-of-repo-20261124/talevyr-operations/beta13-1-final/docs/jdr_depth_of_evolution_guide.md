# Graphwrite-RPG v284-1 — Depth of Evolution

## Purpose

v284-1 adds a conservative layer between **temporary adaptation** and **durable character change**.

It does not introduce a personality-rewriting agent, a psychology LLM, or a new source of campaign truth. The hierarchy is:

```text
canonical timeline / facts / consequences
        ↓
role-scoped beliefs
        ↓
characterEvolutionRuntime        ← durable-but-revisable consolidation
        ↓
characterDevelopmentRuntime      ← current priorities/posture from v283
        ↓
existing AI-PC/NPC generation call
```

The canonical history remains authoritative. Both development runtimes are derived projections.

## What already existed before v284-1

The project already had substantial character machinery:

- `privateObjective` as a stable private baseline goal;
- `personalHistoryModel` / personal-history controls;
- `partyAdversityModel` and adversity controls;
- `partyRetentionModel` and stay/walk-away pressures;
- directional `relationshipMap`;
- `relationshipDramaModel` and `relationshipArcSeeds`;
- `socialPosture` and mechanical social modifiers;
- v280 `actorBehaviorRuntime` for recent public choices;
- v281 canonical timeline, versioned facts and role-scoped beliefs;
- v282 canonical commitments, injuries, clues, relations, possessions, NPC/location state;
- v283 current priorities/posture derived from those consequences.

Those earlier authoring models describe **potential pressure and prepared arcs**. v284-1 does not promote them to psychological truth. Durable change is supported only by canonical experience the actor could know.

## Temporary versus durable

### Temporary / current state

v283 remains responsible for conditions such as:

- active injury pressure;
- an active promise;
- the immediate need to repair a broken promise;
- current relationship conflict;
- a recently learned clue;
- cautious/guarded/cooperative posture.

A single ordinary injury therefore does **not** create a permanent fear or aversion.

### Durable adaptation

v284-1 can consolidate:

- `loyalty`;
- `aversion`;
- `internalized_debt`;
- `value_shift`;
- `goal_revision`.

A durable adaptation is still revisable. Its states are:

```text
forming       enough evidence to track, not enough to treat as durable
consolidated  repeated/major canonical evidence crosses the policy gate
challenged    later canon strains a previously consolidated adaptation
retired       later canon explicitly/strongly supersedes it
```

The evidence history is retained when an adaptation is challenged or retired.

## Two promotion paths

### 1. Repeated evidence

Default explicit-signal threshold:

```text
>= 3 canonical evidence events
>= 2 distinct rounds
>= 6 evidence-score points
```

The threshold is intentionally conservative. Multiple copies of the same event do not count as multiple experiences.

### 2. Sufficiently important canonical event

A single event may consolidate an adaptation only when the trusted canonical mutation explicitly contains:

```json
{
  "salience": "major" | "transformative",
  "durableHint": true
}
```

This is not inferred from prose by default.

## Directional relationship consolidation

Relationships already had canonical directional trust in v283. v284-1 reuses the **version history** of that same fact instead of introducing a second relationship score.

Default relationship consolidation requires:

```text
>= 2 distinct trust-changing episodes
>= 2 distinct rounds
cumulative absolute directional trust delta >= 3
```

Then:

- current trust >= +2 can consolidate `loyalty`;
- current trust <= -2 can consolidate relational `aversion`.

If a consolidated loyalty later falls toward neutral it becomes `challenged`, rather than disappearing immediately. If later history crosses strongly into the opposite direction it can become `retired`.

This is the intended distinction between:

```text
"Bram currently trusts Sable"
```

and:

```text
"Bram has a history-supported loyalty to Sable that is now under strain"
```

## Explicit development signals

Trusted deterministic/operator code may attach bounded metadata to any canonical consequence:

```json
{
  "developmentSignals": [
    {
      "actorId": "ai_bram",
      "kind": "aversion",
      "subject": "underground fire",
      "effect": "reinforce",
      "salience": "major",
      "weight": 1,
      "durableHint": true,
      "note": "Severe canonical burn"
    }
  ]
}
```

Allowed kinds are deliberately small:

```text
aversion
loyalty
internalized_debt
value_shift
goal_revision
```

Signals are stored on the canonical event, not copied into the world fact. This prevents a signal from being accidentally repeated every time the underlying fact is versioned.

## Goal revision

v284-1 does **not** infer goal abandonment from inactivity, avoidance, repeated failure or LLM narration.

A baseline objective remains stored on the character. A durable goal revision requires explicit canonical evidence such as:

```json
{
  "kind": "goal_revision",
  "operation": "replace_baseline",
  "replacementText": "Get the survivors safely back to the city.",
  "salience": "transformative",
  "durableHint": true
}
```

Supported operations:

```text
abandon_baseline
replace_baseline
restore_baseline
```

`privateObjective` is never destructively rewritten. The derived development layer simply stops treating it as the active baseline goal when explicit canonical history says it was abandoned/replaced. This preserves provenance and permits later restoration.

## No omniscient psychology from the GM model

v282 allows a bounded same-call GM block to propose grounded world consequences. v284-1 explicitly strips `developmentSignals` from any such automatic commit.

Therefore:

```text
GM prose / same-call structured proposal
→ may ground an allowed world consequence
→ cannot auto-promote durable psychology
```

Durable development signals require deterministic or explicit operator canonical authority.

The model can narrate that someone seems shaken or devoted. That narration alone does not rewrite the character.

## Role-scoped evidence

An actor only consolidates explicit signals from canonical events present in that actor's `actorBeliefRuntime.eventIds`.

A private event known only by Sable can therefore change Sable's durable adaptation without changing Bram's.

Player views remove the global `characterEvolutionRuntime` and expose only:

```text
view.characterEvolution
```

for the viewing actor.

## Prompt cost

The new layer adds no model calls.

At most three durable adaptations are appended to the existing v283 character-development prompt frame, and only when such adaptations exist. The prompt explicitly labels them as **durable but revisable**, separate from momentary posture.

`qa/jdr_depth_of_evolution_probe.py` verifies four decisions through four provider calls.

## Configuration

Creation accepts an optional technical policy:

```json
{
  "characterEvolutionPolicy": {
    "mode": "conservative_evidence"
  }
}
```

`mode: "disabled"` keeps v283 current adaptation but disables v284-1 consolidation.

Threshold fields exist as internal/API escape hatches, but v284-1 intentionally does not add another player-facing setup panel. Tuning them should follow actual play evidence rather than exposing more knobs by default.

## Explicit non-goals for 284-1

Not implemented:

- automatic LLM personality rewriting;
- automatic trauma diagnosis;
- automatic value inference from every action;
- a universal trait vector;
- probabilistic theory of mind;
- automatic abandonment of goals from non-pursuit;
- personality embeddings;
- forgetting/decay curves;
- automatic reconciliation of contradictory identity evidence;
- a new relationship ontology.

Those would require a separate evidence and product decision. 284-1 only establishes the trustworthy consolidation boundary.
