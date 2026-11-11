# v288 — Twelve-turn playtest adaptation guide

## Why this pass exists

A rule contract can be internally coherent and still feel wrong at the table. v288 therefore treats actual turn flow as evidence. The reference corridor is one human, two AI player characters, one low-density NPC and an AI GM using Graphwrite Adventure.

## Rule truth found by play

### No-roll means no-roll

`Graphwrite Adventure` declares movement and assistance as actions that do not intrinsically require a check. Before v288 the engine still auto-rolled any non-freeform action. The rule contract now controls this path: a check is added only when the GM identifies real uncertainty/cost.

### Structured choices are affordances, not scripts

For structured scenes, AI-controlled actors receive a compact list of legal actions, costs, check hints and targets. They answer in the same provider call with:

```
ACTION: search
TARGET:
TEXT: Sable fouille les niches du mur...
```

The public table sees `TEXT`, while `ACTION` and `TARGET` ground the mechanics. Graphwrite Freeform does not use this protocol.

### Clarification follows semantic need

An explicit `move`, `attack`, `protect`, etc. with a valid structured contract is already mechanically intelligible. Running a semantic clarity LLM before it added latency and could block perfectly usable actions. v288 bypasses that check for nonsemantic structured actions only. Search, study, parley and other meaning-bearing actions can still require clarification.

## Opening doctrine

There are now two useful opening paths:

- Economy/local fallback: deterministic, compact and language-safe. It may be less specific, but it does not mix untranslated pack prose into a French table.
- Balanced/Rich provider opening: one preparatory GM generation can turn the compiled seed into table-ready prose. When it succeeds, it replaces the bootstrap history row and becomes the world-memory baseline; players do not hear two openings.

World/rules selection also guides omitted scenario/cast selection by thematic affinity. This affects only defaults; explicit ids remain authoritative.

## Participation and generation budget

A subtle budgeting bug was exposed by the playtest. AI decision generation occurs before `submit_action` increments `state.turn`. Counting it against the previous turn meant Economy could reserve its final slot for the previous GM beat and deny the next AI player's decision.

v288 supports an upcoming-turn offset for that specific decision call:

```
previous turn GM          -> r1:t0
next AI decision (pre-action) -> r1:t1
next GM beat              -> r1:t1
```

This keeps the v286 doctrine intact: Economy protects both the actor who must actually decide and the GM who must narrate the resulting beat, while still limiting auxiliary calls.

## What the playtest does not prove

The probe uses deterministic scripted provider output so action diversity and narrative quality are not real-model claims. It proves wiring, pacing, participation opportunity, budget availability, language-safe opening fallback and rule-contract behavior. A later human/real-provider session is still required for fun, prose quality, tactical balance and perceived agency.
