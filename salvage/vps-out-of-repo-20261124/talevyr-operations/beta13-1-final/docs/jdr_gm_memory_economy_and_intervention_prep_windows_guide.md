# JDR — GM memory economy, dynamic seeds, and intervention prep windows guide

## Goal

Keep the MJ backstage layer anticipatory without overloading it.

The runtime should now:
- keep a **strict seed budget**,
- reuse **regie memory** before inventing extra structure,
- generate **dynamic seeds** only when they actually help,
- and make the hidden prep between interventions more explicit.

This is meant to reduce LLM burden and avoid giving the MJ a swollen backstage state.

## Core additions

### `gmPrepRuntime.amorceBudget`

Bounded hidden budget for scene seeds.

Fields include:
- `maxPrimary`
- `maxReserve`
- `maxDynamic`
- `frontDensity`
- `budgetBand`
- `avoidSeedSpam`
- `allowDynamicGeneration`

Design rule:
- one dominant seed,
- a small reserve,
- and only a small dynamic allowance.

### `gmPrepRuntime.dynamicAmorces`

A compact pool of dynamically generated seeds.

They are generated from:
- `gmRegieMemory.rememberedDetails`
- `gmRegieMemory.recurringThreads`
- front-prioritized continuation scenarios
- current scene type / tempo

They are **not** meant to open decorative new branches.

### `gmPrepRuntime.preparationWindows`

Explicit hidden prep windows between interventions.

Default windows:
- `after_visible_action`
- `after_accumulation`
- `before_table_output`

Each window tells the runtime what kind of backstage work should happen before the next visible output.

### `gmPrepRuntime.shortForecast`

One or two likely continuation lanes, kept short on purpose.

This is not a full branching planner.
It is a bounded anticipation seam for the MJ layer.

### `gmPrepRuntime.pipeline.forecast`

Forecast sub-stage of the hidden pipeline.

Current discipline:
- `generationMode = memory_first_dynamic_second`
- dynamic seed use remains optional and bounded

## Memory economy rule

The important change is not just “more seeds”.

The regie now prefers this order:
1. reuse remembered detail,
2. reuse current front pressure,
3. reuse continuation thread,
4. only then generate a dynamic seed.

This is why the system now also stores:
- `gmRegieMemory.amorceBudgetSummary`
- `gmRegieMemory.dynamicAmorceLedger`
- `gmRegieMemory.playerPerceivedPayoffMemory`
- `gmRegieMemory.prepWindowSummary`

## Prompt kit additions

`promptDossier.gmSystemPromptKit` now includes:
- `seedBudgetDiscipline`
- `dynamicSeedPolicy`
- `memoryEconomyRules`
- `interventionPrepWindows`

These are backstage operating rules, not player-facing text.

## Hidden GM prompt changes

`promptDossier.gmHiddenPrepSystemPrompt` now explicitly tells the MJ layer to:
- enforce a seed budget,
- reuse memory before generating new logic,
- keep original and dynamic seeds distinguishable,
- forecast only one or two likely lanes,
- and keep reserve size small under load.

## Regie / MJ effect

This pass should reduce waste in the hidden phase:
- fewer redundant seeds,
- fewer decorative side branches,
- more reuse of already-computed memory,
- more reliable prep windows between interventions,
- and a more stable handoff from hidden prep to visible table output.

## Small MJ rule aid

`rulesCueCards` now includes `prep_window`.

Its purpose is simple:
remind the MJ that between beats, backstage prep should stay lean.


## v173 extension

The hidden prep no longer treats every continuation as turn-scoped only.
It now also:
- tracks what payoffs were actually perceived by the table,
- prepares continuity by scene window,
- and suppresses secondary seeds more aggressively under overload.
