# JDR — GM seed portfolio, rotation wear, and load-shaped output contract guide

## Goal

Keep the MJ backstage layer useful over several beats without letting it become repetitive or verbose.

The v170 pass adds three bounded capabilities:

- a **medium-term seed portfolio**,
- **wear / rotation discipline** so the same seed does not come back unchanged every beat,
- a stricter **table-output contract** shaped by **scene mode** and **table load**.

This is not a planner that writes the whole future.
It is a compact backstage filter that helps the MJ reuse the right seeds at the right time.

## Core runtime surfaces

### `gmPrepRuntime.sceneMode`

Backstage classification of the current scene mode.

Typical values:
- `round_strict`
- `hybrid`
- `freeform`

This helps the prep layer decide how hard the visible MJ output must be compressed.

### `gmPrepRuntime.tableLoadBand`

A compact load estimate for the current table state.

Typical values:
- `light`
- `busy`
- `crowded`

The purpose is not physical simulation.
It is to know when the MJ should cut secondary branches and name the next grip faster.

### `gmPrepRuntime.amorcePortfolio`

Bounded medium-term portfolio of seeds currently worth keeping alive.

Important subfields:
- `entries`
- `activeSeeds`
- `reserveSeeds`
- `wornSeeds`
- `recentPrimaryKeys`
- `rotationPlan`

Each entry tracks only lightweight backstage facts such as:
- text,
- scene type,
- front name,
- use count,
- wear label,
- repetition penalty,
- last turn.

### `gmPrepRuntime.pipeline.portfolio`

Explicit hidden-prep stage dedicated to seed rotation.

This stage exposes:
- the compact portfolio entries currently relevant,
- the rotation plan,
- and the most recent primary seed keys.

### `gmPrepRuntime.pipeline.tableOutput.contract`

The visible output contract is now stricter and more contextual.

Important fields now include:
- `maxParagraphs`
- `maxSentences`
- `mustEndWithPlayableHandle`
- `mustNameNextActor`
- `mustPreserve`
- `forbid`

This lets the runtime say not only *what to keep*, but also *what to cut*.

## Seed rotation logic

The portfolio is intentionally lightweight.

It does not store every idea ever produced.
It only keeps a bounded working stock of seeds that are:
- active now,
- resting for later,
- or worn enough to avoid for the next beat.

A seed becomes more worn when it is selected again as a primary visible lever.
The rotation plan can then produce:
- `avoidNow`
- `preferNow`
- `rotationPressure`

The goal is simple:
**prevent the MJ from sounding like the same hidden lever is being pulled every turn.**

## Prompt discipline added to the MJ kit

`promptDossier.gmSystemPromptKit` now includes:

- `portfolioDiscipline`
- `sceneModeContracts`
- `tableLoadContracts`

These remind the MJ layer to:
- keep a medium-term portfolio,
- rotate worn seeds,
- shorten visible output when the table is crowded,
- and explicitly hand the next grip back to the table when the scene is strict or overloaded.

## Additional MJ cue

A new cross-family rules cue is now added:

- `pressure_trim`

This is a small but useful reminder:
when too much is happening, the MJ must trim explanation and keep one pressure lane plus one next handle.

## Design boundary

This pass still does **not** do the following:

- full long-term story planning,
- automatic authoring of many parallel scene futures,
- free-form repetition learning,
- replacing human judgment about when a repeated motif is actually desirable.

It remains a bounded backstage aid.


## v171 extension

The portfolio now also supports a **front+scene index** and a **shown vs latent payoff rotation**.
