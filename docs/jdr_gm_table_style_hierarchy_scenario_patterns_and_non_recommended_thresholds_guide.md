# JDR — Table style hierarchy, scenario-linked compiled patterns, and honest non-recommended thresholds

## Goal

This pass reinforces **tenue de route**.

The game stays the same, but the hidden GM regie now distinguishes more explicitly:

- the **campaign-level table style**,
- the **actual style of the current scene**,
- the **scenario structure** that is really in play,
- and the point where a mode becomes **costly** or **non-recommended** under the current runtime budget.

The purpose is not to create several games.
The purpose is to let the runtime stay honest about what it can sustain while still supporting a paper-first table.

## What belongs to the game, and what does not

### Game layer

The game layer still contains:

- free declaration,
- visible dice on the player side,
- the same rules kernel,
- the same player-facing GM role,
- the same general scenario priorities.

### Regie layer

The regie layer now decides more clearly:

- how much intervention the scene really needs,
- whether the campaign tone and the scene posture are aligned,
- which compiled support pattern best matches the scene,
- whether a requested level of social or front density is still realistic.

### Compiled-pattern layer

Compiled patterns remain **support structures**.
They are not alternate rules and not alternate games.
They help the hidden GM keep the scene playable when open improvisational regie would become too expensive.

### Graceful-degradation layer

Graceful degradation remains a runtime honesty layer.
It says how orchestration should simplify.
It does not change the declarative game logic.

## New main surfaces

### `gmPrepRuntime.tableStyleHierarchy`

This surface distinguishes:

- `campaignStyleMode`
- `sceneStyleMode`
- `styleDrift`
- style axes such as autonomy, discussion tolerance, appetite for action, inquiry appetite, social-pressure appetite, and pace preference.

The important point is that the campaign style stays the **baseline grammar**, while the scene style can locally shift when the scene needs a different posture.

Example:

- campaign style may remain `intrigue_web`,
- but a current scene may temporarily behave more like `player_breathing_room` or `clarification`.

This does **not** mean the campaign changed genre.
It only means the hidden GM should not push the wrong posture into the current scene.

### `gmPrepRuntime.scenarioStructureProfile`

This surface makes the current scenario shape more explicit.

The runtime now reasons in terms such as:

- `entry`
- `pressure`
- `clarification`
- `light_inquiry`
- `pivot`
- `survival`
- `conflict`
- `player_breathing_room`

This is important because a compiled pattern should not be chosen only because the machine is weak or strong.
It should also be chosen because it matches the **real shape of the scene**.

### `gmPrepRuntime.compiledPatternPolicy`

This policy now carries explicit scenario linkage.

It still answers:

- which patterns are compatible with the runtime budget,
- which one is preferred,
- whether compiled-first support is safer.

But it now also answers:

- which scenario structure is dominant,
- which patterns are linked to that structure,
- which campaign style baseline is currently active.

This keeps compiled support anchored in scenario logic rather than only in capability triage.

### `gmPrepRuntime.nonRecommendedModeThresholds`

This is the new honesty surface.

It does not hard-ban a mode.
It states whether the current configuration is:

- `recommended`
- `costly`
- `non_recommended`

The judgment depends on a combination of:

- runtime capability,
- table style,
- current scenario structure,
- front density,
- social density,
- and sometimes the mismatch between campaign style and scene style.

Typical examples:

- dense political intrigue under low runtime budget,
- fine multi-front social scenes under fragile runtime conditions,
- strongly ambiguous inquiry scenes under compression.

The design intent is simple:
**say the truth before overpromising.**

## How the system decides

The hidden GM decision order is now easier to explain.

### 1. Reuse campaign and table memory first

The runtime first reuses:

- campaign style mode,
- table autonomy history,
- recent scene history,
- already-known capability calibration.

This avoids rebuilding posture from scratch every beat.

### 2. Infer current scene posture

The runtime then asks:

- is the scene currently fast or breathed,
- are players productively carrying the exchange,
- is inquiry, pressure, conflict, or breathing room dominant,
- is the scene drifting away from the campaign baseline.

### 3. Identify the live scenario structure

Only then does it choose the dominant structure.

This prevents a bad shortcut where the system would treat every demanding social scene as generic pressure, or every paused exchange as dead air.

### 4. Choose a compatible compiled support pattern

The runtime picks a compiled support pattern that is both:

- compatible with the machine budget,
- and faithful to the current scenario structure.

This is the point where the system decides, for example, whether to prefer a clarification pattern, a pressure pattern, a light inquiry pattern, or a breathing-room posture.

### 5. State whether the mode is still honestly recommended

Finally, the runtime determines whether the active mode is:

- still safe,
- still playable but costly,
- or no longer honestly recommended.

The answer affects regie posture, not the formal rules.

## Pipeline effect

The hidden GM pipeline now includes explicit work on:

- style hierarchy,
- scenario structure,
- non-recommended thresholds.

These steps are integrated into `collect -> compact -> table output`, so the visible MJ answer can remain compact while backstage calibration becomes more truthful.

## MJ reinforcement added in this pass

This pass also adds a small transverse MJ improvement:

- a `style_shift` cue card.

Its role is modest but useful.
It reminds the hidden GM that a scene may need a local shift of posture without implying a different game.

Typical use:

- keep the campaign tone,
- but let the current scene breathe,
- or tighten it,
- without over-injecting useless dramatic pressure.

## Why this matters

Without this layer, the runtime can make two symmetrical mistakes:

- force a campaign-wide posture into a scene that needs something else,
- or pretend that a costly mode is still fully supported under weak runtime conditions.

This pass reduces both mistakes.

## Reading rule

This pass should be read together with:

- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`

because it is mainly a pass about **decision quality inside hidden regie**, not about changing visible game rules.
