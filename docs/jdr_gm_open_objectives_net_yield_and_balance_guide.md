# JDR — GM open scenario objectives, net scenario yield, and clarify-vs-push balance guide

## Goal

Strengthen the hidden GM/regie pipeline so it can prepare the next continuation of the **general scenario** more intelligently **without overloading the MJ** and without drifting into NPC-first design.

The v176 layer answers three practical questions:

1. **Which scenario objectives are still genuinely open?**
2. **Does a candidate seed produce real scenario yield, or is it only locally novel?**
3. **At this moment, should the MJ clarify once more, or push the scene forward?**

The priority remains unchanged:

- general scenario continuity first,
- PJ-facing playability first,
- hidden regie should reduce LLM burden,
- NPC material remains secondary unless it serves a still-open scenario lane.

## Design rule

This pass does **not** create a heavier planner.
It reuses information already present in:

- medium-term regie memory,
- scene-window continuity,
- support-front memory,
- clarification-cost estimation,
- useful-information delta,
- continuation scenarios.

The point is to **economize logic by coordinating memory surfaces**, not by adding a second hidden game master inside the system.

## Core runtime surfaces

### `gmPrepRuntime.openScenarioObjectives`

A bounded backstage view of the scenario tasks that are still open.

It stores:

- `dominantObjective`
- `openObjectives`
- `objectiveCount`
- `activeFrontName`
- `supportFrontNames`
- `memoryUse` — currently `scenario_open_objectives_memory`

This is not a quest log for players.
It is a hidden ranking so the regie knows which pressures are still unfinished before selecting a seed.

### `gmPrepRuntime.scenarioNetYield`

A bounded assessment of the **primary selected seed** from the point of view of scenario advancement.

It stores:

- `band` — `high`, `medium`, or `low`
- `score`
- `objectiveHits`
- `supportFrontHits`
- `scenarioUse`
- `memoryUse`

This is the critical distinction of v176:

a seed is no longer judged mainly by novelty or flavor,
but by whether it actually helps the scenario move:

- advances an open objective,
- keeps a support front useful,
- reduces wasteful clarification,
- or creates a better next handle.

### `gmPrepRuntime.dramaClarificationBalance`

A hidden arbitration layer between explanation and dramatic push.

It stores:

- `mode` — `clarify_first`, `balanced`, or `push_first`
- `guidance`
- `dominantObjective`
- `softness` — `calibrated_not_rigid`
- `memoryUse`

This layer deliberately stays soft.
It does **not** force all scenes into the same cadence.
It simply reminds the regie that clarification and acceleration compete for the same bandwidth.

## Pipeline impact

The hidden preparation pipeline now explicitly carries three more strategic stages.

### `gmPrepRuntime.pipeline.seed.openScenarioObjectives`

Provides the seed stage with ranked open objectives.

### `gmPrepRuntime.pipeline.seed.scenarioNetYield`

Carries the net scenario value of the selected seed.

### `gmPrepRuntime.pipeline.tableOutput.dramaClarificationBalance`

Feeds the visible-output stage with a bounded reminder:

- clarify once if the next choice is still too obscure,
- otherwise push the scene instead of commenting it.

## Regie memory impact

### `gmRegieMemory.openScenarioObjectives`

Keeps the hidden memory of currently open scenario tasks.

### `gmRegieMemory.openScenarioObjectiveSummary`

Short inspection surface for debugging and human GM reading.

### `gmRegieMemory.scenarioNetYieldSummary`

Compact reminder of the current yield profile of the selected primary seed.

### `gmRegieMemory.dramaClarificationBalance`

Persists the current clarify-vs-push balance.

This matters because the hidden regie should not have to recompute the same scenario arbitration from scratch on every intervention.

## GM prompt discipline

`promptDossier.gmSystemPromptKit` now includes:

- `openScenarioObjectiveRules`
- `netScenarioYieldRules`
- `dramaClarificationBalanceRules`

These rules are not there to produce longer prose.
They exist to tell the hidden MJ/regie layer:

- keep open objectives ranked,
- prefer seeds with real scenario yield,
- clarify only when the next playable choice still needs it,
- otherwise push the situation forward.

## Rules cue card

The runtime now exposes:

- `rulesCueCards.when = clarify_or_push`

This cue is intentionally general and MJ-facing.
It helps the system remember that hidden prep is not only about selecting material, but about deciding whether the next visible answer should:

- explain a little,
- or advance the pressure.

## Practical reading

### When `openScenarioObjectives.objectiveCount` is high

The regie should compress harder.
Too many open objectives do not mean the MJ must mention all of them.
They mean seed choice must become stricter.

### When `scenarioNetYield.band = high`

The selected seed is worth visible bandwidth because it likely:

- advances a still-open objective,
- supports the active scenario lane,
- or reduces wasteful hidden reprocessing.

### When `dramaClarificationBalance.mode = clarify_first`

The next visible answer should probably give **one useful clarification** before pushing again.
Not a recap dump.

### When `dramaClarificationBalance.mode = push_first`

The table likely has enough information.
The MJ should stop commentating and advance the pressure.

## Relationship with prior passes

This pass builds directly on:

- v168 medium-term regie memory,
- v169 scene-type continuation reservoir,
- v170 seed portfolio and load-sensitive contract,
- v171 front-indexed portfolio and regime contracts,
- v172 memory economy and intervention prep windows,
- v173 perceived payoff memory and scene-window continuity,
- v174 multi-front continuity and soft output calibration,
- v175 useful informational delta, support-front memory, and clarification-cost calibration.

v176 does not replace those layers.
It uses them to answer a stricter question:

**Which seed is worth spending visible bandwidth on, given the objectives that remain open and the real dramatic gain of clarifying versus pushing?**

## What this layer is not

It is not:

- a full story planner,
- a deterministic plot railroad,
- a replacement for actual scenario design,
- or a permission slip to suppress needed clarity just because pressure exists.

The point is to make the hidden MJ/regie layer **more scenario-literate and more economical**, not more authoritarian.
