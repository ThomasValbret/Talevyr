# Narrative-first adjudication — v286

## Doctrine

Graphwrite-RPG treats tabletop role-playing as a fiction-first activity. Rules structure uncertainty and consequences, but the GM remains the normal narrative and adjudicative interface.

The default path is therefore:

```text
player / AI-PC intent
        ↓
deterministic rules suggestion
        ↓
ONE GM call
  - understands the fiction
  - sees the suggested mechanical outcome
  - may accept/adapt it according to authority policy
  - narrates one coherent table-facing beat
        ↓
validated ruling
        ↓
canonical consequences / timeline
```

The deterministic engine is still authoritative about transactionality, provenance, permissions, already committed facts, dice values and persistence. It is not a second GM voice.

## Why this replaces the v285 default

v285 proved that local deterministic exposition could avoid provider calls. That remains useful as a fallback and explicit legacy mode, but using it as the normal economy profile weakens the core RPG experience: the table receives mechanical summaries where a GM should integrate fiction, pacing, tone and consequences.

v286 therefore optimizes **around narration**, not **away from narration**.

## GM ruling policies

### `adaptive` — default

Rules are strong suggestions. The GM may change the current outcome/progress/threat inside configured bounds when fiction, fairness, pacing or earned advantage justify it.

Every adaptation must include a reason and is logged.

### `table_fiat`

For tables that want stronger traditional GM authority. The GM may adapt the current result beyond the normal bounded shift and may return `mode=waive` when the fiction establishes that the current roll should not have applied.

Example:

```json
{
  "mode": "waive",
  "outcome": "freeform",
  "progressDelta": 0,
  "threatDelta": 0,
  "reason": "The door was already established as unlocked; no roll was needed."
}
```

This only affects the **current uncommitted beat**. It cannot retroactively rewrite canonical events already stored.

### `advisory_only`

The GM narrates, but the current mechanical result is locked. Useful for rules-strict tables.

## Hidden ruling metadata

The same GM call ends with a compact hidden block:

```text
<gm_ruling>{...}</gm_ruling>
```

It is parsed before public normalization and never appears in player-facing narration. It does not require a second LLM call.

A malformed or forbidden ruling never silently becomes canon.

## Single narrative beat

After a successful narrative-first GM call:

- `physical_world_exposition` remains structured evidence/memory;
- `social_world_exposition` remains structured evidence/memory;
- scene transition and proactive-world bookkeeping remain state transitions;
- none of those is emitted as an additional public GM paragraph for the same beat.

If the GM provider fails or the ruling payload is invalid in a way that would make narration inconsistent with the committed result, deterministic exposition remains a continuity fallback.

## Generative economy

Economy is now defined as **protect the important calls, remove the auxiliary calls**.

The economy preset allows two live calls per turn and reserves one slot for `gm_presenter`. This supports a common solo beat:

```text
AI-PC decision  → 1 call
GM narration    → 1 call
```

A second auxiliary actor/critic call cannot consume the reserved GM slot.

The direct pipeline costs one GM call. The explicit legacy layered pipeline may cost:

```text
rules arbiter → narrator → GM
3 calls
```

v286 does not count the two absent legacy calls as fake “money saved”; its probe simply demonstrates the routing difference.

## Relationship with deterministic outcomes

`deterministic_local_legacy` remains available for:

- provider outage;
- deliberately mechanical tables;
- regression/A-B comparison;
- emergency continuity.

It is no longer the narrative-first default.

## Current integrity limitation

Structured opposed-social resolution is temporarily marked `mechanicalLock` because downstream social-resolution data still assumes its exact result band. The GM can interpret and narrate that result, but changing the band would currently risk an internal mismatch.

This is an explicit integrity boundary, not a claim that real GMs should never alter social rulings. A later refactor can move that subsystem onto the same ruling-before-canon contract.

## Truth boundaries

The GM may change the **current ruling** according to policy. The GM may not:

- rewrite an already committed event;
- expose secrets it was not permitted to use;
- bypass capability/command boundaries;
- turn untrusted same-call metadata into durable psychology;
- force the prepared scenario by inventing a ruling solely to return players to a planned branch.

The guiding hierarchy is:

```text
fiction and agency
       ↓
GM adjudication
       ↕
rules suggestion + canonical state
       ↓
one narration
       ↓
new canon
```
