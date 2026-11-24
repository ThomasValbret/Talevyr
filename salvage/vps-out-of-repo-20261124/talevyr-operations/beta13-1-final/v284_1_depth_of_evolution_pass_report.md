# Graphwrite-RPG — Passe 284-1

## Depth of evolution: temporary state vs durable-but-revisable character change

### Objective

The requested objective was to distinguish transient adaptation from changes that become durable after repetition or an event of sufficient importance, including possible aversion, consolidated loyalty, internalized debt, abandoned/replaced goals and durable relationship change — without giving an LLM omniscient authority to rewrite personality after every scene.

### Audit of the existing project before implementation

The first step was intentionally an audit, because v283 already sat on a long history of character systems.

| Existing component | Real role before v284-1 | Decision in v284-1 |
|---|---|---|
| `privateObjective` | stable private baseline objective | preserve; never destructively rewrite |
| `personalHistoryModel` | authored/backstory density | retain as preparation, not runtime truth |
| `partyAdversityModel` | configured pressure/adversity | retain; not automatically a durable trait |
| `partyRetentionModel` | reasons/costs for staying with group | retain as prepared pressure |
| directional `relationshipMap` | prepared initial relation frame | seed canonical relationship as v283 already does |
| `relationshipDramaModel` | campaign relationship dramaturgy | keep as authoring guidance |
| `relationshipArcSeeds` | private interpretive questions | keep derived/non-canonical |
| `socialPosture` | social-resolution modifiers | already connected to canonical relationship in v283 |
| `actorBehaviorRuntime` | recent choices / anti-repetition | keep separate from identity evolution |
| v281 temporal beliefs | who knows what and when | use as epistemic boundary |
| v282 consequences | typed durable campaign facts | use as evidence source |
| v283 character development | current goals/posture | keep as temporary/current level |

No pre-v284 runtime was found that reliably performed the missing operation: **promote repeated canonical experience into a durable-but-revisable adaptation while retaining provenance and role-scoped knowledge**.

### Architecture chosen

```text
canonical history
    ↓
role-scoped evidence
    ↓
characterEvolutionRuntime
    ├── forming candidates
    ├── consolidated adaptations
    ├── challenged adaptations
    ├── retired adaptations
    └── baseline-goal state
    ↓
characterDevelopmentRuntime v2
    ↓
existing one-call actor generation
```

`characterEvolutionRuntime` is explicitly a derived projection. It cannot mutate canonical history and it is reconstructible from it.

### Promotion rules

#### Repeated explicit evidence

Default gate:

- at least 3 evidence events;
- at least 2 distinct rounds;
- at least 6 evidence-score points.

#### Directional relationship history

The existing canonical relationship version history is reused directly. The default gate is:

- at least 2 trust-changing episodes;
- at least 2 distinct rounds;
- cumulative absolute directional trust delta >= 3;
- current trust >= +2 for loyalty or <= -2 for aversion.

This yields a meaningful distinction between a current trust score and a history-supported bond/aversion.

#### One major event

A single event can consolidate an adaptation only if trusted canonical metadata explicitly provides:

- `salience = major|transformative`;
- `durableHint = true`.

The runtime does not infer this from dramatic prose.

### Explicit signal vocabulary

The first-part vocabulary is deliberately narrow:

- `aversion`;
- `loyalty`;
- `internalized_debt`;
- `value_shift`;
- `goal_revision`.

A signal may reinforce, challenge or retire an adaptation. Evidence event IDs, counts, scores, rounds and first/last sequence numbers are retained.

### Goal revision

Goal abandonment is treated as particularly high-risk for false inference.

v284-1 therefore refuses to infer abandonment from:

- not pursuing the goal recently;
- failing repeatedly;
- a model saying the character "seems to have moved on";
- temporary conflict with a current priority.

Only explicit trusted canonical development evidence can perform:

- `abandon_baseline`;
- `replace_baseline`;
- `restore_baseline`.

The old `privateObjective` remains stored for provenance. `characterDevelopmentRuntime` simply stops scheduling it as the active baseline while the revision is in force.

### Anti-omniscient-LLM boundary

v282 can use a structured helper block in the normal GM call to propose grounded canonical consequences. v284-1 does **not** allow that same block to self-certify psychological development.

Before an auto-grounded GM proposal is committed, any `developmentSignals` field is removed.

Thus:

```text
same-call GM model
→ can propose grounded world consequence
→ cannot auto-promote durable character psychology
```

Operator/deterministic canonical code can supply a development signal explicitly.

### Epistemic boundary

Only events present in an actor's role-scoped belief history can count toward that actor's explicit development evidence.

A secret canonical event known only to Sable can therefore consolidate something for Sable while leaving Bram unchanged.

The global evolution runtime is stripped from player state. A player receives only `view.characterEvolution` for their own actor.

### Cost

No new provider call was introduced.

The v284-1 probe performs four actor decisions with exactly four provider calls while observing:

1. baseline behavior;
2. behavior after repeated loyalty evidence;
3. behavior after a major aversion event;
4. behavior after an explicit goal replacement.

The durable frame is appended to the existing v283 prompt only when there is something durable to report, and is bounded to three adaptations by default.

### QA results

#### New contracts

```text
13 passed
```

They cover:

- isolated injury remains temporary;
- repeated directional loyalty;
- repeated directional aversion;
- challenged aversion;
- single explicitly-major aversion;
- repeated internalized debt;
- no goal abandonment from non-pursuit;
- explicit goal replacement;
- challenge/retire lifecycle;
- same-call GM psychological auto-promotion blocked;
- malformed/unknown-actor signals rejected;
- disabled policy;
- durable-vs-momentary prompt semantics;
- role-scoped/private evolution in player view.

#### Modern v277–v284-1 gate

```text
73 passed
```

#### Current historical/security/privacy gate

```text
103 passed
```

#### Probes

```text
v279 behavioral economy       ok
v280 longitudinal behavior    ok
v281 temporal memory          ok
v282 consequence/cost         ok
v283 character development    ok
v284-1 depth of evolution     ok
```

The v284-1 probe reports:

```text
providerCalls                         4
oneCallPerDecision                    true
temporaryInjuryDidNotBecomeDurable    true
loyaltyConsolidated                   true
loyaltyPromotedBy                     repeated_directional_relationship_history
majorAversionConsolidated             true
majorAversionPromotedBy               major_canonical_event
baselineGoalStateAfterTransformativeEvent replaced
extraEvolutionModelCalls              0
```

#### Full repository pytest

Collection still fails on the same four legacy tests requiring unavailable `langchain_core` in the audit environment:

- v30;
- v32;
- v38;
- v39.

This is not attributed to v284-1.

#### Very old character/NPC tests

A targeted run of v107/v108/v124-v127/v164/v166 produced 21 passes and 15 failures. The failures were inspected. They are primarily pre-v277 API assumptions (mutations without capabilities/command IDs, bootstrap capability assumptions) or old asynchronous-preparation timing assumptions. The runtime was not weakened to satisfy those obsolete contracts.

### Scope deliberately deferred to 284-2 or later

v284-1 does not try to solve:

- automatic semantic attribution of causes for trauma/aversion;
- gradual decay/forgetting of durable adaptations;
- competing durable values and identity contradiction resolution;
- automatic goal generation;
- automatic value inference from arbitrary text;
- nonlinear relationship repair models;
- human-calibrated psychological validity;
- a GUI full of evolution thresholds.

The useful foundation is now in place: future mechanisms can add richer evidence producers without gaining authority to rewrite identity arbitrarily.

### Final release-gate behavior in this harness

The monolithic release script was also launched after all individual gates were green. In this environment it reproduced the same late-wrapper limitation seen in recent passes:

```text
HTTP smoke                         ok
historical/security/privacy       103 passed
v277 authoritative boundary         5 passed
then external command timeout while launching later fresh pytest stages
```

The later stages were therefore validated independently, where v277–v284-1 are **73/73** and all six probes are `ok`. This is reported as a harness/process-lifetime limitation rather than converted into a false monolithic-green claim.

### Exact delta against the shipped v283 archive

After removing one test-polluted fixture timestamp and re-comparing by SHA-256 per file:

```text
6 files added
9 files modified
0 files removed
```

No historical character asset, roster fixture or runtime DB is intentionally changed by this pass.
