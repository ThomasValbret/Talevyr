# Graphwrite-RPG v283 — Character Development from Canonical History

## Executive result

v283 does not add a new psychology subsystem. It audits and reconnects mechanisms that were already present but separated across authoring, social resolution, temporal memory and agent prompting.

The pass makes four existing ideas operational together:

1. **relationships** become directional canonical perspectives rather than one mostly symmetric trust scalar;
2. **commitments** can alter later relational trust when their fulfillment/breach is actually observable;
3. **baseline goals** (`privateObjective`) remain stable identity anchors while canonical history creates temporary current priorities;
4. **behavior** receives a compact derived development frame in the same already-required actor generation call.

The result remains subordinate to v281/v282 truth. `characterDevelopmentRuntime` is a reconstructible projection, not another source of canon.

## What already existed and was reused

The targeted audit found substantial pre-existing material:

- `campaign_studio.relationshipDramaModel`: campaign-level phases, long-arc seeds, fracture-without-collapse guidance and endgame questions;
- `characters.relationshipMap`: directional authored/prepared relationship rows (`fromActorId` -> `toActorId`) with relation, pressure and trust;
- `characters.relationshipArcs` and per-actor `relationshipArcSeeds`: phase questions and scene hooks for a pair;
- actor `privateObjective`: already preserved into runtime since v280 and already delivered to the character prompt;
- actor `socialPosture`: static/derived social-mechanics posture;
- v280 `actorBehaviorRuntime`: recent public choices used to limit repetition/convergence;
- v281 `actorBeliefRuntime`: actor-scoped temporal knowledge;
- v282 typed `relationship` and `commitment` consequences.

The defect was therefore mainly **disconnection**. The campaign could author a relationship arc, v282 could record a changed relationship, and the agent could have a private objective, without those layers forming one current, auditable decision context.

## Implemented architecture

### Directional relationship canon

The v282 `relationship` family now supports a `perspectives` map. For a Bram/Sable pair, Bram can trust Sable while Sable simultaneously distrusts Bram.

Existing `characterControl.relationshipMap` rows are imported once as baseline canonical relationship facts. Existing canonical pairs are never overwritten by the seed migration.

A v282 normalization bug was found and fixed: actor IDs frequently contain underscores while consequence IDs are slug-normalized to hyphens. Some relationship lookups reconstructed a non-normalized key, so repeated trust updates could fail to find the existing record and restart from zero. v283 uses one canonical relationship-ID function consistently.

### Observable commitments affect relationships

A commitment transition can create a directional relationship implication:

- `fulfilled`: beneficiary trust toward promisor +1;
- `broken`: beneficiary trust toward promisor -2.

This is deliberately asymmetric. Fulfilling a promise to Alice changes **Alice's** view of Bram; it does not silently rewrite Bram's opinion of Alice.

The implication also respects visibility. A private vow known only to Bram cannot magically change Alice's trust when Alice never observed either the promise or its fulfillment/breach.

### Stable identity, dynamic current goals

`privateObjective` remains the baseline objective and is never rewritten by v283.

A derived goal stack is rebuilt from the actor's current canonical beliefs. Current priority classes include:

- `commitment` — honor an active promise;
- `repair_or_reckon` — deal with a broken promise;
- `injury_pressure` — act as an injured character rather than an unharmed one;
- `relationship_conflict` — account for a strained/hostile relation;
- `trusted_coordination` — coordination is credible but not mandatory;
- `known_clue` — use/protect a clue the actor actually knows;
- `baseline_goal` — the original private objective.

These priorities are deterministic projections. When a commitment is fulfilled and an injury clears, the dominant goal naturally returns toward the baseline objective.

### Relationship arcs reused, not promoted to truth

Existing per-character `relationshipArcSeeds` are now consulted only after canonical relationship evidence exists.

They provide a private interpretive frame such as:

- `initial_balance`;
- `stress_test`;
- `reckoning`.

The frame contains an authored/prepared question and optional scene hook, and is explicitly marked `derivedNotCanonical=true`.

Therefore a prepared arc cannot force a betrayal, reconciliation or relationship state. It can only help the character interpret a relationship state that canon has already established.

### Actual mechanics use relationship history

The existing social resolution path now overlays the target's canonical perspective toward the acting character onto `targetSocialPosture`.

Examples:

- strongly negative trust / hostile stance -> hostile social attitude;
- mildly negative trust / strained stance -> wary;
- strongly positive trust / trusted stance -> favorable.

The existing social-posture modifier then influences the mechanical resolution. Relationship history therefore affects more than prose.

### Prompt integration with zero additional calls

AI PCs/NPCs receive a bounded `Current character development` frame inside their normal generation prompt.

It includes only a few top priorities, known relationship states and adaptive posture. It does not run a planner, critic, reflection model or relationship judge.

`actorBehaviorRuntime` remains responsible for short recent-choice trajectory; v283 does not duplicate it.

### Privacy

Raw `characterDevelopmentRuntime` is removed from player projections.

A player receives only `view.characterDevelopment` for their own actor. The derived projection is built from that actor's v281 beliefs, so a private clue known only to Sable can change Sable's current priorities without appearing in Bram's or a human viewer's development context.

## Migration behavior

Pre-v283 sessions can lazily seed canonical relationship baselines from their existing `relationshipMap` when first loaded. No relationship is invented when no baseline exists. Existing canonical relationship records take precedence and are never overwritten by the migration seed.

## Generation cost

v283 adds **zero development-specific model calls**.

The structural probe performs four separate character decisions and observes exactly four provider calls. Goal-stack rebuilds, commitment implications, relationship projections and arc-phase selection are local deterministic work.

The v282 generation-cost policy remains authoritative. The probe advances real turn numbers between decisions so the Economy profile still enforces its one-call-per-turn budget rather than being bypassed for the test.

## QA findings

### New v283 tests

12 tests cover:

- reuse of existing directional relationship maps;
- target-only relationship changes from social resolution;
- directional fulfilled/broken commitment implications;
- private commitment visibility (no magical trust update for an unaware beneficiary);
- dynamic goal stack without rewriting `privateObjective`;
- return to baseline after obligations/injury resolve;
- private clue affecting only the informed actor;
- relationship history affecting social mechanics;
- same-call AI prompt integration;
- player-view privacy;
- bounded prompt frame;
- reuse of existing `relationshipArcSeeds` as derived, non-canonical guidance.

### Selected modern gates

v277-v283 selected tests: **60 passed**.

### Historical regression block

Historical/security/privacy block: **103 passed**.

### Probes

- v279 behavioral economy: green;
- v280 longitudinal behavior: green;
- v281 temporal memory: green;
- v282 consequences/cost: green;
- v283 character development: green.

The v283 probe reports, among other assertions:

```text
providerCalls                       4
oneCallPerDecision                  true
baselineDominantGoal                baseline_goal
pressureDominantGoal                commitment
brokenDominantGoal                  repair_or_reckon
recoveredDominantGoal               baseline_goal
behaviorChangedUnderCommitment      true
behaviorChangedAfterBreak           true
behaviorReturnsTowardBaseline       true
privateClueHiddenFromBramDevelopment true
privateCluePresentForSableDevelopment true
sableRelationshipTrustTowardBram    -3
sableRelationshipArcPhase           stress_test
socialPostureUsesCanonicalRelationship true
aliceTrustAfterBreak                -2
aliceTrustAfterFulfill              -1
extraDevelopmentModelCalls          0
```

The probe remains explicitly synthetic and does not claim real-model psychological fidelity.

## What v283 deliberately does not do

- It does not mutate personality traits after every event.
- It does not infer betrayal, forgiveness or attachment through a hidden LLM judge.
- It does not turn authored relationship arcs into predetermined canon.
- It does not create a probabilistic theory-of-mind model.
- It does not add a new memory database.
- It does not replace the v281 actor-belief boundary.
- It does not make a private commitment socially effective for an actor who never knew it existed.
- It does not claim human-quality longitudinal character development from synthetic tests.

## Architectural consequence

Graphwrite-RPG now has a continuous chain:

```text
authored baseline / private objective
              ↓
canonical events and consequences
              ↓
actor-scoped temporal beliefs
              ↓
derived current goals + relationship perspective + adaptive posture
              ↓
same existing character generation call
              ↓
new decisions
              ↓
new canonical history
```

That is materially different from static persona prompting: a character can keep the same identity while its immediate priorities, trust, risk posture and willingness to cooperate change because of what actually happened.

## Final release validation

Real HTTP smoke after the final privacy/relationship fixes and version bump:

```text
status       ok
turns        5
sceneStatus  resolved
progress     4
clockTarget  4
save         ok
API          Graphwrite-RPG 0.2.83
```

Additional identity/launch regression: v244 + v283 targeted block **17 passed**.

Exact file-hash comparison against the delivered v282 archive (excluding caches/bytecode):

```text
6 files added
7 files modified
0 files removed
```

The monolithic `qa/run_jdr_release_gate.sh` was also attempted after adding the v283 gate. In this execution harness the real HTTP smoke completed, the 103 historical block completed green and v277 completed 5/5; the outer command was then terminated by the same late-process timeout behavior observed in previous passes. The remaining modern blocks were already executed in fresh processes as a **60/60 v277-v283** selected suite, and all v279-v283 probes completed green. This is reported as a harness limitation rather than represented as a single completed wrapper run.
