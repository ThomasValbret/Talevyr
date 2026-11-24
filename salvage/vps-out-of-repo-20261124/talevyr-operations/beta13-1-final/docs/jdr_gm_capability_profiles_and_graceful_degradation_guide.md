# JDR — GM capability profiles, table-autonomy profiles, compiled patterns, and graceful degradation

## Goal

Keep the **same game** playable across different runtime budgets and table preferences.

This pass does **not** create several games.
It adds an orchestration layer so the runtime can:

- calibrate what it can realistically support,
- notice when the table is already carrying the scene on its own,
- prefer compatible compiled scene patterns when improvisational regie would be too expensive,
- and degrade **cleanly** instead of failing noisily.

## Design rule

The core game stays the same:

- same declaration logic,
- same rules kernel,
- same player agency,
- same table-facing GM role.

What changes is the **support profile** around that core.

## New runtime surfaces

### `gmPrepRuntime.runtimeCapabilityProfile`

A bounded profile of what the current runtime can reasonably support.

It includes:

- `tier`
- `regieMode`
- `promptDisciplineNeed`
- `regieComplexityBudget`
- `socialInferenceBudget`
- `compiledPatternBias`
- `maxParallelScenarioThreads`
- `unsupportedLanes`

This is intentionally an **abstraction layer**.
The runtime should not reason directly from brand names or marketing labels.
It should reason from a bounded capability tier.

### `gmPrepRuntime.tableAutonomyProfile`

A bounded profile of how much the table is currently able and willing to carry the scene by itself.

It includes:

- `autonomyBand`
- `discussionEnjoyment`
- `actionHunger`
- `sceneAliveStatus`
- `nonInterventionPreference`
- `playerTalkWindow`

The important distinction is between:

- a scene that is **stalled**,
- a scene that is **still alive because players are productively talking**,
- and a scene that needs a visible GM push.

### `gmPrepRuntime.compiledPatternPolicy`

A compact policy for choosing **compatible compiled scene patterns**.

It includes:

- `compatiblePatterns`
- `preferredPatternId`
- `compiledFirst`
- `blockedPatterns`
- `gameIntegrityPolicy`

This lets the runtime move toward a compiled support pattern without silently changing the game.

### `gmPrepRuntime.gracefulDegradationPolicy`

A compact policy for what the system should simplify when budget is low.

It includes:

- `degradationMode`
- `nonInterventionPolicy`
- `compiledPatternBias`
- `parallelThreadCap`
- `visibleComplexityCap`
- `blockedLanes`
- `gameIntegrityNote`

The key idea is:
**degrade orchestration, not the core game.**

## Pipeline integration

The hidden GM pipeline now explicitly includes four additional backstage checks:

1. `capability_calibration`
2. `table_autonomy_profile`
3. `compiled_pattern_selection`
4. `graceful_degradation`

This happens **before** the later stages of seed rotation, continuation choice, and table-facing contraction.

So the runtime can first decide:

- what level of complexity is realistic,
- whether the table should be left alone for another beat,
- and whether a compiled pattern is safer than open improvisational branching.

## Memory economy

This pass is also a memory pass.
It does not add these profiles as isolated one-shot guesses.
It coordinates them with regie memory so the system can **avoid recomputing the same orchestration judgment repeatedly**.

`gmRegieMemory` now keeps compact summaries for:

- capability calibration,
- table autonomy,
- compiled-pattern choice,
- graceful degradation.

This matters because the system often does not need more reasoning.
It needs better reuse of a prior calibration.

## Non-intervention as a positive decision

One major change in this pass is that **non-intervention becomes explicit**.

The runtime can now decide:

- `hold`
- `watch`
- `nudge`
- `intervene`

This is not cosmetic.
It means the hidden regie can keep working while deciding that the visible GM output should remain minimal or absent for a moment because the players are already carrying the scene usefully.

## Compiled patterns are support, not rails

Compiled patterns here should be understood as **compatible scene supports**.
They are not hard rails and they are not alternative games.

Examples:

- inquiry witness chain,
- conversation hold,
- scarcity tick,
- checkpoint reframe,
- objective pressure lane.

These patterns exist to reduce runtime burden when necessary.
They do **not** replace open play.

## Prompt discipline

`promptDossier.gmSystemPromptKit` now includes:

- `capabilityCalibrationRules`
- `tableAutonomyRules`
- `compatiblePatternRules`
- `gracefulDegradationRules`

The hidden GM prep prompt also now explicitly mentions:

- capability calibration,
- table autonomy,
- compiled-pattern compatibility,
- graceful degradation,
- and the right to **hold space** when players are already productively carrying the scene.

## GM-facing cue

This pass adds:

- `rulesCueCards.when = hold_space`

This is a small but important operational reminder:
when the table is already alive, the best visible move may be to prepare silently rather than to interrupt.

## What this pass is not

It is not:

- a promise that every local model can run every style of campaign well,
- a justification for pretending that low-budget setups can sustain dense political or highly inferential scenes without loss,
- a redesign of the game itself.

It is a **tenue de route** pass.

## Practical reading

This pass should be read together with:

- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_open_objectives_net_yield_and_balance_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`

because it changes **how** the regie prepares and degrades the same scenario logic, not just what fields exist.

## v179 note — capability honesty now changes actual intervention posture

The capability and graceful-degradation layer is no longer only descriptive.
It now feeds an explicit scene posture and intervention policy.

In practice this means:

- a costly or non-recommended mode can trigger earlier compaction,
- a weak runtime can prefer a compiled fallback earlier,
- and a healthy table can now more explicitly justify hold, observe, release, or handoff rather than receiving unnecessary visible pressure.

The core principle remains unchanged:
**degrade orchestration, not the game.**

---

## v180 note — graceful degradation also needs temporal honesty

Graceful degradation is not only about choosing simpler support.
It is also about **not pretending to see a richer pivot than the runtime can really sustain**.

v180 therefore adds a small temporal discipline on top of the existing capability logic.

In practice, under weaker or more costly conditions, the runtime should now more often prefer:

- keeping the same simple posture line,
- avoiding repeated clarification,
- avoiding stacked pressure,
- preserving a working handoff,
- and only reinitializing posture on a real scene break.

This is still the same design rule:

- degrade honestly,
- but now also degrade **steadily**.


## v181 — honest degradation of intervention-effect reading

The intervention-effect layer also follows graceful degradation.
Under richer capability, the runtime may distinguish propagation, landing, dissipation, contradiction, and scene-break reset more explicitly.
Under weaker capability, it should fall back to a simpler but still honest rule:

- same recent intervention family,
- same-scene continuity still strong,
- therefore do not restack the same nudge too quickly.

This keeps v181 truthful under low budget: less nuance, but still less impatience.


## v182 — honest degradation of uptake reading

The uptake layer also degrades honestly.
Under richer capability, the runtime may distinguish more clearly between:

- not yet taken up,
- partial uptake,
- genuine uptake,
- misdirected uptake,
- abandonment,
- and overtaking by scene change.

Under weaker budget, the runtime must not pretend to infer subtle table dynamics.
It falls back to a simpler but still useful discipline:

- the recent nudge is still active,
- the scene is still continuous,
- a few visible signs suggest the table is or is not carrying it,
- therefore the system should remain prudent before repeating, releasing, or reopening the line.

This keeps v182 aligned with the core principle:
**degrade orchestration honesty, not the game.**

## v183 degradation note for targeted re-entry

The targeted re-entry layer also degrades honestly.

In richer mode, the runtime may distinguish:

- light reanchor,
- compact then return floor,
- handoff relay,
- pressure already sufficient,
- and firmer re-entry.

In simpler mode, it falls back to a smaller but truthful discipline:

- do not restack what is still alive,
- choose at most one support function,
- do not mix clarification and pressure,
- and do not resurrect an overtaken line.


## v184 note: graceful degradation for recent-line arbitration

The recent-line arbitration layer must also degrade honestly.

In richer mode, the runtime may distinguish more clearly between:

- primary recent line,
- secondary background line,
- dormant line,
- and overtaken line.

In simpler mode, the runtime should still remain truthful with a smaller rule:

- at most one recent line stays primary,
- older lines do not compete by inertia,
- and dormant lines are not revived for free.

So graceful degradation here does **not** mean pretending to arbitrate many lines finely under weak budget.
It means keeping the single-line discipline while cutting nuance.

## v185 note — honest degradation for line spend

Under weaker budget, the runtime should not pretend to read subtle line exhaustion. It should use a smaller honest rule: keep the current primary line while it is still visibly alive, retire it when its spend is clear, and only then allow a successor line. Rich mode may distinguish carried vs spent more cleanly; simple mode should not fake that nuance.

## v186 note — succession also degrades honestly

The graceful-degradation rule now also applies to successor birth.
Under weaker runtime conditions, the system should not pretend to arbitrate a rich succession picture.
It should stay honest and bounded:

- defer while the current primary line is not spent,
- let a clearly table-borne successor stay table-led,
- allow at most one light relay when truly needed,
- treat a real scene break as a fresh line rather than fake inherited continuity.

This keeps the same rule intact:
**degrade orchestration, not the game.**


## v187 note — fresh-successor stabilization also degrades honestly

Under weaker runtime conditions, the system should not pretend to read a rich stabilization drama for a fresh successor.
It should stay honest and bounded:

- if the fresh successor was just named, let it breathe,
- if the table visibly starts carrying it, let first uptake land,
- if the picture starts wobbling, freeze it rather than relaying again,
- and do not open a competing successor just to look smart.

Rich mode may distinguish fragile vs first uptake vs stable more cleanly.
Simple mode should still keep the same anti-oscillation discipline without faking deeper insight.


## v188 affected points only

v188 keeps graceful degradation honest.
Under weak budget, the runtime must **not** pretend to compute a rich theory of normalization.
The simple fallback is smaller and explicit:

- if a stabilized successor is still fresh, keep protection briefly,
- if the table keeps carrying it, let protection decay,
- if decay is already done, merge it into the ordinary current line and do not reopen special handling.

This is a consumption-layer simplification, not a change to the upstream balance of posture, continuity, uptake, support shape, or succession.

## v189 addendum — honest degradation for post-merge residual memory

v189 does not claim a richer post-merge intelligence than the runtime can actually support.
Under weaker conditions, the runtime should still be able to do something honest and small:

- keep at most one silent merged-origin cue after normalization,
- allow recall only when the current line is visibly wobbling,
- clear that cue on a scene break,
- and refuse to recreate a parallel special successor status.

### Explicitly affected here

- honest simple-mode reading of `interventionSuccessorResidualMemory`
- explicit no-double-status guard under low budget

### Explicitly not rebalanced here

- capability grading for older GM-regie layers
- non-recommended thresholds
- compiled support pattern policy

## v190 addendum — honest degradation for terminal residual decay

Under weaker budget, the runtime should not pretend to reason finely about long residual afterlives. It should use a simpler deterministic ladder: if the current line still visibly wobbles, let the residual cue linger briefly; otherwise fold it down into ordinary memory quickly, and clear it on scene break.

## v214 note — graceful degradation now includes output survival, not only orchestration simplification

The graceful-degradation doctrine still remains:
**degrade orchestration, not the game.**

This pass extends that doctrine one step further for covered runtime roles.

A weak or failing role no longer has to choose between:

- pretending everything is fine,
- or collapsing the turn.

The runtime can now degrade into:

- a repaired usable output,
- a different configured slot,
- or a minimum continuity text,

while still surfacing the fact that degradation happened in hidden/regie truth.

