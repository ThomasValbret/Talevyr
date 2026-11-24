# JDR — GM scene-window continuity, perceived-payoff memory, and secondary-seed overload filtering guide

## Goal

Keep the MJ backstage layer anticipatory **without** turning every beat into a pile of reserve hooks.

This pass makes three things more explicit:
- what the table has **actually perceived**,
- how continuation is prepared by **scene window** rather than only by turn,
- and how secondary seeds are **cut aggressively** when table load rises.

## Core additions

### `gmPrepRuntime.sceneWindows`

A bounded list of recent scene windows.

Each window stores a compact continuity frame:
- `sceneNo`
- `sceneType`
- `location`
- `frontName`
- `primaryFocus`
- `secondarySeeds`
- `visiblePayoffState`
- `perceivedPayoffs`
- `continuityStatus`

Design rule:
one dominant focus per scene window, not a replay of every turn.

### `gmPrepRuntime.activeSceneWindow`

The current live scene window.

This is what the hidden prep should treat as the present continuity anchor when choosing the next output.

### `gmPrepRuntime.secondaryAmorceFilter`

A compact record of overload filtering.

Fields include:
- `mode`
- `suppressed`
- `filteredCount`

Design rule:
when load is high, cut secondary seeds first.
Do not bloat backstage prep just because the runtime could keep more options alive.

### `gmPrepRuntime.pipeline.seed.secondaryFilter`

The hidden pipeline now records explicitly how secondary seeds were trimmed for the current beat.

### `gmPrepRuntime.pipeline.tableOutput.windowContract`

The visible output contract is now linked to the active scene window:
- `sceneWindowKey`
- `windowFocus`
- `perceivedPayoffState`

That helps the MJ keep continuity readable without leaking the whole backstage graph.

## Regie-memory additions

### `gmRegieMemory.playerPerceivedPayoffMemory`

This is no longer just a loose list of names.
It is a compact structured memory of payoffs that were likely **actually visible** to the table.

Typical fields:
- `text`
- `sceneNo`
- `lastSeenSceneNo`
- `seenCount`
- `frontName`
- `perceivedState`
- `payoffState`
- `evidence`
- `windowKey`

### `gmRegieMemory.sceneWindowMemory`

Compact memory of recent scene windows.

### `gmRegieMemory.sceneWindowSummary`

Short continuity summaries for quick regie reuse.

## Prompt-kit additions

`promptDossier.gmSystemPromptKit` now also includes:
- `payoffPerceptionRules`
- `secondarySeedOverloadRules`
- `sceneWindowContinuityRules`

These are backstage operating rules for the MJ layer.

## Hidden-prompt change

`promptDossier.gmHiddenPrepSystemPrompt` now explicitly tells the runtime to:
- track what the table has **really perceived**,
- prepare continuity by **scene window**,
- and filter secondary seeds more aggressively under overload.

## Small MJ rule aid

`rulesCueCards` now includes `scene_window`.

Its purpose is simple:
remind the MJ to preserve continuity at the scale of the scene window rather than re-explaining each turn.


## v174 note

See `jdr_gm_multifront_scene_window_and_soft_output_calibration_guide.md` for the scene-window multi-front continuity, payoff-echo damping, and soft output-calibration layer.
