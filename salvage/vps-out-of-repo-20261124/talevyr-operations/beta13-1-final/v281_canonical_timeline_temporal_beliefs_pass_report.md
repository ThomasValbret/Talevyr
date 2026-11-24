# Graphwrite-RPG — Passe v281

## Canonical Timeline, Role-Scoped Beliefs & Temporal Identity Evolution

### Objective

v280 established that AI PCs can receive genuinely distinct identities and sustain different trajectories. v281 addresses the next ceiling: their decisions must evolve from **what actually happened in the campaign**, while preserving private knowledge boundaries and the v279/v280 cost discipline.

The audit's target architecture was:

```text
canonical events/facts
        ↓
role-scoped memories
        ↓
derived summaries / lexical / embeddings
```

v281 implements the first usable version of that architecture without an event-sourcing rewrite and without adding a vector database.

## Main findings before implementation

1. The existing `history` is useful for presentation but mixes speech, narration, system messages and actual consequences. Treating it as truth would turn every generated sentence into canon.
2. The existing memory cluster is intentionally lexical/degraded. It is useful for retrieval, but unsuitable as the authority for temporal truth or supersession.
3. v280's `actorBehaviorRuntime` stores recent choices, not campaign facts. It can discourage repetitive moves but cannot answer “what changed in the world, when, and did this character see it?”.
4. Existing AI prompts already contained current scene and recent history. The temporal layer therefore had to add **non-duplicated longitudinal state**, not another full transcript.

## Implemented architecture

### 1. Canonical timeline

Added `canonicalTimeline`:

- append-only session events;
- monotonic sequence;
- round/turn stamps;
- scene snapshot;
- actor/target/source;
- visibility;
- canonicality class;
- fact keys changed by the event.

The timeline records committed/witnessed events. It does not automatically claim that arbitrary prose is factual.

### 2. Versioned canonical facts

Added `canonicalFacts`:

- current fact map;
- archived superseded versions;
- `validFromEventId` / `validToEventId`;
- source and visibility.

A fact correction therefore preserves provenance and temporal order.

### 3. Role-scoped beliefs

Added `actorBeliefRuntime`.

For each human, AI PC and NPC, the runtime tracks:

- event IDs they could observe;
- the latest fact value they personally learned;
- source event and learning sequence.

The key behavior is epistemic divergence:

```text
shared route=open
→ Bram=open, Sable=open

private to Sable route=sealed
→ canonical=sealed
→ Sable=sealed
→ Bram=open

later shared route=reopened
→ canonical=reopened
→ Bram=reopened, Sable=reopened
```

### 4. Mechanical actions commit after resolution

One `action_resolved` canonical event is committed after deterministic state mutation. It carries compact result semantics rather than re-copying the player's full verbatim declaration into future prompts.

Current facts synchronized include:

- scene clocks and status;
- actor harm and conditions;
- actor progression;
- actor last outcome.

### 5. Speech is remembered without becoming truth

Non-mechanical utterances and direct replies enter the timeline as witnessed events. They do not automatically mutate canonical world facts.

This prevents dialogue such as “the door is unlocked” from becoming authoritative merely because someone said it.

### 6. Prompt integration

AI PCs/NPCs receive:

- only events/facts visible to them;
- a bounded recent window;
- no peer private facts.

The GM receives a small authoritative frame.

The existing retrieval block is explicitly labelled non-authoritative.

### 7. Player privacy

Raw canonical stores are removed from player projections. `view.temporalMemory` exposes only the viewer's role-scoped projection.

### 8. Legacy migration

A pre-v281 snapshot receives one `legacy_snapshot_import` event. The runtime states that prior chronology is unavailable and seeds only current facts. No retroactive story is invented.

## Cost / pacing result

No model calls were added.

v279 economy probe after v281:

- clear addressed conversation: **1 call** default vs 4 legacy;
- contextual ambiguity: **2 calls**;
- normal GM resolution: **1 call** default vs 3 legacy.

Current user-prompt character counts in the probe:

- clear addressed default: **1,851**;
- normal GM resolution: **6,197**;
- legacy GM chain: **18,274**.

The v281 temporal probe accumulates **144 timeline events** while keeping the bounded character temporal frame at **1,435 characters**.

## Behavioral temporal probe

`python qa/jdr_temporal_memory_probe.py` returns `status=ok` and verifies:

- 144 events retained;
- private fact supersession;
- Bram adapts after observing a public human injury;
- Sable adapts after a route fact only she knows;
- Bram does not receive Sable's private route state;
- later shared correction updates both actors;
- exactly four provider calls for four actor decisions;
- zero additional temporal-model calls;
- one GM call;
- GM prompt contains authoritative timeline context;
- no private route leak in human view;
- state survives persistence/reload;
- prompt remains bounded after >100 events.

This is a structural synthetic proof, **not** a real-model personality-quality claim.

## QA

Validated after implementation:

```text
historical v245-v276 + launcher/security/privacy: 103 passed
v277 authoritative session boundary:               5 passed
v278 durable provider effects:                     6 passed
v279 behavioral economy:                           7 passed
v280 longitudinal character agency:                8 passed
v281 temporal memory:                              8 passed
```

The v279 economy probe, v280 longitudinal probe and v281 temporal probe are all green. A real HTTP smoke against `Graphwrite-RPG 0.2.81` also reached five turns, resolved the scene and created a save snapshot.

The monolithic release wrapper in this execution harness completed the HTTP smoke and all 103 historical tests, then was stopped by the harness during the later fresh-process stages. Those v277-v281 stages were therefore rerun independently and all passed as listed above.

## Regressions found and corrected during the pass

### Duplicate old player action in AI prompt

The first temporal action summary repeated the original freeform action text. This caused a round-1 human declaration to appear again in round-2 AI prompts, violating the existing v275 causal-context contract.

Fix: canonical action summaries now contain actor + action kind + outcome + state deltas. Original text remains audit metadata, not recurring prompt material.

### Prompt cost inflation

The first implementation repeated scene location/objective/progress/threat already present in live prompts.

Fix: `scene.*` remains canonical but is filtered from temporal prompt projection. This restored the v279 cost envelope.

### Historical async-preparation timing

A v271 test showed a transient preparation race in one batch run. Reproduction under the intended historical compatibility environment passed; no temporal-memory code change was made to preparation state. The full historical block subsequently passed 103/103.

The real HTTP smoke exposed the same class of timing assumption in its QA client: `forceComplete` could be followed briefly by a stale background-worker write, so a fixed-timing handoff occasionally received the correct runtime `422` (preparation still blocking). The smoke client now performs a bounded retry of the authoritative `in_play` transition and re-applies the QA-only force-complete tick when that specific condition is observed. The production guard remains unchanged; the test now waits on product truth instead of CPU timing.

## Deliberate non-goals

v281 does not add:

- embeddings;
- knowledge graph;
- second memory LLM;
- automatic arbitrary fact extraction from narration;
- probabilistic beliefs;
- theory of mind;
- forgetting model;
- relationship inference;
- autonomous world simulation.

These remain possible future extensions, but should earn their complexity through observed play failures.

## Recommended next pass

The next useful step is **explicit semantic fact families**, not generic memory infrastructure. Candidate v282 scope:

- commitments/promises;
- possession/inventory transfers;
- injuries/recovery;
- discovered clues;
- relationship changes;
- NPC status/death/departure;
- location accessibility/state.

Each should be committed from deterministic runtime events or explicit GM-authoritative mutations, with provenance and visibility, so AI identities can evolve from durable social and practical consequences rather than merely recent text.

## Package delta from v280

Fresh archive comparison against the delivered v280 baseline: **6 files added, 7 files modified, 0 deleted**. No runtime database or cache artifact is intentionally part of the release tree.
