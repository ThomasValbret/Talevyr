# JDR — v169 scene-type continuation reservoir and contracted GM output

## Goal

Strengthen the hidden MJ/regie layer so it does not merely remember and prioritize, but also:

- classifies the **current scene type**,
- keeps a **continuation reservoir** per scene family,
- filters seeds by **active fronts** and **tempo**,
- and prepares a more tightly **contracted table-facing output**.

This is a regie optimization pass.
It is meant to reduce prompt bloat and reduce how much raw social state the LLM has to reconstruct every turn.

## New runtime surfaces

### `gmPrepRuntime.sceneType`

Compact classification of the current playable situation.
Current bounded values include:

- `inquiry`
- `conflict`
- `social_pressure`
- `survival`
- `transition`
- `pressure`

This is not a total ontology of scenes.
It is a hidden MJ-facing routing aid.

### `gmPrepRuntime.tempoBand`

Bounded pressure rhythm for the current scene:

- `urgent`
- `pressured`
- `steady`
- `recovery`

The intent is to help the regie decide:

- how hard to compact,
- what kind of seed is appropriate,
- and how short the table output should stay.

### `gmPrepRuntime.continuationReservoir`

Dictionary keyed by scene type.
Each entry stores a small list of continuation candidates shaped for that scene family.

This lets the hidden prep choose from:

- inquiry-shaped continuations,
- conflict-shaped continuations,
- rumor/social continuations,
- survival continuations,
- transition continuations,
- and generic pressure continuations.

### `gmPrepRuntime.selectedSceneReservoir`

Small selected slice of the reservoir for the **current** scene type.
This is what the regie should look at first before improvising a new branch.

### `gmPrepRuntime.amorceSelection`

Explicit backstage seed-selection result.
It stores:

- `sceneType`
- `tempoBand`
- `frontName`
- `primaryAmorce`
- `reserveAmorces`
- `selectionReasons`
- `rejectedKinds`
- bounded scored `candidates`

This makes seed choice more inspectable and less magical.

## Conditioned seed selection

The selection logic is deliberately lightweight.
It does **not** try to solve the story.
It simply biases the next seed toward:

1. the **active front**,
2. the current **scene family**,
3. the current **tempo**,
4. and the most recent embodied frames.

Examples:

- inquiry scenes prefer dynamic credibility / contradiction material,
- conflict scenes prefer coalition rupture / front conflict material,
- social-pressure scenes prefer rumor material,
- survival scenes can lean on group/front pressure,
- urgent tempo favors sharp pressure-bearing seeds,
- steadier tempo tolerates credibility or rumor shaping.

## Contracted table output

### `gmPrepRuntime.pipeline.tableOutput.contract`

The hidden prep now exposes a stricter visible-output contract such as:

- `maxParagraphs = 1`
- `maxSentences = 2 or 3` depending on tempo
- `mustEndWithPlayableHandle = true`
- `mustPreserve = [pressure, visible consequence, next choice]`

### `gmPrepRuntime.pipeline.tableOutput.renderShape`

Current target shape:

> one dominant paragraph + one crisp question

The purpose is not stylistic minimalism for its own sake.
The purpose is to keep the MJ output:

- legible,
- pressure-bearing,
- and fast to hand back to players.

## Prompt kit reinforcement

`promptDossier.gmSystemPromptKit` now includes extra backstage discipline:

- `outputCompression`
- `seedSelectionFilters`

These reinforce that the MJ should:

- prefer one dominant visible beat,
- choose seeds that fit the active front first,
- then adjust by scene tempo,
- and prefer the current scene-type reservoir before reaching elsewhere.

## Additional MJ cue

A new cue card was added:

- `spotlight_pass`

This is a small MJ-facing reinforcement outside pure regie memory.
Its role is to remind the MJ to hand focus back quickly after a contracted beat instead of lingering in summary.

## Design boundary

This pass still does **not** do any of the following:

- full automatic scenario writing,
- large hidden branch trees,
- omniscient future planning,
- replacement of the MJ by an autonomous planner.

It remains a bounded hidden-prep layer.
It helps the MJ prepare and contract the next visible move.

## v170 addendum — seed portfolio and load-shaped contraction

The scene-type reservoir now feeds a **medium-term seed portfolio** rather than a flat, throwaway selection.

New important surfaces include:

- `gmPrepRuntime.sceneMode`
- `gmPrepRuntime.tableLoadBand`
- `gmPrepRuntime.amorcePortfolio`
- `gmPrepRuntime.pipeline.portfolio`

The visible output contract is also stricter.
It now changes not only with tempo but also with:
- scene mode,
- and current table load.

This keeps the MJ answer short when the table is crowded and helps avoid repeating the same seed in consecutive beats.


## v171 extension

Scene-type handling is now stricter: each main regime can carry its own contract, and the final MJ question is expected to follow a regime-specific shape.
