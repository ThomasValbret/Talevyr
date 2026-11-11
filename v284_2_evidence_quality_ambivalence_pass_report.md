# Graphwrite-RPG — Passe 284-2

## Evidence Quality, Causal Episodes & Ambivalence

### Executive result

v284-2 improves the **input evidence** to the durable-evolution layer created in 284-1. The pass intentionally avoids a psychology agent or generic prose classifier.

The central change is from:

```text
repeated events → maybe durable change
```

to:

```text
distinct canonical episodes
+ explicit causal structure
+ enough temporal spread / cost / directional evidence
→ durable-but-revisable development candidate
```

The normal actor decision path still uses one provider generation. v284-2 adds zero evolution-model calls.

## Targeted audit of v284-1 before modification

v284-1 already had the correct consolidation boundary:

- temporary v283 pressures stayed separate;
- explicit trusted signals could form/consolidate/challenge/retire adaptations;
- directional relationship history could create loyalty/aversion;
- goal revision required explicit canonical evidence;
- same-call GM proposals could not directly inject `developmentSignals`.

The remaining weaknesses were evidence quality rather than missing architecture.

### Finding A — generic repetition was still too abstract

Explicit signals used event count, distinct rounds and a score. This was appropriate for trusted operator/deterministic signals, but there was no deterministic synthesis for common structured situations such as repeated injury from one known enemy.

### Finding B — one episode could be denormalized into several records

A single dramatic episode may update injury, inventory, relationship and clue state. v284-1 had no shared episode identity for explicit signals, so trusted code could accidentally over-count one event if it attached the same signal to multiple records.

### Finding C — relationship oscillation was represented awkwardly

The relationship history collected positive and negative trust deltas separately. A highly oscillating relation could therefore accumulate evidence for both loyalty and aversion rather than representing the durable pattern itself: ambivalence.

### Finding D — structured cost existed only informally

Commitments already affected directional trust, but a trivial fulfilled promise and a promise kept at serious personal cost moved trust identically. The canonical consequence record could preserve arbitrary metadata, but no normalized cost semantics were used by evolution.

### Finding E — same-call GM proposals had an indirect loophole

v284-1 stripped explicit `developmentSignals` from same-call GM consequence proposals. However, if future evidence synthesis simply trusted all canonical consequence fields, a model could indirectly create durable psychology by self-declaring `costLevel=extreme` or a hostile-causation field. v284-2 therefore classifies same-call proposal sources as non-authoritative for durable synthesis.

## Implemented architecture

### 1. Structured evidence synthesizer

New module:

```text
branch_demo/development_evidence.py
```

It reads only canonical fact versions visible to the actor and returns candidate rows compatible with the existing v284-1 evolution runtime.

It does not write new canon and does not call a model.

### 2. Hostile injury synthesis

Required structure:

```text
actorId
incidentId
causedByActorId
causeType in hostile_actor|betrayal|malicious_action
severity
```

Default durable threshold:

```text
3 unique incidents
2 rounds
severity score 5
```

Same incident ID is deduplicated across worsening/update versions.

No identified hostile source → no interpersonal aversion inference.

### 3. Costly support synthesis

A fulfilled support/commitment may count toward `internalized_debt` only when:

- the actor is a beneficiary;
- the helper is identified;
- the cost level is meaningful/high/extreme;
- the cost is tied to the helper or explicitly structured as sacrifice/costly support;
- the source is trusted canonical code/operator, not a same-call GM proposal.

Default durable threshold:

```text
2 unique costly-support episodes
2 rounds
cost score 5
```

### 4. Cost-sensitive fulfilled commitment trust

Normal fulfilled commitment:

```text
trust +1
```

Trusted `high`/`extreme` fulfilled commitment:

```text
trust +2
```

Same-call GM proposal sources cannot claim this bonus.

### 5. Ambivalence

New adaptation kind:

```text
ambivalence
```

Default detection:

```text
positive score >= 2
negative score >= 2
>= 2 direction switches
>= 3 distinct rounds
```

When current trust is near neutral, ambivalence consolidates and directional loyalty/aversion for the same pair is suppressed. Later sustained directional history challenges the ambivalence and can consolidate a directional adaptation again.

### 6. Episode-key deduplication

Trusted explicit `developmentSignals` may carry:

```text
episodeKey
```

Records sharing that key count as one episode. Without it, event ID remains the episode identity.

## Security / epistemic boundary

Same-call GM consequence proposals remain useful for world-state capture, but v284-2 does not trust them as psychological evidence.

The structured evidence synthesizer ignores fact sources beginning with:

```text
gm_same_call_proposal
```

Directional relationship fact versions with that source are also excluded from **durable evolution synthesis**, even though the current relationship world state itself may still update.

This preserves the principle:

```text
LLM may propose / narrate
≠
LLM self-certifies durable personality change
```

## Save compatibility

No SQLite migration.

The derived runtime version changes from:

```text
character_evolution_depth_v1
```

to:

```text
character_evolution_depth_v2
```

Existing v284-1 saves rebuild their derived projection from existing canon.

Missing historical fields are not fabricated. Old injuries without `incidentId`/hostile cause and old commitments without cost metadata simply do not participate in the new synthesis.

## Cost

Provider-call delta:

```text
0
```

The new logic is local scanning/deduplication of bounded canonical state. The prompt still receives the resulting compact development frame through the existing actor call.

## QA results

### Historical supported gate

```text
103 passed
```

### Modern v277–v284-2 selected contracts

```text
83 passed
```

### v284-2 dedicated tests

```text
10 passed
```

### Probes

All structural probes v279 through v284-2 are green, including the new evidence-quality probe.

The v284-2 probe verifies:

- generic failures create no evolution;
- three distinct hostile injuries from one identified actor consolidate aversion;
- two high-cost support episodes consolidate internalized debt;
- oscillating trust consolidates ambivalence;
- no simultaneous durable loyalty+aversion appears in the central ambivalence case;
- four actor decisions use exactly four provider calls.

## Important limitations

v284-2 only derives what the structured runtime can actually support.

It does **not** yet mean that every combat injury in normal play records an attacker. The current generic `action_harm` path often represents scene pressure against the acting character and therefore correctly records no interpersonal hostile source. More automatic causal wiring should be added only in resolution paths where the engine truly knows the responsible actor/event.

Likewise, ordinary help is not automatically classified as sacrifice. Costly-support synthesis requires structured cost/bearer metadata from a trusted path.

This is intentional: absent causal metadata is treated as unknown, not guessed.

## Product judgment

284-2 improves behavioral depth mainly by **refusing weak evidence**. This is preferable to adding a richer psychology ontology at this stage.

The next useful work is not another consolidation layer. It is to inspect the existing deterministic resolution paths and add causal metadata only where causation is already known with high confidence (for example explicit opposed attacks, explicit resource sacrifice or explicit rescue costs). That would increase coverage of v284-2 without relaxing its epistemic boundary.

## Final release validation note

Post-version real HTTP smoke under **Graphwrite-RPG 0.2.84.2** completed successfully:

```text
status       ok
turns        5
sceneStatus  resolved
progress     4
clockTarget  4
save         ok
```

The monolithic `qa/run_jdr_release_gate.sh` reproduces the process-lifetime limitation seen in prior passes in this execution harness: the HTTP smoke and the 103 historical tests complete successfully, then the outer `timeout 240` expires while later fresh pytest subprocess stages are running. The modern v277–v284-2 block and all probes were therefore also executed separately, where they complete normally. This is reported as a harness limitation rather than converted into a false monolithic-green claim.

## Exact delta versus v284-1

After removing generated caches/runtime DB files and comparing SHA-256 per path against the delivered v284-1 archive:

```text
6 files added
8 files modified
0 files removed
```

Added:

```text
branch_demo/development_evidence.py
tests/test_v284_2_evidence_quality_and_ambivalence.py
qa/jdr_evolution_evidence_quality_probe.py
docs/jdr_evolution_evidence_quality_guide.md
CHANGELOG_v284_2_EVIDENCE_QUALITY_AMBIVALENCE.md
v284_2_evidence_quality_ambivalence_pass_report.md
```
