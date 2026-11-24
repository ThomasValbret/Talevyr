# Graphwrite-RPG v295 — Open Scene Affordances, Richer Narration and Optional Threads

## Executive result

v294 improved rhythm, atmosphere, continuity and anti-railroad behavior, but its transcripts still closed most beats around one scenario handle and a short table-facing question. The result was coherent but insufficiently open for tabletop role-playing.

v295 changes the live contract rather than adding another scenario generator. A GM beat now has access to possibilities arising independently from:

- the current scene;
- the wider world and its causal coherence;
- consequences created by the players;
- ambient or improvised details that may acquire significance only if players return to them.

The normal automatically generated game path now asks for substantial multi-paragraph narration and no longer requires a final question. Repeated player attention can promote a detail to a bounded optional thread, but the runtime explicitly prevents automatic “everything is a quest” inflation.

## Baseline diagnosis

The shipped v294 fixtures averaged:

| Mode | Mean GM words |
|---|---:|
| Investigation/Horror | 117.1 |
| Fantasy Adventure | 115.4 |
| Cyberpunk | 119.7 |
| **Aggregate** | **117.4** |

The prior contract still centered on:

```text
one short dominant paragraph
+ one concrete table-facing invitation
```

This helped avoid repetition but remained too narrow. It also made a visible scenario handle disproportionately important because the prose had little room for independent people, routes, institutions, secondary events or player-created consequences.

## Implementation

### Scene-affordance runtime

`branch_demo/scene_affordances.py` introduces a bounded runtime with five live source families:

```text
prepared scene / scene
world
ambient detail
player consequence
emergent narration
```

The runtime is stateful and survives save/resume through the session snapshot. It is hidden from player projections.

### Richer narrative contract

For automatically generated rich games, the normal GM call receives a target based on play mode, genre, ludic phase and generation profile. The contract requests 2–4 coherent paragraphs and explicitly removes the compulsory final question.

This is a deliberate cost decision. v295 does not claim that longer is always better; it claims that the v294 baseline was too short to support a rich, open scene. The QA range remains bounded and mode-specific.

### Possibility without menuification

The GM receives several affordances but is told to weave only those supported by the fiction. At least one may be independent of the main scenario:

```text
person
place
object
route
institution
timing
secondary event
player-created consequence
```

The output must remain prose, not an option list.

### Optional-thread promotion

A detail is not promoted on first notice. The default threshold is repeated interest, normally two engagements, plus available thread capacity.

The same GM call may choose:

```text
texture
deepen
side_thread
tie_existing
defer
close
```

Promotion metadata is stripped from public text. Optional thread bookkeeping is non-canonical; concrete events still use the normal ruling and canonical consequence pipeline.

During pressure or climax, a newly justified thread may be created dormant, preserving player interest without interrupting the current dramatic beat.

### Stable improvised details

When a player names an initially generic cue, their vocabulary becomes an alias of the existing detail. This fixes a practical improvisation problem: “the old rope” can become “the blue rope tied to the cracked pillar” without losing identity or spawning a disconnected duplicate.

### Compatibility discipline

Historical/library sessions retain their compact v279 prompt unless they opt in. The larger output-validation budget is used only for the modern automatically generated game path. This preserves the earlier cost and prompt-length contracts while making the current default game richer.

## QA campaign

Three independent 12-turn corridors were executed to avoid long-run harness instability:

| Mode | Participants | Turns | Mean GM words | Minimum | Optional threads | Unpromoted details |
|---|---:|---:|---:|---:|---:|---:|
| Investigation/Horror realistic | 1 human + 2 AI PCs | 12 | 239.9 | 221 | 1 active | 36 |
| Fantasy Adventure | 1 human + 3 AI PCs | 12 | 227.2 | 210 | 1 active | 35 |
| Cyberpunk | 1 human + 2 AI PCs | 12 | 213.9 | 206 | 1 active | 35 |

Aggregate:

```text
36 turns
36 GM beats
0 stalls
7 AI PC seats
227.0 mean GM words
5 affordance source families exercised
109 details represented
3 promoted optional threads
106 unpromoted details
0 hidden directive leaks
```

Compared with the v294 fixture mean of 117.4 words, the scripted v295 mean is **1.93× longer**.

This is not presented as a universal quality optimum. It demonstrates that the runtime can now sustain richer beats without falling back, truncating paragraphs or adding auxiliary model calls.

## Regression results

```text
v295 dedicated                 11 passed
v277–v295 modern block        193 passed
historical supported block    102 passed, 1 known helper deselected
```

The deselected v271 helper is the same previously documented randomized-turn helper and is unrelated to v295.

An older v214 alternate-slot assertion still fails identically on the untouched v294 archive; it is therefore not classified as a v295 regression.

## Cost and model-call truth

v295 adds:

```text
0 auxiliary model calls
```

It does increase requested output length on the modern auto-generated path. That cost is intentional: narration and fictional availability are the product. Economy profiles remain tighter, and structured play remains shorter than freeform Investigation/Horror.

No token price or real-provider quality is inferred from the scripted word counts.

## Shipped evidence

```text
qa/jdr_open_scene_affordance_playtest.py
qa/jdr_open_scene_affordance_analyzer.py
qa/render_v295_open_scene_transcripts.py
qa/run_v295_open_scene_campaign.sh
qa/artifacts/v295/*.json
qa/artifacts/v295/*_transcript.md
```

## Remaining limits

- The provider is scripted and instrumented.
- Optional threads are created and preserved, but long-term return, dormancy, resolution and cross-scene revival need real play qualification.
- The runtime can offer more possibilities; a real model may still over-focus, over-explain or turn texture into plot unless model-specific evaluation confirms compliance.
- Human players have not yet rated the prose, agency, curiosity or desire to continue.

## Conclusion

v295 makes the table materially more open without abandoning scenario coherence. The active scenario becomes one source of possibility among several, rather than the only object the GM can meaningfully mention. Players can pull on an intentional hook, an ordinary world detail, an improvised anomaly or a consequence of their own actions. The GM can deepen that attention, defer it, connect it to existing preparation or promote it into an optional thread—without automatically converting every abnormal detail into a quest.
