# JDR — GM useful-information delta, active support-front memory, and clarification-cost calibration guide

## Goal

Strengthen the hidden GM/regie layer without overloading the visible MJ output.

The v175 layer answers three practical questions:

1. **Does this seed add useful information to the current scenario, or mostly repeat what the table already knows?**
2. **Which support fronts are really active right now, even if they should stay backstage?**
3. **How expensive would extra clarification be for the table at this moment?**

The design rule remains the same as in the previous passes:

- scenario continuity first,
- PJ-facing playability first,
- NPC depth only when it serves the scenario lane,
- hidden prep must reduce LLM burden rather than create new raw complexity.

## Core runtime surfaces

### `gmPrepRuntime.usefulInformationDelta`

A compact assessment of the currently selected primary seed.

It stores:

- `band` — `high`, `medium`, or `low`
- `score` — bounded informational delta score
- `reasons` — short reasons such as `novel_enough`, `active_front`, `support_front`, `already_perceived`
- `selectionMode` — currently `scenario_first`
- `supportFrontNames` — support fronts that still matter backstage

This is not a knowledge-graph novelty engine.
It is a **bounded scoring aid** so the regie prefers seeds that move the scenario instead of replaying the same visible truth.

### `gmPrepRuntime.supportFrontMemory`

A compact backstage memory of support fronts that remain relevant to the current scene window.

It stores:

- `dominantFront`
- `activeSupportFronts`
- `supportFrontNames`
- `supportLoad` — `none`, `light`, or `stacked`
- `memoryUse` — currently `scenario_first_support_front_memory`
- `summary`

This lets the regie remember that more than one front still matters **without requiring the visible MJ output to mention all of them**.

### `gmPrepRuntime.clarificationCost`

A bounded estimate of how costly extra explanation would be **right now**.

It stores:

- `band` — `low`, `medium`, or `high`
- `score`
- `remainingBudget`
- `sceneType`
- `guidance`
- `memoryUse`

This is not a verbosity slider.
It is a backstage reminder that clarification itself has a cost when:

- the table is overloaded,
- information is still fogged,
- several support fronts remain active,
- or the next handle would be weakened by too much explanation.

## Pipeline impact

The hidden pipeline now explicitly includes:

- support-front memory
- useful informational delta
- remaining clarification cost

### `gmPrepRuntime.pipeline.compact.supportFrontMemory`

Keeps the current support-front picture attached to compacted continuity.

### `gmPrepRuntime.pipeline.seed.usefulInformationDelta`

Makes the seed stage aware of whether the chosen seed actually adds useful scenario value.

### `gmPrepRuntime.pipeline.tableOutput.clarificationCost`

Feeds the output stage with a bounded reminder of how much clarification is still affordable.

## Regie memory impact

### `gmRegieMemory.supportFrontMemory`

Persists the active backstage support-front picture in compact form.

### `gmRegieMemory.supportFrontSummary`

A short summary surface for debugging and human GM inspection.

### `gmRegieMemory.usefulInformationDeltaSummary`

A short reminder of what kind of information delta the last selected seed provided.

### `gmRegieMemory.clarificationCost`

A memory-facing summary of the current clarification pressure.

## Prompt kit impact

`promptDossier.gmSystemPromptKit` now includes:

- `deltaInformationRules`
- `supportFrontMemoryRules`
- `clarificationCostRules`

These rules exist to make the hidden prep more disciplined, not more verbose.

They tell the MJ layer to:

- prefer seeds that **change the scenario meaningfully**,
- keep support fronts in memory unless they truly alter the next table-facing move,
- and calibrate explanation effort according to remaining clarification budget.

## Rules cue card

The runtime now adds:

- `rulesCueCards.when = scenario_guard`

This cue is intentionally transversal.
It reminds the MJ that the **scenario lane stays primary**.
NPC richness remains useful, but only when it changes the next meaningful situation.

## Practical reading

### When `usefulInformationDelta.band = high`

The selected seed does something genuinely useful for the scenario:

- new fact,
- new leverage,
- new front consequence,
- or cheap clarification of the next choice.

### When `supportLoad = stacked`

Several support fronts still matter backstage.
The runtime should **not** automatically surface them all.
Instead, it should keep one dominant line and preserve the others in hidden prep.

### When `clarificationCost.band = high`

The table can still be helped, but the visible output should stay narrow:

- one dominant lane,
- little or no extra branch opening,
- minimal clarification beyond what makes the next choice playable.

## What this layer is not

It is not:

- a semantic novelty detector,
- a full hidden-knowledge planner,
- a replacement for scenario design,
- or a license to suppress useful clarity when the table truly needs it.

The point is to **economize cognitive work** while preserving scenario continuity.

## Relationship with prior passes

This pass builds directly on:

- v168 medium-term regie memory and continuation pipeline,
- v169 scene-type reservoir and contracted output,
- v170 seed portfolio and load contracts,
- v171 front-indexed portfolio and regime contracts,
- v172 memory economy and intervention prep windows,
- v173 scene-window payoff memory and overload filtering,
- v174 multi-front continuity and soft output calibration.

v175 does not replace those layers.
It uses them to decide **which seed is still worth selecting and how much clarification is still worth paying for**.
