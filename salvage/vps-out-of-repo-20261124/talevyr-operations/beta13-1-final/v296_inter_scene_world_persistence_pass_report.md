# Graphwrite-RPG v296 — Inter-Scene World Persistence, Time and Off-Screen Influence

## Executive result

v295 made individual scenes richer and more open, but most of its newly created details still lived inside the active scene runtime. A player could notice a forced window, leave, spend a day elsewhere and return, while the engine had no single contract governing which details survived, which NPCs remained present, what fronts had done off-screen, how much game time had elapsed, or whether a location returned in its altered state.

v296 adds that missing inter-scene layer without creating a second world simulator. It reuses the existing:

- canonical timeline and versioned facts;
- canonical consequence families;
- lightweight world-memory baselines and changes;
- v295 scene affordances and optional threads;
- prepared scenario fronts;
- existing NPC frames, agendas and initiative hooks.

The new `world_continuity_runtime_v1` orchestrates these pieces across scene boundaries. It archives the scene being left, advances a campaign clock, performs bounded off-screen progression, reconstructs the destination from canonical state, records NPC whereabouts, re-exposes surviving player-facing elements, and leaves hidden changes backstage until they become observable.

## Baseline diagnosis

Before v296, the project already contained useful but disconnected persistence mechanisms:

```text
worldMemory
→ location baseline + persistent changes

canonicalTimeline / canonicalFacts
→ durable events and versioned facts

sceneOpportunityRuntime
→ details and optional threads within the current scene

NPC runtime / relationship memory
→ actor state and social continuity

preparedScenario.fronts
→ threats with goals and pressure
```

The missing contract was:

```text
leave scene A
→ elapsed game time
→ world/NPC/front activity outside the active scene
→ scene B
→ later return to A
→ reconstruct A from what is still true
```

A scene number could change, but this did not yet imply a canonical campaign clock, an archived scene ledger, bounded off-screen actions, NPC presence truth, transient expiry, or an explicit return-state reconstruction.

## Implementation

### World-continuity runtime

The new module is:

```text
branch_demo/world_continuity.py
```

It carries a bounded session-local runtime:

```text
worldContinuityRuntime
├── clock
├── currentScene
├── sceneLedger
├── locations
├── npcs
├── fronts
├── elements
├── threads
├── influences
├── backgroundEvents
├── lastTransition
└── stats
```

The snapshot remains the fast loading authority. This is not a doctrinal event-sourcing rewrite. Canonical events/facts preserve provenance and truth; the continuity runtime provides an operational projection for scene transitions and GM prompting.

### Campaign clock

The clock stores:

```text
elapsedMinutes
dayIndex
minuteOfDay
hour / minute
timeOfDay
```

A transition may supply explicit elapsed minutes or use a conservative deterministic inference based on travel/rest/scene-shift intent. Time is game time, not wall-clock time.

Every advance records a canonical `world_time_advanced` event. The clock survives JSON save/reload.

### Scene archiving

Leaving a scene records:

- stable scene ID and sequence;
- location;
- start/end campaign minute;
- objective, danger and outcome;
- reason for leaving;
- persistent/detail/thread references;
- prior scene linkage.

The active scene is then reset as a new turn/clarification cycle without deleting the campaign timeline, consequences, beliefs or character development.

A pause or ellipse at the same location creates a new scene but does **not** falsely count as a return visit. Its public transition says that the scene resumes there.

### Persistence policy for scene elements

v295 details are classified conservatively when a scene is archived:

| Classification | Typical source | Lifetime |
|---|---|---|
| Persistent | player consequence, world fact, prepared scene, promoted thread | no automatic expiry |
| Lingering | engaged/deepened detail or repeated player interest | 4320 game minutes by default |
| Transient | ambient texture with no sustained interest | 720 game minutes by default |

Expiry never deletes canonical facts. It only stops transient scene-local affordances from being automatically re-projected forever.

On return, surviving elements are reintroduced into the new scene-opportunity runtime with stable provenance. Optional threads remain optional and non-canonical until concrete play makes facts true.

### Place persistence

A location record retains:

- baseline description;
- visit history and scene IDs;
- persistent change references;
- surviving elements and threads;
- active influences;
- NPC presence references.

A revisit never repairs or resets an existing canonical `location_state`. A burned archive remains burned; a collapsed bridge remains collapsed; a compromised network remains compromised; an access route forced by a player remains available unless later events close it.

Public transition text is human-facing. Internal fragments such as `condition=...` and `accessible=true` are not exposed as table prose.

### NPC presence and off-screen action

Each NPC receives a continuity projection containing:

- current location;
- presence (`present` or `offscreen`);
- last-seen campaign minute;
- agenda;
- bounded initiative hooks;
- next eligible off-screen action time.

Explicit transition commands may move NPCs. Otherwise, existing location anchors and hooks are used conservatively. NPC actions are cadence-bound and do not run continuously.

NPC location/presence changes are written through the existing canonical `npc_status` consequence family. A player projection sees only NPCs currently present. Absent NPC agendas and movements remain GM-only.

### Front progression

Prepared fronts are imported rather than reimplemented. They receive bounded cadence-based off-screen progression. A single transition can advance a front at most twice, preventing a long ellipse from simulating hundreds of hidden micro-steps.

Front progress is backstage. Public text does not reveal a front’s drive merely because time passed. The GM prompt receives it as a potential causal resource and must expose only observable signs.

### Player/world influences

Existing world-memory entries are ingested as influences with:

- origin and target location;
- cause/source reference;
- due time;
- persistence;
- visibility;
- optional expiry.

This lets player-created consequences outlive the scene and affect a later return without treating every temporary detail as permanent.

### GM and player projections

The GM prompt receives a compact frame only **after a real scene boundary has occurred**. The opening scene therefore does not pay a redundant prompt-length tax.

The frame may contain:

- campaign time and current place;
- surviving place elements;
- NPCs present and known elsewhere;
- active influences;
- progressed fronts;
- surviving optional threads;
- a doctrine reminding the GM to expose only observable consequences.

The player/table projection contains only:

- public clock and scene sequence;
- current location/objective/danger;
- present NPCs;
- public surviving elements and influences;
- the public transition summary.

It deliberately excludes the full runtime, front state, hidden NPC movement and GM transition text.

## Authoritative scene-transition seam

The new command route is:

```http
POST /api/play/sessions/{session_id}/scene/transition
```

It requires the v277 command envelope:

```text
X-Table-Capability
X-Command-Id
X-Expected-Revision
```

and the scope:

```text
command:scene_transition
```

Payload fields:

```text
location
objective (optional)
danger (optional)
reason (optional)
elapsedMinutes (optional, bounded)
travelMode
npcMoves (optional explicit GM moves)
```

A safe read projection is available at:

```http
GET /api/play/sessions/{session_id}/world-continuity
```

The historical lightweight `/scene/reframe` contract is preserved for compatibility. It is not silently redefined as the new authoritative transition.

## User interface

The GM regie now contains **Monde, temps et changement de scène**. It can set:

- destination;
- elapsed game minutes;
- new objective;
- new visible danger;
- reason/transition mode.

The request uses the authoritative command headers and updates the session revision.

The live table exposes a compact continuity layer:

- day/time;
- scene sequence;
- present NPCs;
- persistent elements;
- a collapsible last inter-scene transition.

Transcript entries from the new source are labelled **Passage du temps et du monde**.

## QA campaign

Three deterministic multi-scene campaigns are shipped:

| Case | Scenes | Transitions | Game time | Front advances | NPC off-screen actions | Returns to origin |
|---|---:|---:|---:|---:|---:|---:|
| Investigation/Horror | 5 | 4 | 1500 min | 8 | 4 | yes |
| Fantasy Adventure | 5 | 4 | 1500 min | 6 | 4 | yes |
| Cyberpunk | 5 | 4 | 1500 min | 10 | 6 | yes |
| **Aggregate** | **15** | **12** | **4500 min** | **24** | **14** | **3/3** |

Each corridor performs:

1. opening scene;
2. travel to a second location;
3. travel to a third location;
4. a time-bearing scene shift at the same location;
5. return to the opening location on the following day.

Assertions include:

- persistent origin element survives;
- transient detail expires;
- origin affordance is restored;
- same-location shift is not counted as a revisit;
- canonical location state is not repaired;
- fronts move off-screen;
- NPCs act and move off-screen;
- scene/time/NPC events are canonical;
- hidden front/background state is absent from public projection;
- prompt contains continuity after transition;
- provider call count remains zero.

## Regression results

Final results:

```text
v296 dedicated                         13 passed
v277–v286 modern block               103 passed
v287–v296 modern block               103 passed
historical supported block            102 passed, 1 known helper deselected
multi-scene continuity campaign        3/3 cases ok
all retained v279–v296 probes           ok
```

The real HTTP smoke is also green on `Graphwrite-RPG 0.2.96`:

```text
status       ok
turns        5
sceneStatus  resolved
progress     4 / 4
save         ok
```

The monolithic shell gate reached the HTTP smoke, the 102-test historical block and v277 before the external harness terminated the long chain. All subsequent modern blocks and probes were therefore executed independently and completed successfully.

## Cost truth

v296 adds:

```text
0 auxiliary model calls
```

It adds deterministic processing proportional to the bounded counts of fronts, NPCs, elements and influences. It does not simulate every actor at every minute.

The prompt frame is omitted before the first true scene boundary, preserving the earlier v279 prompt-budget contract.

## Shipped evidence

```text
branch_demo/world_continuity.py
tests/test_v296_inter_scene_world_persistence.py
qa/jdr_inter_scene_persistence_playtest.py
qa/jdr_inter_scene_persistence_analyzer.py
qa/render_v296_inter_scene_transcripts.py
qa/run_v296_inter_scene_campaign.sh
qa/artifacts/v296/*.json
qa/artifacts/v296/*_transcript.md
```

## Remaining limits

- The off-screen simulation is intentionally bounded and cadence-based; it is not an economy, weather or population simulator.
- The QA worlds are scripted structural fixtures, not real-model or human-fun evidence.
- NPC actions use existing agendas/hooks; sparse NPC dossiers produce correspondingly modest off-screen behavior.
- Front progression currently models pressure advancement more strongly than recovery, resource expenditure or conflict between fronts.
- Time-of-day is available to the GM but does not yet implement universal shop schedules, sleep, lighting or travel rules; those belong in rule/genre adapters.
- Explicit NPC moves are supported by the API; the first regie UI keeps the form simple and does not yet expose a full per-NPC movement matrix.
- Cross-session campaign calendars, long-term construction projects and regional propagation are later layers, not claimed by v296.

## Delta and package identity

Compared file-by-file with the shipped v295 archive, excluding runtime caches and databases:

```text
16 files added
10 files modified
0 files removed
```

The product/API version is `0.2.96`.

## Conclusion

v296 establishes a real continuity boundary between scenes. A scene is no longer a disposable container. Places remember what happened to them, NPCs can be elsewhere, fronts can act while the players wait, transient texture can fade, player-created access and damage can persist, and returning later reconstructs the world from canonical truth rather than from the original opening text.

The implementation remains subordinate to the role-playing game: the deterministic layer preserves time, causality and availability; the GM remains responsible for turning those facts into meaningful narration and for deciding what becomes perceptible at the table.
