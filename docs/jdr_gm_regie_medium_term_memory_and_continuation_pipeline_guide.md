# JDR — medium-term GM regie memory and continuation pipeline guide

## Goal

Reduce prompt load on the MJ layer by turning hidden preparation into a compact deterministic backbone instead of leaving the LLM to reconstruct everything from raw history.

This pass adds three connected surfaces:
- `gmRegieMemory`
- `gmPrepRuntime.continuationScenarios`
- `gmPrepRuntime.pipeline`

The aim is not to automate the whole game master.
The aim is to prepare the next table-facing move with less waste, less repetition, and better continuity.

## Design rule

The hidden MJ layer should:
- remember only a bounded amount of useful pressure,
- keep a reusable medium-term trace,
- prioritize active fronts instead of flattening all recent events,
- prepare one dominant table-facing output,
- keep reserve seeds backstage.

## Runtime surfaces

### `gmRegieMemory`

A bounded medium-term backstage memory for the MJ.

Contains:
- `version`
- `memoryBand`
- `horizonTurns`
- `rememberedDetails`
- `carryForwardAmorces`
- `recurringThreads`
- `frontPriorityLadder`
- `summaryText`

This is not a transcript.
It is a compact MJ-facing retention layer.

### `gmPrepRuntime.continuationScenarios`

A short prioritized list of possible next scene pressures.

Each scenario carries:
- `id`
- `frontName`
- `priorityScore`
- `kind`
- `title`
- `publicGoal`
- `hiddenUse`
- `pressure`
- `drive`
- `reasons`

These scenarios are for backstage arbitration, not player exposition.

### `gmPrepRuntime.pipeline`

An explicit hidden pipeline:
- `collect`
- `compact`
- `seed`
- `tableOutput`

This gives the MJ layer a structured path from recent action to next playable output.

## Pipeline logic

### Collect

Gather:
- recent history lines,
- active front signals,
- latest important PNJ frames,
- the most reusable concrete details.

### Compact

Decide whether the hidden trace should be compacted now.
Store:
- a short working memory summary,
- a medium-term summary,
- the reason for compaction.

### Seed

Choose:
- one primary seed,
- reserve seeds,
- a short family list,
- continuation scenarios ranked by front pressure.

### Table output

Prepare:
- one dominant public goal,
- one dominant front,
- what must remain hidden.

## Prompt discipline

`promptDossier.gmSystemPromptKit` now includes stronger backstage constraints such as:
- `absolutelyUse`
- `neverUse`
- `tableOutputContract`
- extended `hiddenPrepPhases`

This is meant to keep the MJ layer from:
- dumping raw prep,
- reciting seeds,
- exposing private regie,
- or flattening multiple tensions into one vague summary.

## What this layer is not

It is not:
- a full campaign brain,
- a long-term archive of every scene,
- a second full narrative engine,
- a player-visible prediction layer.

It is a bounded backstage continuity and preparation aid.


## v169 addendum — scene-type reservoir and contracted output

The v168 pipeline is now more selective.

Backstage prep does not only prioritize fronts anymore.
It also classifies the current scene type, keeps a continuation reservoir per scene family, filters seeds by active front plus tempo, and exposes a stricter contracted output shape for the visible MJ answer.

New important surfaces include:

- `gmPrepRuntime.sceneType`
- `gmPrepRuntime.tempoBand`
- `gmPrepRuntime.continuationReservoir`
- `gmPrepRuntime.selectedSceneReservoir`
- `gmPrepRuntime.amorceSelection`
- `gmPrepRuntime.pipeline.tableOutput.contract`

This further reduces the amount of raw hidden state the LLM has to reconstruct before answering the table.

## v170 addendum — medium-term seed portfolio

The medium-term regie memory now carries a compact summary of the current seed portfolio through:

- `gmRegieMemory.amorcePortfolioSummary`
- `gmRegieMemory.recentPrimaryAmorces`
- `gmRegieMemory.rotationPressure`

This means medium-term memory no longer remembers only fronts and details.
It also remembers which backstage seeds are starting to wear out.

## v172 — memory economy and intervention prep windows

The GM layer now carries a strict seed budget, a small dynamic-seed pool driven by memory, explicit intervention prep windows, and a short forecast stage so hidden prep can anticipate the next beat without bloating the table-facing output.


## v174 note

See `jdr_gm_multifront_scene_window_and_soft_output_calibration_guide.md` for the scene-window multi-front continuity, payoff-echo damping, and soft output-calibration layer.


## v175 note

See `jdr_gm_useful_information_delta_and_support_fronts_guide.md` for the useful-information-delta layer, active support-front memory, and clarification-cost calibration.

## v176 extension — open objectives, net yield, and clarify-vs-push arbitration

The regie memory layer now also supports a higher-level scenario arbitration step.

This adds three practical surfaces:

- `openScenarioObjectives`
- `scenarioNetYield`
- `dramaClarificationBalance`

The purpose is not to create a second planning engine.
It is to reuse the medium-term regie memory so the hidden prep can decide:

- which scenario objectives are still open,
- whether a candidate seed really advances the scenario,
- and whether the next visible answer should clarify once more or push the scene forward.

This keeps the overall priority intact:
**scenario continuity first, hidden prep economy first, visible MJ output still bounded.**

## v177 note — capability calibration and table autonomy

The regie pipeline now also calibrates runtime capability, table autonomy, compatible compiled patterns, and graceful degradation before later continuation selection. This is meant to preserve the same game under different runtime budgets, not to create a second game mode.

## v178 note — style hierarchy, scenario structure, and honest thresholds

The medium-term regie layer now also keeps a compact memory of:

- campaign-versus-scene style hierarchy,
- dominant scenario structure,
- and whether the current mode is recommended, costly, or non-recommended.

This matters because hidden prep should not repeatedly rediscover the same posture mismatch or the same runtime honesty problem.
The memory layer now helps the runtime reuse a prior calibration such as:

- *the campaign is intrigue-heavy but this scene needs breathing room*,
- *the scene is still socially dense but the current runtime budget makes a rich treatment costly*,
- *a clarification pattern is safer than a broad multi-front social weave right now*.

## v179 note — scene posture, intervention policy, and output contract reuse

The medium-term regie memory now also carries compact summaries of:

- scene posture,
- intervention policy,
- MJ output contract,
- and over-intervention risk.

This keeps the hidden GM from recalculating the same operational stance every beat.
The memory layer is now expected to remember not only *what matters*, but also *how the regie is currently supposed to stand toward the scene*.

---

## v180 extension — temporal continuity inside the same pipeline

The continuation pipeline now also carries a **small temporal discipline**.

This does not replace the existing pipeline.
It refines it.

The hidden GM now reuses recent regie memory to qualify:

- whether the current beat is still the same scene,
- whether the scene only shifted softly,
- whether a structural pivot happened,
- whether a real scene break occurred,
- and whether a recent clarification or pressure is probably still active.

This adds three compact surfaces to the continuation backbone:

- `sceneTransitionDiscipline`
- `scenePostureContinuity`
- `postureJitterRisk`

The important design rule is unchanged:

- **reuse** recent regie memory,
- do **not** re-simulate the scene from scratch,
- and do **not** let posture zigzag on local micro-variation.


## v181 — intervention-effect persistence reuse

The medium-term regie memory now also keeps a compact summary of recent intervention effect.
This does not create a new memory subsystem.
It reuses the same regie memory band so the next beat can remember whether a recent clarification, pressure push, compaction, or handoff is still active, already landing, dissipated, contradicted, or reset by a real scene break.

The design rule stays unchanged:

- keep the trace short,
- reuse it before recomputing visible policy,
- and let persistence of effect remain operational rather than psychological.


## v182 — reuse recent uptake and release state

The medium-term regie memory now also keeps a compact summary of **table uptake** for the recent intervention line.
This is deliberately small.
It does not add a ledger of open questions or a social-state simulator.
It only preserves enough to answer practical continuity questions on the next beat:

- is the previous nudge still not really taken up,
- are players already carrying it,
- is uptake only partial and worth leaving space for,
- did the line become misdirected,
- was it abandoned,
- or has scene evolution overtaken it.

This reuse matters because v182 must decide closure and release from the **same regie memory band** already used for posture, continuity, and effect persistence.
The rule stays unchanged:

- reuse recent hidden state first,
- avoid rebuilding logic from scratch,
- keep only compact summaries useful for the next beat.

## v183 targeted re-entry note

The regie memory now also reuses a compact `interventionSupportShape` surface.
This keeps medium-term regie able to remember, in a bounded way:

- why a recent line was still weakly carried,
- what minimal support shape was preferred,
- whether the next visible move had to remain single-purpose,
- and whether a line should not be resurrected once overtaken.

Operationally, the pipeline now reads:

effect → uptake → support shape → intervention policy → MJ output contract

rather than jumping directly from uptake to visible policy.


## v184 note: medium-term regie memory now carries a compact recent-line picture

The regie memory now also reuses a compact `interventionLineArbitration` surface.

This means medium-term regie memory can now remember, in a bounded way:

- what the last primary recent line was,
- which recent lines were left in the background,
- whether a dormant-line guard was active,
- and whether no line merited re-entry at all.

This matters because the continuation pipeline should not rediscover, every beat, that an older clarification is no longer the line worth supporting.

The hidden chain therefore becomes easier to explain as:

**effect → uptake → support shape → line arbitration → intervention policy → MJ output contract**

The memory rule stays the same:

**reuse compact recent-line state instead of creating a separate open-issues ledger.**

## v185 note — remembering line spend without a scheduler

The regie memory now also benefits from a compact primary-line lifecycle picture: keep, carried, spent, retired_overtaken, or retired_by_scene_break. The design rule stays the same: reuse the recent-line picture already built by effect, uptake, support shape, and line arbitration rather than creating a new ledger of open/closed issues.

## v186 addendum — successor-line birth stays compact

The medium-term regie memory now also keeps a compact succession picture through:

- `gmRegieMemory.interventionLineSuccession`
- `gmRegieMemory.interventionLineSuccessionSummary`

This does **not** create a second queue of future lines.
It only lets the next beat remember whether:

- succession was still deferred,
- a successor remained latent,
- the table had already borne the successor,
- one light named relay was preferred,
- or a scene break started a fresh line instead.

The pipeline therefore stays compact:

- lifecycle retires or preserves the current primary line,
- succession decides whether a next line may be born,
- the contract stays bounded and table-facing.


## v187 addendum — remembering fresh-successor stabilization without a scheduler

The medium-term regie memory now also keeps a compact stabilization picture through:

- `gmRegieMemory.interventionSuccessorStabilization`
- `gmRegieMemory.interventionSuccessorStabilizationSummary`

This still does **not** create a queue of future relays.
It only lets the next beat remember whether a fresh successor was:

- still fragile,
- already in first uptake,
- already stable enough,
- or at risk of oscillation.

The chain therefore stays compact:

- succession decides whether a next line may be born,
- stabilization decides whether that fresh successor should breathe, land, or be frozen against oscillation,
- and the contract remains bounded and table-facing.


## v188 affected points only

v188 extends medium-term regie memory with compact successor-normalization summaries.
This does **not** create a second continuation planner.
It only lets the next beat remember:

- whether a stabilized successor was still protected,
- whether protection was already decaying,
- whether the successor was already normalized,
- and whether fresh-successor handling should not be reopened.

The continuation pipeline therefore consumes successor stabilization and normalization in sequence instead of re-litigating succession from scratch every beat.

## v189 addendum — residual memory after successor merge

v189 extends medium-term regie memory with one more **bounded post-merge summary**.
After a successor has already been normalized and merged into the current line, regie memory may now keep only:

- a minimal merged-origin cue,
- an optional recall-if-needed status,
- or a clean reset on scene break.

The important constraint is that this summary is **not** a second live status.
It is only a compact reminder that a line recently came from a merge and may still need a brief recall of that origin.

### Explicitly affected here

- residual merged-origin summaries in `gmRegieMemory`
- `/gm-regie` digest readability for post-merge trace state
- continuation-pipeline reuse of that compact cue

### Explicitly not rebalanced here

- scene posture continuity
- intervention effect persistence
- uptake / closure
- support shape
- line arbitration / lifecycle / birth / stabilization / normalization

## v190 addendum — terminal dissipation of residual successor traces

After v189, medium-term regie memory could still keep a minimal merged-origin cue. v190 adds the final discipline: that cue may linger briefly while the current line still wobbles, then it should merge into ordinary regie memory, then any special residual status should disappear entirely. This keeps memory economical and prevents a post-merge trace from floating too long as a pseudo-status.


## v191 addendum — closure summaries and aftermath handoff

The medium-term regie memory now also carries compact closure summaries through:

- `gmRegieMemory.sessionClosureDiscipline`
- `gmRegieMemory.sessionClosureDisciplineSummary`

This does not turn medium-term memory into a campaign-ending planner.
It simply lets the next beat remember whether the previous state was:

- only a scene close,
- a clean session stop point,
- or a real adventure close,

and which minimal aftermath shape was justified.


## v193 addendum — carryover is now explicit or absent

The medium-term regie memory can now store `sessionCarryoverGate` and its compact summary.

The important rule is not to preserve a fuzzy between-session continuity.
The runtime now prefers either:

- no carryover,
- or one explicit carryover anchor only.

This remains aligned with the memory-economy rule:

**reuse one compact anchor, or reuse nothing — do not create a diffuse intermediate journal.**
