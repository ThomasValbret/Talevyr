# Graphwrite-RPG v284-2 — Evidence Quality, Causal Episodes & Ambivalence

## Purpose

v284-1 introduced a conservative distinction between temporary adaptation and durable-but-revisable character evolution. v284-2 does **not** add a second psychology system. It improves the quality of the evidence that is allowed to feed that existing consolidation layer.

The central rule is:

> Repetition is not enough. Durable evolution needs repeated **distinct, causally informative canonical episodes**, or an already-trusted explicit major/transformative development signal.

The module remains derived from the v281/v282 canonical timeline and consequence facts. It adds no provider call.

## What already existed before v284-2

The project already had:

- v281 canonical timeline, fact versions and role-scoped beliefs;
- v282 typed consequences (`commitment`, `possession`, `injury`, `clue`, `relationship`, `npc_status`, `location_state`);
- v283 current character-development priorities and directional relationships;
- v284-1 durable adaptation states (`forming`, `consolidated`, `challenged`, `retired`);
- explicit trusted `developmentSignals` for cases the deterministic/operator path knows are genuinely important.

v284-2 reuses all of these. The new module `branch_demo/development_evidence.py` only synthesizes a few high-confidence candidates from structured canonical data.

## Non-goal: failure counting

The following is explicitly invalid:

```text
failure
failure
failure
→ aversion
```

A failed lockpick, missed shot, failed negotiation and bad climb do not share a psychologically meaningful cause merely because all are failures.

Generic `action_resolved` failures therefore create **no** v284-2 evolution evidence.

## Identified hostile injury episodes

An injury can contribute to an aversion toward an actor only when the canonical injury record contains all of the required causal information:

```json
{
  "actorId": "ai_bram",
  "incidentId": "raider-hit-03",
  "causedByActorId": "npc_raider",
  "causeType": "hostile_actor",
  "severity": 2
}
```

Accepted hostile cause types are deliberately narrow:

```text
hostile_actor
betrayal
malicious_action
```

`accident`, `hazard`, `self`, `unknown` and missing cause types do not infer an interpersonal aversion.

Default consolidation:

```text
candidate after >= 2 distinct incidents
consolidated after >= 3 distinct incidents
                  >= 2 distinct rounds
                  severity score >= 5
```

A wound updated three times with the same `incidentId` counts once. This prevents a single injury that worsens over several state writes from masquerading as three separate traumatic episodes.

A severe single event still does **not** auto-consolidate merely from severity. One-event transformative development remains the explicit trusted v284-1 path (`developmentSignals` + major/transformative + durable hint).

## Costly support and internalized debt

A fulfilled commitment or support episode can contribute to `internalized_debt` for the beneficiary when the canonical record establishes an objective cost borne by the helper.

Example:

```json
{
  "promisorActorId": "human_1",
  "beneficiaryActorIds": ["ai_bram"],
  "status": "fulfilled",
  "costLevel": "high",
  "costBearerActorId": "human_1",
  "supportType": "sacrifice",
  "supportEpisodeId": "alice-sacrifice-02",
  "sacrifice": true
}
```

Cost levels:

```text
none        0
routine     1
meaningful  2
high        3
extreme     4
```

Only `meaningful`, `high` and `extreme` are eligible by default, and the cost must be tied to the helper (`costBearerActorId`) or explicitly represented as a structured sacrifice/costly-support episode.

Default consolidation:

```text
candidate after >= 1 eligible costly-support episode
consolidated after >= 2 distinct episodes
                  >= 2 distinct rounds
                  cost score >= 5
```

Routine help does not generate an `internalized_debt` candidate.

### Costly promises versus trivial promises

The existing v283 commitment-to-relationship implication is preserved, but a **trusted** fulfilled `high`/`extreme` cost commitment moves beneficiary trust by `+2` instead of the ordinary `+1`.

This means two genuinely costly fulfilled commitments can provide stronger relationship history than two trivial promises without adding a special loyalty call.

Broken commitments keep the existing negative default (`-2`); v284-2 does not infer that a declared cost was actually paid when the promise was broken.

## Same-call GM proposals are not durable-development evidence

v282 allows the normal GM generation to append grounded world-consequence proposals. Those proposals remain untrusted for psychology.

v284-2 therefore ignores canonical fact versions whose source begins with:

```text
gm_same_call_proposal
```

for structured development synthesis.

The same source also cannot claim the `high/extreme` cost trust bonus. A model may narrate and propose a consequence, but it cannot obtain a stronger durable psychological effect merely by declaring its own prose a sacrifice.

This supplements the v284-1 rule that same-call GM proposal blocks have explicit `developmentSignals` stripped before automatic commit.

## Episode identity for explicit development signals

Trusted deterministic/operator code may now attach:

```json
{
  "episodeKey": "rescue-at-the-north-gate"
}
```

to an explicit `developmentSignal`.

If three canonical records all describe the same underlying event with the same `episodeKey`, they count as **one** episode for repetition thresholds. The strongest/latest item for that episode is retained.

Without an `episodeKey`, the canonical event ID remains the episode identity.

This prevents denormalized records (injury + inventory loss + relationship update from one scene) from manufacturing repetition when trusted code knows they belong to one episode.

## Ambivalent relationships

v284-1 derived directional loyalty or aversion from relationship trust history. This becomes misleading when the same relationship repeatedly swings in both directions.

v284-2 derives `ambivalence` when all of the following are true by default:

```text
positive trust-delta score >= 2
negative trust-delta score >= 2
direction switches >= 2
distinct rounds >= 3
```

If current trust remains close to neutral (`abs(trust) <= 1`), ambivalence is `consolidated` and directional loyalty/aversion for that pair is suppressed from the durable projection.

Example:

```text
0 → +2 → -1 → +1 → 0
```

becomes:

```text
ambivalence toward Sable = consolidated
```

not:

```text
loyalty toward Sable = consolidated
aversion toward Sable = consolidated
```

If later history moves strongly and sustainably in one direction, the ambivalence becomes `challenged` and a directional adaptation may consolidate again. The oscillating history remains in evidence/provenance.

## Evidence-quality diagnostics

Derived adaptations can now expose compact evidence metadata such as:

```json
{
  "episodeCount": 3,
  "evidenceScore": 5,
  "distinctRounds": 3,
  "evidenceQuality": {
    "causalSpecificity": "identified_hostile_actor",
    "uniqueIncidentCount": 3,
    "severityScore": 5,
    "genericFailureInference": false
  }
}
```

Relationship ambivalence records additionally expose positive/negative scores and direction-switch count.

These values are diagnostic heuristics, not psychometric measurements.

## Policy surface

`characterEvolutionPolicy` remains the existing API/config escape hatch. v284-2 extends it with:

```json
{
  "mode": "conservative_evidence",
  "ambivalence": {
    "minPositiveScore": 2,
    "minNegativeScore": 2,
    "minDirectionSwitches": 2,
    "minDistinctRounds": 3,
    "neutralTrustAbsMax": 1
  },
  "evidenceSynthesis": {
    "enabled": true,
    "injuryByIdentifiedHostileSource": {
      "minCandidateIncidents": 2,
      "minIncidents": 3,
      "minDistinctRounds": 2,
      "minSeverityScore": 5
    },
    "costlySupport": {
      "minCandidateEpisodes": 1,
      "minEpisodes": 2,
      "minDistinctRounds": 2,
      "minCostScore": 5,
      "acceptedCostLevels": ["meaningful", "high", "extreme"]
    }
  }
}
```

These remain expert/API settings. v284-2 does not add another player-facing setup panel.

## Save compatibility

No database schema migration is introduced.

`characterEvolutionRuntime` is derived and versioned. A v284-1 save is rebuilt under `character_evolution_depth_v2` from its canonical timeline/facts.

Crucially, v284-2 does **not** fabricate missing historical causality:

- an old injury without `incidentId` and identified hostile source remains an injury;
- an old fulfilled commitment without structured cost remains a fulfilled commitment;
- an old relationship history is still usable because its directional trust versions already existed.

No retroactive psychological story is invented during migration.

## Model-call cost

All v284-2 evidence synthesis is local/deterministic.

```text
additional provider calls = 0
```

The actor still receives the resulting durable frame inside the existing one actor-generation call.

## Truth statement

The runtime identifies itself as:

```text
derived_from_canonical_history_with_structured_evidence_quality_not_independent_psychology
```

This wording is deliberate. v284-2 does not claim to infer real psychological states. It maintains a conservative game-state projection that can make character behavior more historically coherent.

## QA

Dedicated unit tests:

```bash
python -m pytest -q tests/test_v284_2_evidence_quality_and_ambivalence.py
```

Structural probe:

```bash
python qa/jdr_evolution_evidence_quality_probe.py
```

The probe checks:

- generic failures create no evolution;
- three distinct hostile injuries from the same identified actor can consolidate aversion;
- repeated costly support can consolidate internalized debt;
- relationship oscillation consolidates ambivalence;
- simultaneous durable loyalty+aversion is suppressed in the central ambivalence case;
- behavior prompts change accordingly;
- four actor decisions still use exactly four provider calls.

## Explicit non-goals

v284-2 does not add:

- latent-trait inference from arbitrary prose;
- sentiment analysis;
- trauma diagnosis;
- automatic moral-value inference;
- a psychology LLM;
- a relationship LLM;
- generic failure → aversion inference;
- retroactive causal reconstruction of old saves;
- an ontology of dozens of personality traits.

The next improvements should come from wiring more **objective causal metadata where the existing deterministic runtime truly knows it**, not from weakening these evidence gates.
