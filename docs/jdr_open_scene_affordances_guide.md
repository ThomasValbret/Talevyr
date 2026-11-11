# Open Scene Affordances and Optional Threads

## Purpose

Graphwrite-RPG is a role-playing game, not a sequence of mechanically closed prompts. A GM beat must resolve what just happened while leaving the fictional world materially available to the players.

v295 formalizes three independent sources of possibility:

1. **Scene affordances** — people, objects, routes, procedures, secondary events and details already present in the active scene.
2. **World affordances** — institutions, geography, history, technology, factions and ordinary causal processes that remain true beyond the main scenario.
3. **Player-created affordances** — consequences, relationships, access, damage, promises, discoveries and new problems created by player actions.

A fourth source, **emergent narration**, allows a detail improvised by the GM to acquire a stable identity when a player returns to it.

## Design constraints

The system must satisfy all of the following:

- narration remains the normal interface between rules and players;
- the GM receives several plausible vectors but never a menu that must be exhausted;
- not every abnormal detail is secretly part of the main plot;
- not every detail becomes a quest;
- player attention matters;
- optional threads remain bounded by pacing and workload;
- hidden preparation and thread bookkeeping never leak into player views;
- the feature adds no auxiliary model call;
- canonical world truth remains separate from optional-thread bookkeeping.

## Runtime model

The session carries a bounded `sceneOpportunityRuntime`:

```text
sceneOpportunityRuntime
├── details
│   ├── prepared_scene
│   ├── scene
│   ├── world
│   ├── ambient
│   ├── player_consequence
│   └── emergent_narration
├── threads
├── recentPresented
├── recentEngaged
├── lastFrame
└── stats
```

The runtime is removed from player projections. A side thread is explicitly marked:

```json
{
  "scope": "optional_side_thread",
  "optional": true,
  "canonical": false
}
```

`canonical: false` does not mean that events played through the thread can never become canonical. It means the bookkeeping decision *“this detail is now an optional thread”* does not itself invent world truth. Concrete events must still pass through the normal ruling and canonical consequence paths.

## Detail lifecycle

A detail can move through:

```text
latent
→ observed
→ engaged
→ deepened
→ promoted
→ dormant / active
→ resolved or closed
```

The lifecycle is deliberately non-linear:

- a detail may remain texture forever;
- a detail may receive a local explanation and close;
- a prepared clue may be tied back to an existing front;
- repeated player interest may justify a new optional thread;
- a thread may be registered as dormant during a pressure or climax beat;
- later deepening must not erase its promotion provenance.

## Stable identity after player attention

Ambient cues are often initially generic:

> an old rope, cornice or repair suggests a lateral use of the site.

If a player says:

> I examine the blue rope tied around the cracked pillar.

that vocabulary is retained as an alias for the same detail. A later return to “the blue rope” therefore increases the interest count of the original affordance instead of creating a disconnected consequence record.

This is essential for improvised tabletop play: player attention concretizes the fiction.

## Same-call GM disposition

The GM may append a hidden block to the same narration call:

```xml
<gm_opportunities>
[
  {
    "detailId": "detail_…",
    "disposition": "texture|deepen|side_thread|tie_existing|defer|close",
    "title": "short title",
    "reason": "grounded reason"
  }
]
</gm_opportunities>
```

The block is removed before public display. The server accepts it only for details offered in the current frame or already engaged by players.

No second “quest designer” or “scene critic” call is made.

## Workload bounds

The default active-thread capacity depends on the generation profile:

| Profile | Maximum active/dormant optional threads | Prompt affordances |
|---|---:|---:|
| Economy | 2 | 3 |
| Balanced | 3 | 4 |
| Rich | 4 | 5 |

A full capacity does not erase new player interest. The GM may deepen locally, defer the detail, tie it to an existing thread, or close it with a coherent explanation.

## Narrative length

Narrative length is not uniform across play modes.

| Mode | Balanced baseline |
|---|---:|
| Structured Adventure | 140–240 words |
| Structured-light Edge | 165–285 words |
| Freeform | 200–340 words |

Investigation/Horror and Gothic receive additional room. Revelation, climax and orientation beats may also expand. Economy reduces auxiliary work and tightens the range slightly; it does not collapse the narrative core into a one-line system message.

Automatically generated rich games normally request 2–4 coherent paragraphs. Historical/library sessions keep their previous compact contract unless explicitly opted in.

## Prompt doctrine

The GM is instructed to:

- resolve the current action first;
- make the place and its people materially available;
- weave compatible possibilities into prose rather than listing a menu;
- expose at least one vector independent of the main scenario when the fiction supports it;
- let player consequences generate new possibilities;
- avoid retroactively linking every anomaly to the hidden truth;
- avoid a compulsory final question.

A beat may end through:

- a visibly changed situation;
- a natural line of dialogue;
- an accessible route;
- a persistent unresolved detail;
- a non-exclusive invitation;
- an NPC or world process continuing independently.

## QA commands

Run the complete scripted campaign:

```bash
bash qa/run_v295_open_scene_campaign.sh
```

Run one mode:

```bash
GRAPHWRITE_ROOT=. python qa/jdr_open_scene_affordance_playtest.py \
  --turns 12 \
  --case investigation_open_scene \
  --label local-investigation \
  --output /tmp/v295-investigation.json
```

Analyze shipped artifacts:

```bash
python qa/jdr_open_scene_affordance_analyzer.py
```

Render readable transcripts:

```bash
python qa/render_v295_open_scene_transcripts.py
```

Available cases:

```text
investigation_open_scene
fantasy_open_scene
cyberpunk_open_scene
```

## Proof boundary

The QA provider is scripted to expose the runtime contract clearly. It proves that:

- longer multi-paragraph output survives validation;
- all three source families reach the GM;
- a player can revisit a detail;
- repeated interest can create a bounded optional thread;
- the vast majority of details remain unpromoted;
- hidden directives do not leak;
- no extra model call is introduced.

It does not prove subjective fun, literary quality or model-specific judgment. Those require real-provider and human playtests.
