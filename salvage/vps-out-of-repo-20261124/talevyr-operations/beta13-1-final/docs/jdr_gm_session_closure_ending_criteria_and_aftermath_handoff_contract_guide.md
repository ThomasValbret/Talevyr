# JDR — GM session closure, ending criteria, and aftermath handoff contract guide

## Goal

v190 made hidden GM regie cleaner at the **tail end of recent-line handling**.

v191 addresses the next weakness at a different scale:

**the runtime should know when it is only closing a scene, when it may stop a session cleanly, and when it may actually close an adventure — without collapsing those three levels into the same gesture.**

The practical goal is to answer questions such as:

- why is this only a scene close and not yet a session stop?
- why may the session stop here even though the adventure remains open?
- why is a minimal aftermath enough here?
- why should the runtime refuse a total epilogue when only the scene is resolved?
- why should a real adventure close remain rarer and more explicit than a scene fallback or a session stop point?

## What the pass does not do

v191 does **not**:

- build a campaign planner,
- create a season/arc scheduler,
- decide long-term campaign pacing,
- replace scene posture, continuity, uptake, or recent-line regie,
- or auto-write a large epilogue system.

It adds only a **small macro-closure discipline** on top of the already existing hidden regie chain.

## Where v191 sits in the chain

The hidden chain now reads:

**scene posture → transition → continuity → effect → uptake / closure → support shape → line arbitration → primary-line lifecycle → successor birth → successor stabilization → successor normalization → residual memory → residual decay**

then, at the macro boundary:

**session closure discipline → intervention policy → MJ output contract**

This order matters.
The runtime should not try to decide a session stop or an adventure end before it already knows:

- whether the current scene is actually resolved,
- whether the current primary line is spent or retired,
- whether the successor tail is already normalized and dissipating cleanly,
- whether open scenario objectives still demand immediate continuation,
- and whether the next short lane still clearly asks for more live play now.

## The new surface: `gmPrepRuntime.sessionClosureDiscipline`

This is the v191 core surface.
It does not replace `interventionUptakeState` or `interventionLineLifecycle`.
It reads the **macro closure picture** that follows them.

Current fields include:

- `sessionClosureInferenceMode`
- `sessionClosureState`
- `sessionClosureReason`
- `sessionClosureDirective`
- `closureStep`
- `sceneClosureReady`
- `sessionClosureReady`
- `adventureClosureReady`
- `mustSeparateSceneAndSessionClosure`
- `mustSeparateSessionAndAdventureClosure`
- `aftermathMode`
- `aftermathShouldStayMinimal`
- `aftermathShouldNameCost`
- `aftermathShouldNameOpenThread`
- `aftermathShouldNameStopPoint`
- `allowNextHookTease`
- `doNotOpenFreshMajorFrontInClosure`
- `closureOverridesFreshPressure`
- `summary`

The important point is not the field count.
The important point is that v191 keeps **three closure levels** distinct and inspectable.

## Distinguish scene close, session stop, and adventure end

This is the main design rule of v191.

Examples:

- a scene may resolve while the table still has enough live material to continue immediately,
- a session may stop cleanly even though the adventure clearly remains open,
- an adventure may close only when the local line is resolved **and** the current open-objective picture no longer demands immediate continuation,
- a scene break is not automatically a session end,
- and a session stop is not automatically an adventure epilogue.

So v191 refuses to equate:

- a local resolution,
- a practical stop point,
- and a total ending.

## Session-closure states

Current bounded states are:

- `continue_play`
- `scene_close_only`
- `session_soft_close`
- `adventure_close`
- `fresh_scene_reset`

### `continue_play`

The scene still needs live play.
No macro closure contract should be injected yet.

### `scene_close_only`

The current scene can close cleanly, but the table still has immediate material to carry forward now.
This is a **local closure**, not a stop-of-play claim.

### `session_soft_close`

The scene is resolved enough that the current session may stop cleanly.
The adventure remains open.
The correct output is a **minimal stop point**, not a false total ending.

### `adventure_close`

The scene is resolved, open scenario objectives have fallen sufficiently quiet, and no immediate next-handle strongly demands further live continuation.
Only here does a small epilogue-like aftermath become legitimate.

### `fresh_scene_reset`

A true scene break resets the local line picture, but does **not** by itself claim a session end or an adventure end.

## Aftermath modes

Current bounded aftermath modes are:

- `none`
- `scene_fallout`
- `session_recap`
- `adventure_epilogue`

### `none`

No aftermath handoff should be added.
The table should keep playing.

### `scene_fallout`

The runtime may mark the immediate fallout of the resolved scene, but should not imply that the session or adventure is over.

### `session_recap`

The runtime may name a stop point, possibly one cost or one open thread, then stop cleanly.
This is not a total epilogue.

### `adventure_epilogue`

A minimal epilogue becomes legitimate only when the adventure itself is actually closing.
Even here, the pass stays small and refuses a planner-like wrap-up system.

## The bounded closure ladder

v191 follows a small deterministic closure ladder:

1. **keep playing** while the scene still needs live play
2. **close the scene only** when the local exchange resolves but the table can continue now
3. **allow a soft session stop** when the table has a clean stop point but the adventure remains open
4. **allow a minimal adventure close** only when the open-objective and forecast picture no longer demands immediate continuation
5. **reset on scene break** without confusing that reset with a total ending

This is intentionally small.
It is not a campaign planner.
It is a bounded closing-contract discipline.

## How the system decides

## 1. Reuse the existing regie chain first

v191 follows the same memory-economy rule as previous passes.
It first reuses:

- `sceneTransitionDiscipline`
- `interventionUptakeState`
- `interventionLineLifecycle`
- `interventionSuccessorResidualDecay`
- `openScenarioObjectives`
- `scenarioNetYield`
- `shortForecast`
- medium-term regie memory

It does **not** create a second macro-story engine.

## 2. Check whether the current scene is actually ready to close

Before talking about session or adventure closure, the runtime checks:

- whether the current scene is resolved enough,
- whether local uptake closure is real,
- whether the primary line is spent or retired,
- whether the successor tail has already stopped asking for special handling.

If not, closure stays at `continue_play`.

## 3. Distinguish local closure from practical stop point

Once the scene is locally closeable, the runtime asks:

- does the table still have clear immediate material to continue right now?
- are open objectives still actively demanding live continuation?
- does the short forecast still contain a strong near-handle that should not be falsely converted into a stop?

If yes, the answer stays `scene_close_only`.

## 4. Distinguish a session stop from an adventure end

If the table may stop here, the runtime still asks:

- is the adventure genuinely winding down,
- or is the session simply reaching a clean stop point while the adventure remains open?

That distinction becomes:

- `session_soft_close`
- or `adventure_close`

## 5. Keep aftermath minimal

Only after the closure state is known does the runtime choose the aftermath mode.
Even then, v191 adds only a bounded contract:

- mark fallout,
- optionally name one cost,
- optionally name one open thread,
- name a stop point,
- and refuse to open a fresh major front while closing.

## Rich mode versus simple mode

v191 keeps graceful degradation honest.

### Rich mode

When capability is good enough, the runtime can more cleanly distinguish:

- a scene that is only locally resolved,
- a session stop point,
- an actual adventure end,
- and which minimal aftermath shape is justified.

### Simple mode

Under weaker budget, the runtime falls back to a smaller rule:

- if the scene is not resolved, keep playing,
- if the scene is resolved but open material is still obviously live, close the scene only,
- if play may stop, prefer a soft session close,
- and reserve adventure close for the clearest cases only.

This is what `sessionClosureInferenceMode = simple` is for.
The system stays honest:

- less nuance,
- no fake campaign intelligence,
- but still a clean distinction between local closure and true ending.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries closure-oriented fields such as:

- `sessionClosureState`
- `sessionClosureReason`
- `sessionClosureDirective`
- `closureStep`
- `sceneClosureReady`
- `sessionClosureReady`
- `adventureClosureReady`
- `mustSeparateSceneAndSessionClosure`
- `mustSeparateSessionAndAdventureClosure`
- `aftermathMode`
- `aftermathShouldStayMinimal`
- `aftermathShouldNameCost`
- `aftermathShouldNameOpenThread`
- `aftermathShouldNameStopPoint`
- `allowNextHookTease`
- `doNotOpenFreshMajorFrontInClosure`
- `closureOverridesFreshPressure`

Operationally, this means:

- a resolved scene may now yield a fallout beat without pretending the session ends,
- a clean stop point may now be named without pretending the adventure is over,
- an adventure close may now authorize a small epilogue,
- and closing pressure may override the urge to inject one more fresh dramatic push.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now also reflects closure.
This allows the table-facing contract to encode cues such as:

- close the scene but keep play live,
- end on a clear stop point if the session stops here,
- keep aftermath minimal,
- do not collapse scene closure and session stop,
- do not collapse session stop and adventure end,
- do not open a fresh major front in closure.

This matters because the contract is the last hidden step before visible MJ delivery.

## Points explicitly modified by v191

This pass affects only:

- session-closure inference,
- minimal aftermath handoff,
- policy / contract exposure,
- medium-term regie memory summaries,
- the hidden prep prompt,
- digests,
- and the manifest.

## Points intentionally left intact

This pass deliberately does **not** rebalance:

- scene posture,
- transition discipline,
- posture continuity,
- intervention effect,
- uptake / closure,
- support shape,
- line arbitration,
- primary-line lifecycle,
- successor birth,
- successor stabilization,
- successor normalization,
- residual memory,
- or residual decay.

Those layers are treated as inputs only.

## Why this pass matters

Without v191, the regie can become asymmetrical:

- it knows how to open,
- it knows how to sustain rhythm,
- it knows how to keep the current line clean,
- but it does not yet know how to close at the right scale.

That causes familiar failure modes:

- turning every resolved scene into a fake session stop,
- turning a practical session stop into a fake total ending,
- failing to mark a clean stop point,
- or reopening fresh dramatic pressure instead of closing cleanly.

v191 fixes that with a small bounded layer.
The result is not a campaign planner.
It is a **cleaner macro-closure contract for hidden GM regie**.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_runtime_turn_flow_guide.md`
- `docs/jdr_gm_successor_residual_decay_terminal_dissipation_and_ordinary_memory_merge_guide.md`

because v191 is not a standalone subsystem.
It is a **small closure-and-aftermath layer** added on top of the existing hidden regie chain.
