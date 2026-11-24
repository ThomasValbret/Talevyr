# JDR — scene posture contract and intervention policy guide

## Goal

Turn hidden GM calibration into a **small operational decision**.

The previous passes already taught the runtime to estimate:

- what the table seems to want,
- what the runtime can honestly support,
- which scenario structure is currently live,
- which compiled support patterns remain compatible,
- and when a regime becomes recommended, costly, or non-recommended.

v179 does **not** add a new heavy simulation layer.
It closes the loop:

**calibration → scene posture → intervention policy → MJ output contract**

The purpose is simple:
by the time the visible GM answer is produced, the system should already know **why it is intervening or not**, **under which posture**, and **what kind of output shape this implies**.

## What belongs to the game and what does not

### Game layer

The game layer still contains:

- free declaration,
- the same rules kernel,
- visible dice on the player side,
- the same player-facing GM role,
- the same scenario priorities.

v179 does **not** change any of this.

### Hidden regie layer

The hidden regie layer decides:

- whether the current scene should be left alone,
- whether hidden prep should mostly compact and memorize,
- whether one clarification is still needed,
- whether pressure should be injected,
- whether visible output must stay extremely light,
- whether a compiled pattern should be preferred because the rich mode is too costly.

### Scene posture layer

Scene posture is a **synthetic backstage result**.
It is not a simulation of the whole scene and not a replacement for scenario structure.

It answers one question:

- *How should the regie stand in this scene right now?*

### MJ output contract layer

The MJ output contract is not the final text itself.
It is a bounded constraint bundle that tells the renderer how the next visible answer should behave.

It stabilizes things such as:

- density,
- directivity,
- whether silence is still a positive choice,
- whether a clarification is allowed,
- whether a dramatic step is needed,
- whether the answer should hand off clearly to players.

### Graceful degradation layer

Graceful degradation still means:

- simplify orchestration,
- simplify refinement,
- prefer robust compiled support when needed,
- **do not** change the core game.

v179 simply makes that honesty usable inside actual intervention decisions.

## Main new surfaces

### `gmPrepRuntime.scenePosture`

This is the core synthesis surface.

It derives from existing calibration such as:

- `runtimeCapabilityProfile`
- `tableAutonomyProfile`
- `tableStyleHierarchy`
- `scenarioStructureProfile`
- `compiledPatternPolicy`
- `nonRecommendedModeThresholds`
- `gracefulDegradationPolicy`
- `tableInfoStatus`
- `clarificationCost`
- front density

The posture remains short and bounded.
The current pass uses postures such as:

- `hold`
- `observe`
- `compress`
- `clarify`
- `pressure`
- `escalate`
- `release`
- `handoff_to_players`

These are not alternate scene systems.
They are backstage stances.

### `gmPrepRuntime.interventionPolicy`

This is the operational layer that follows posture.

It answers things like:

- should the regie stay silent,
- should it compact now,
- should it clarify,
- should it inject pressure,
- should it accelerate,
- should it hand off to players,
- should it recenter,
- should it fall back to a safer compiled pattern.

This is intentionally small.
The system should not explode posture into dozens of mini-decisions.

### `gmPrepRuntime.mjOutputContract`

This is the visible-output contract derived from posture plus intervention policy.

It carries bounded output-shape controls such as:

- `density`
- `directivity`
- `nonInterventionRight`
- `clarificationNeed`
- `needsAmorce`
- `dramaticStepNeed`
- `maxSentences`
- `mustNameNextActor`
- `questionShape`
- `mustPreserve`
- `forbid`

The contract is not meant to freeze style.
It is meant to keep the next MJ answer coherent with the current regie stance.

### `gmPrepRuntime.surInterventionRisk`

This is the small transverse safety signal added in v179.

It does not veto output.
It warns when the regie is likely to overrun a scene that is:

- already alive,
- structurally asking for breathing room,
- or locally shifted away from immediate dramatic pressure.

The point is not to make the GM passive.
The point is to make **non-intervention a positive, explicit decision** when appropriate.

## How the system decides

The decision chain is now easier to explain.

### 1. Reuse existing calibration first

The runtime reuses what it already knows about:

- runtime capability,
- table autonomy,
- campaign-vs-scene style drift,
- dominant scenario structure,
- recommendation status,
- current information clarity,
- clarification cost,
- front density.

This avoids inventing a new heavy arbitration system.

### 2. Collapse calibration into one scene posture

The runtime then selects one bounded posture.

Typical examples:

- if the table is already carrying the scene and the scene structurally wants breathing room, use `release` or `handoff_to_players`;
- if the regime is non-recommended under current conditions, prefer `compress` or `clarify` over rich social weaving;
- if the next playable step is still blurry, use `clarify`;
- if the scene is truly in pressure or conflict, use `pressure` or `escalate`;
- if nothing forces visible action, keep `hold` or `observe`.

This stage explains **why the regie stands this way now**.

### 3. Convert posture into a small intervention policy

The posture is then converted into a concrete hidden decision:

- stay silent,
- compact and reframe,
- clarify lightly,
- inject pressure,
- accelerate,
- or hand off.

This is the place where recommendation status now matters in practice.

Examples:

- a costly or non-recommended mode can trigger earlier compaction,
- a non-recommended rich mode can push the system toward a more robust compiled fallback,
- a healthy player-led scene can preserve silence as the main action.

### 4. Derive the visible MJ output contract

Only after that does the runtime shape the visible answer.

This means output form is no longer guessed from raw scene type alone.
It is grounded in:

- the chosen posture,
- the intervention policy,
- the inherited scene contract,
- the current output calibration.

### 5. Emit a soft over-intervention signal

Finally, the runtime exposes whether the projected intervention seems likely to overrun the scene.

This does not hard-ban action.
It reminds the hidden GM that some scenes should be allowed to breathe.

## Meaning of the posture set

### `hold`

The regie keeps its hands off the scene for now.
This is appropriate when the table is still playing usefully and no clear drift or blockage forces visible correction.

### `observe`

The regie is not fully absent, but it keeps to silent monitoring.
This is appropriate when the system wants one more beat of evidence before intervening.

### `compress`

The regie simplifies the hidden situation and prepares a tighter next beat.
This is useful when the current rich mode is too costly or when front density and recommendation status make continued open refinement wasteful.

### `clarify`

The regie allows one bounded clarification step.
This is useful when the next playable handle is still too blurry.

### `pressure`

The regie introduces a modest dramatic push.
This is useful when the structure is pressure- or pivot-oriented and the scene actually needs motion.

### `escalate`

The regie takes a harder dramatic step.
This should stay rarer and mostly belongs to urgent conflict/survival logic.

### `release`

The regie explicitly lets the scene breathe.
This is useful when players are productively carrying a scene whose structure wants room.

### `handoff_to_players`

The regie actively yields the beat back to the players.
This is stronger than passive observation and signals that further hidden pushing would likely be noise.

## Pipeline effect

The hidden GM pipeline now includes explicit steps for:

- `scene_posture`
- `intervention_policy`
- `mj_output_contract`
- `over_intervention_risk`

These appear after capability/style/structure/recommendation calibration and before final table output.

This matters because the runtime can now say:

- *the scene is costly but still playable, so compact now and reframe lightly*,
- *the table is carrying the beat, so hold or hand off*,
- *the next playable handle is still blurry, so clarify once*,
- *the structure supports pressure, so add one dramatic step*,

instead of letting the visible output implicitly improvise all of that.

## Memory and regie reuse

v179 is also a memory-economy pass.

`gmRegieMemory` now keeps compact summaries of:

- scene posture,
- intervention policy,
- MJ output contract,
- over-intervention risk.

This prevents the system from repeatedly rediscovering the same operational stance every beat.

## Design constraints respected by this pass

This pass intentionally does **not**:

- create multiple games,
- replace scenario structure with a new planner,
- create a heavy actor simulation,
- force visible intervention every turn,
- forbid play under weak budget,
- promise rich refinement when the mode is already non-recommended.

It adds a **small decisive layer**, not a second engine.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_table_style_hierarchy_scenario_patterns_and_non_recommended_thresholds_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`

because v179 is fundamentally a pass about **making existing backstage calibration actionnable**, not about changing visible rules or the underlying game.


## v181 — effect-aware intervention policy and output contract

The policy/contract chain is now enriched by `interventionEffectState`.
This means the runtime can distinguish between:

- a posture that still points toward clarification,
- and a previous clarification that is already landing and therefore should not be repeated yet.

Likewise, the output contract can now carry effect-oriented directives such as letting the question land, recognizing pressure already in play, or preserving a handoff that players are still using.

So posture still says **what line the GM should broadly hold**, while intervention effect says **whether the most recent visible nudge is still doing work right now**.


## v182 — uptake and closure now refine the same contract chain

The v182 pass does not replace posture, intervention policy, or the MJ output contract.
It refines the same chain with one bounded question:

- is the table actually carrying the recent line yet?

The contract can now distinguish several operational cases without becoming heavier:

- **players already carrying it** → stay light, do not restate the same question,
- **partial uptake** → leave room and avoid crowding the table,
- **weak or misdirected uptake** → allow at most one light reframe,
- **closure likely** → release the line instead of supporting it again,
- **uptake still insufficient** → reopening help becomes legitimate again.

This matters because v181 already knew whether a nudge could still be active.
v182 adds the missing release discipline:
active does not automatically mean unsupported, and taken up does not automatically mean the GM should speak again.

## v183 note: posture does not directly imply support shape

The posture still says how the regie should stand in the current scene.
But v183 adds a second bounded question before visible delivery:

- if a re-entry becomes legitimate, what **single minimal support shape** is now allowed?

So posture and support shape must not be confused.
A `pressure` posture may still collapse to `pressure_already_sufficient`, just as a `clarify` posture may produce only a `light_reanchor` instead of a new clarification-plus-push blend.

This is why the intervention policy and MJ output contract now also reflect:

- `reentryReason`
- `supportShape`
- `supportDirective`
- and `doNotMixClarifyAndPressure`


## v184 note: posture and support shape still do not decide the line picture by themselves

Posture still answers:

- how the regie should stand in the scene now.

Support shape still answers:

- what single visible support form is allowed now for the current recent line.

v184 adds one more question after that:

- if several recent lines still exist in memory, which one is the primary line now, which ones stay secondary, and which dormant line must not be revived?

So posture, support shape, and line arbitration must not be confused.

The intervention policy now inherits not only:

- posture,
- temporal continuity,
- effect,
- uptake,
- support shape,

but also:

- `lineArbitrationReason`,
- `supportPrimaryLineOnly`,
- `deferSecondaryLine`,
- `doNotReviveBackgroundLine`.

This is what lets the policy say, in practice:

- support this one recent line only,
- keep the old one in the background,
- and do not split the visible re-entry across competing recent objects.

## v185 note — primary-line lifecycle

v185 adds a final bounded question after line arbitration: once a line is primary, is it still alive, merely carried by the table, already spent, or retired enough that a successor line may open? This does not replace posture or intervention policy. It explains when policy should keep the current line small but alive, when it should retire a spent line cleanly, and when successor-line opening is now legitimate.

## v186 note — intervention policy now carries successor-birth discipline

The intervention policy and MJ output contract now also expose a small successor-birth picture.
This does not turn posture into a scheduler.
It only means that once a primary line is spent or retired, the runtime can say more clearly whether:

- succession must still stay deferred,
- a successor is merely latent,
- the table is already carrying the next handle,
- one light named relay is legitimate,
- or a scene break resets the line picture entirely.

This makes visible output cleaner because the contract can now forbid:

- forcing a successor too early,
- using succession as an excuse for extra pressure,
- and treating a fresh scene line as continuation of the previous primary.


## v187 note — policy and contract now also stabilize a fresh successor

v187 adds one more bounded question after successor birth: once a successor line has just appeared, is it still fragile, already in first uptake, stable enough to stop special handling, or at risk of oscillation because the GM would relay it twice or bounce back toward the retired primary line?

This still does **not** turn intervention policy into a scheduler.
It only lets policy and contract say more clearly that they should now:

- let a fresh successor breathe,
- let first uptake land,
- avoid re-relaying the same fresh successor,
- avoid bouncing back to the retired primary line,
- and avoid opening a competing successor before the first one stabilizes.


## v188 affected points only

v188 does not reopen posture balance, transition balance, or support-shape balance.
It only enriches `interventionPolicy` and `mjOutputContract` with successor-normalization fields so a stabilized successor can move through three bounded states:

- still specially protected,
- protection decaying,
- cleanly merged into the ordinary current line.

Operationally this means the policy/contract layer can now say:

- keep successor-specific protection for one more beat,
- let that protection decay without reopening the same successor problem,
- and once normalized, treat the line as ordinary current-line handling.

## v189 addendum — successor residual memory after clean merge

v189 does **not** rebalance scene posture, intervention posture selection, or the older hidden-regie chain.
It only adds one new post-merge policy/contract surface:

- `interventionSuccessorResidualMemory`

This means `interventionPolicy` and `mjOutputContract` can now also expose:

- whether a normalized merged successor keeps only a silent minimal trace,
- whether the merged origin may be recalled briefly if the current line wobbles,
- and why that cue must remain memory-only rather than a second special status.

### Explicitly affected here

- policy visibility for residual merged-origin cues
- contract visibility for “memory-only, no double status” guards

### Explicitly not rebalanced here

- scene posture selection
- clarification / pressure / handoff policy
- over-intervention balance
- any earlier line-selection or successor-selection layers

## v190 addendum — residual decay and ordinary-memory merge

v190 does not rebalance posture or intervention policy. It adds one final post-merge question: should a residual merged-origin cue still linger briefly, should it now merge into ordinary regie memory, or should any special residual status disappear entirely? This makes the policy and contract cleaner at the tail end of successor handling.


## v191 addendum — macro closure follows posture, it does not replace it

v191 adds a closure-and-aftermath layer after the recent-line chain.
This does **not** replace scene posture or intervention policy.
It only means that once the line picture is clean enough, the hidden regie may also decide whether it is:

- still playing,
- closing only the scene,
- stopping the session,
- or closing the adventure.

The important rule remains:

**posture still governs how the regie stands in the scene; session closure only governs how the regie may stop or close once the scene is already ready enough.**
