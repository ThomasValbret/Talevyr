# Graphwrite-RPG v281 — Canonical timeline, temporal facts and role-scoped beliefs

## Purpose

v281 introduces a small authoritative temporal layer for campaign continuity. It is deliberately **not** an event-sourcing rewrite and **not** a vector-memory project.

The invariant is:

```text
committed game event / deterministic state change
        ↓
canonicalTimeline
        ↓
canonicalFacts (versioned current truth)
        ↓
actorBeliefRuntime (what each actor could know)
        ↓
bounded prompt projection
```

The existing memory cluster remains useful for retrieval, summaries and source material, but it is a **derived index** and cannot override canonical facts.

## 1. `canonicalTimeline`

The timeline is append-only within the session snapshot.

Each event contains:

- stable `id` (`evt_000001`, ...);
- monotonic `seq`;
- UTC timestamp;
- round and turn;
- scene snapshot;
- event `kind`;
- `canonicality` classification;
- compact summary;
- actor and optional targets;
- visibility (`shared`, `actors`, `gm_only`);
- actor visibility list when scoped;
- source and structured details;
- keys of canonical facts changed by the event.

The timeline records **what was committed or witnessed**, but not every sentence becomes a world fact.

Examples:

- `action_resolved` — committed mechanical resolution;
- `utterance` — witnessed expression, not automatically a factual proposition;
- `character_reply` — witnessed character speech;
- `private_observation` — observed only by selected actor(s);
- `session_state_established` — initial checkpoint;
- `legacy_snapshot_import` — honest migration checkpoint for an older save.

## 2. `canonicalFacts`

`canonicalFacts.facts` contains the current authoritative value for each structured fact key.

Examples:

```text
scene.status
scene.progress
scene.threat
actor.ai_bram.harm
actor.ai_bram.conditions
actor.ai_bram.progression
actor.ai_bram.lastOutcome
route.archive
commitment.bram.north_exit
```

When a fact changes, the previous current version is appended to `canonicalFacts.versions` with:

- the event that established it;
- the event that superseded it;
- validity interval;
- visibility and provenance.

This means `route.archive=open → sealed → reopened` remains auditable rather than being overwritten without history.

## 3. Role-scoped beliefs

`actorBeliefRuntime` is a derived epistemic projection.

An actor only receives:

1. timeline events visible to that actor;
2. fact mutations visible to that actor.

Therefore:

```text
Event 12 (shared): route.archive = open
    Bram believes open
    Sable believes open

Event 19 (private to Sable): route.archive = sealed
    canonical truth = sealed
    Sable believes sealed
    Bram still believes open

Event 27 (shared): route.archive = reopened
    canonical truth = reopened
    Sable believes reopened
    Bram believes reopened
```

This is intentional. The GM/operator can know the canonical truth while a character remains wrong because they did not observe the correction.

v281 does **not** yet model probabilistic confidence, deception belief, belief-about-belief or theory of mind. Those should only be added when real play requires them.

## 4. What enters prompts

### AI PC / NPC

The character receives a bounded frame:

```text
Campaign memory (only events/facts this character could know; newer facts supersede older ones):
Known current facts:
- Human 1 harm: 2
- Archive route: sealed
Remembered events:
- r3 t8 · Human 1 suffers a serious injury...
- r3 t9 · Sable alone sees the archive gallery seal...
```

The projection intentionally omits:

- canonical facts the actor cannot know;
- private events of other actors;
- old superseded values after the actor has learned the update;
- current scene facts already present elsewhere in the prompt;
- unbounded historical transcript.

### GM

The GM receives a compact authoritative timeline frame. It may include role-scoped canonical facts because the GM is the canonical authority.

The lexical/RAG block is labelled:

```text
Retrieved memory (derived index, non-authoritative)
```

Canonical temporal memory wins on conflicts.

## 5. Cost discipline

v281 adds no provider calls.

The canonical state may retain many events while each prompt receives only a small recent/fact window. The v281 probe accumulates 144 events and the character temporal prompt frame remains about 1.4k characters in the shipped fixture.

The initial `scene.*` facts remain stored canonically but are not repeated in temporal prompt frames because location/objective/danger/progress/threat already have dedicated prompt fields.

## 6. Mechanical action integration

After a mechanical action is fully resolved, v281 commits one `action_resolved` event containing:

- actor;
- action kind;
- outcome;
- progress/threat deltas;
- resulting scene clocks/status;
- roll/request metadata;
- original action text in audit details (not repeated in the temporal prompt summary).

Canonical fact mutations include current:

- scene location/objective/danger/status/progress/threat;
- acting actor harm;
- conditions;
- progression;
- last outcome.

The event is committed **after** deterministic state application so its facts reflect the resulting state, not a prediction.

## 7. Speech integration

A non-mechanical utterance creates a temporal event but no automatic world fact.

This distinction prevents:

> “I tell Bram the bridge is safe.”

from silently becoming:

```text
bridge.safe = true
```

Direct replies and GM conversational reactions can also be remembered as witnessed events. Private utterances are temporally visible only to sender/recipient according to the existing privacy intent.

## 8. Legacy save migration

When loading a pre-v281 session without a timeline, Graphwrite-RPG creates exactly one checkpoint:

```text
legacy_snapshot_import
```

Its summary explicitly says earlier chronology is unavailable.

Current scene/actor facts are seeded from the snapshot. v281 does **not** infer an invented chronology from old history text.

## 9. Player projection

Raw:

- `canonicalTimeline`;
- `canonicalFacts`;
- `actorBeliefRuntime`

are removed from player state projections.

The player receives only:

```text
view.temporalMemory
```

for their own actor, or the shared public projection for a spectator-like view.

This prevents a client from reading another character's private observation merely because it exists in the canonical session snapshot.

## 10. Current limits

v281 is intentionally conservative.

It does not yet provide:

- semantic extraction of arbitrary world facts from GM prose;
- automatic commitment extraction from every spoken promise;
- false beliefs caused by deception;
- confidence/probability on beliefs;
- long-term forgetting;
- relationship-state inference;
- cross-session campaign compaction;
- vector or graph storage for canonical truth.

The correct next steps should be driven by play evidence. A likely extension is a small set of **explicit fact/event mutation schemas** for injuries, inventory, relationships, commitments, locations and discovered clues, rather than a general LLM fact-extraction pass.
