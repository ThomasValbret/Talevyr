# JDR — GM posture continuity, light hysteresis, and scene-transition discipline guide

## Goal

v179 made hidden GM calibration operational:

**calibration → scene posture → intervention policy → MJ output contract**

v180 does not add a second engine.
It adds a **small temporal discipline** so that this chain does not become nervous from beat to beat.

The purpose is simple:

- keep the current posture when the scene is still truly the same scene,
- allow bounded softening or hardening when the local situation evolves,
- avoid repeating the same clarification or pressure too quickly,
- distinguish a local tonal shift from a real structural pivot,
- and let a real scene break justify a cleaner partial reset.

This is a **continuity pass**, not a planner pass.

## What the pass does not do

v180 does **not**:

- create a heavy state machine,
- simulate scene phases autonomously,
- replace scenario structure,
- add a rigid cooldown system,
- or change the visible game.

The game still remains:

- declarative,
- paper-first,
- dice-visible on the player side,
- and organized around a unified MJ façade.

## The four temporal surfaces

### 1. Instantaneous posture: `gmPrepRuntime.scenePosture`

This remains the v179 surface.
It still answers:

- *How should the regie stand in this scene right now?*

Examples:

- `hold`
- `observe`
- `compress`
- `clarify`
- `pressure`
- `escalate`
- `release`
- `handoff_to_players`

This posture is **instantaneous**.
By itself, it does not say whether the same posture should be kept from the previous beat.

### 2. Scene-transition discipline: `gmPrepRuntime.sceneTransitionDiscipline`

This is the first new v180 surface.
It answers:

- *Are we really still inside the same scene logic, or did something meaningful change?*

The current bounded transition kinds are:

- `continue_same_scene`
- `soft_shift`
- `structural_pivot`
- `scene_break`
- `handoff_continuation`

These do **not** describe the whole fiction.
They only qualify how much the regie is allowed to reconsider its hidden stance.

#### Meaning of each transition kind

##### `continue_same_scene`

The scene is still functionally the same scene.
The hidden regie should prefer continuity and resist local overreaction.

##### `soft_shift`

Something changed locally:

- local tone,
- density,
- actor emphasis,
- pressure texture,
- or posture family.

But the system still judges that this is not a full scene break.
A posture update may happen, but it should stay bounded.

##### `structural_pivot`

The dominant scenario structure changed enough to justify a more meaningful reassessment.
This is stronger than a local tone shift, but still not the same as discarding all continuity.

##### `scene_break`

A true scene transition occurred.
The current implementation mostly detects this through scene-number advancement and related continuity clues.
A partial reset becomes legitimate here.

##### `handoff_continuation`

The scene is still alive because players are productively carrying it.
The regie should preserve breathing room instead of fabricating a new push.

### 3. Posture continuity: `gmPrepRuntime.scenePostureContinuity`

This is the second new v180 surface.
It answers:

- *Relative to the recent regie state, what kind of temporal evolution is happening?*

The current bounded continuity states are:

- `maintained`
- `softening`
- `hardening`
- `released`
- `replaced`
- `reinitialized`

#### Meaning of each continuity state

##### `maintained`

The same posture line is still good enough.
This is the default when the scene is still substantially the same.

##### `softening`

The posture family remains compatible, but the intensity goes down.
Typical example:

- from stronger pressure toward a lighter pressure or more breathing room.

##### `hardening`

The posture family remains compatible, but the intensity goes up.
Typical example:

- from mild pressure to stronger pressure,
- or from breathing room toward renewed pressure.

##### `released`

The regie explicitly lets the scene breathe more than before.
This is useful when the table is now carrying the scene productively.

##### `replaced`

A different posture is selected without a full reset.
This is stronger than softening/hardening, but weaker than reinitialization.

##### `reinitialized`

A real scene break justifies a cleaner partial reset of posture continuity.
This should remain rarer.

### 4. Jitter-risk control: `gmPrepRuntime.postureJitterRisk`

This is the small transverse safety surface.
It does not command the system.
It warns when posture changes are at risk of becoming:

- nervous,
- redundant,
- or locally reactive without enough scene-level reason.

Typical cues include:

- do not zigzag on a micro-variation,
- a recent intervention is probably still active,
- a real scene break does justify cleaner reassessment.

## Light hysteresis: what it means here

“Hysteresis” in this pass means one practical thing:

**the regie should not immediately flip visible behavior because of a tiny local variation when recent memory still says the previous line is active.**

This is implemented in a deliberately light way.
The runtime reuses:

- recent posture,
- recent intervention policy,
- recent scene type,
- recent dominant structure,
- and recent scene numbering / continuity clues.

It then exposes a small set of guards instead of creating a heavy cooldown manager.

## The repeat guard

The main light-hysteresis surface is `repeatGuard`.

Current values:

- `allow`
- `avoid_repeat_clarify`
- `avoid_repeat_pressure`
- `avoid_repeat_compaction`
- `preserve_handoff`

### Why this matters

A scene can become annoying if the hidden regie:

- asks for the same clarification again,
- stacks pressure before the previous pressure has landed,
- reframes the same line twice in a row,
- or interrupts a productive player-led handoff.

The repeat guard keeps this logic small and inspectable.

## How the system decides

## 1. Reuse recent regie memory first

v180 follows the memory-economy rule.
It first reuses the existing medium-term regie state instead of inventing a new temporal subsystem.

The main sources are:

- `gmRegieMemory.scenePosture`
- `gmRegieMemory.interventionPolicy`
- `gmRegieMemory.scenarioStructureProfile`
- `gmPrepRuntime.scenePosture`
- `gmPrepRuntime.interventionPolicy`
- `gmPrepRuntime.scenarioStructureProfile`
- current scene numbering from world memory

## 2. Qualify the transition before changing posture logic

The runtime first asks whether the scene is:

- still the same scene,
- softly shifted,
- structurally pivoting,
- actually broken,
- or still in a player-led handoff continuation.

This comes **before** deciding whether posture continuity should be maintained or changed.

That order matters.
Without it, posture would recalculate too locally.

## 3. Compare current posture against recent posture

Once transition kind is known, the runtime compares:

- previous posture family,
- previous posture intensity,
- current posture family,
- current posture intensity.

This yields:

- maintained,
- softened,
- hardened,
- released,
- replaced,
- or reinitialized continuity.

## 4. Detect whether a recent intervention is still active

The runtime then checks whether the previous visible line is probably still landing.

Examples:

- a clarification just happened,
- a pressure push just happened,
- a compaction/reframing just happened,
- or a player handoff is still functionally active.

This is where the repeat guard is decided.

## 5. Propagate temporal stability into intervention policy

`gmPrepRuntime.interventionPolicy` now includes temporal stability fields such as:

- `transitionKind`
- `continuityState`
- `repeatGuard`
- `recentInterventionStillActive`
- `maintainCurrentLine`
- `continuityDirective`

This changes real hidden behavior.
For example:

- a repeated clarification line can collapse back to silence,
- a pressure push can be withheld if the previous push is still active,
- a handoff can be preserved instead of being disturbed,
- a real scene break can allow cleaner reassessment.

## 6. Propagate temporal stability into the MJ output contract

`gmPrepRuntime.mjOutputContract` no longer reflects posture alone.
It also reflects temporal stability through fields such as:

- `transitionKind`
- `continuityState`
- `repeatGuard`
- `stabilityDirective`
- `recentInterventionStillActive`

This helps the visible MJ output stay coherent across beats.

Examples:

- `do_not_reclarify_yet`
- `do_not_stack_pressure_yet`
- `preserve_handoff`
- `accompany_pivot`
- `accompany_scene_break`
- `tighten_without_zigzag`

## Maintaining, changing, releasing, or resetting posture

### Maintain

The posture should be maintained when:

- the scene is still effectively the same scene,
- no real structural pivot occurred,
- and no stronger reason justifies visible change.

### Soften

The posture may soften when:

- the same posture family still applies,
- but the scene now needs less pressure or less intervention.

### Harden

The posture may harden when:

- the same general line still applies,
- but pressure or framing genuinely needs to increase.

### Release

The posture may be released when:

- the table is productively carrying the scene,
- a breathing scene should remain breathable,
- or a previous push no longer needs to be reinforced.

### Replace

The posture may be replaced when:

- the local logic truly changed,
- but not enough to justify a full reset.

### Reinitialize

The posture should only be reinitialized when:

- a true scene break occurs,
- or the structure changed enough to warrant a cleaner reset.

## Relation to graceful degradation

v180 does not change the graceful-degradation rule:

- simplify orchestration honestly,
- prefer safer compiled support when needed,
- and do not promise rich regie under weak conditions.

What v180 adds is temporal honesty inside that degraded behavior.

Under weaker budget, the runtime should now be able to say more cleanly:

- stay with the same simple line,
- do not add another clarification yet,
- do not fake a richer pivot than the runtime can really support,
- preserve a player-led continuation when that is the cheapest and truest option.

## Regie memory reuse

v180 reuses the existing medium-term regie memory instead of adding another memory subsystem.

`gmRegieMemory` now retains compact summaries of:

- scene posture,
- scene transition discipline,
- scene posture continuity,
- intervention policy,
- MJ output contract,
- over-intervention risk,
- posture jitter risk.

This keeps temporal continuity explainable without increasing system sprawl.

## Why this pass matters

v179 already allowed the runtime to explain:

- why it intervenes or not,
- under which posture,
- and what visible MJ form follows from that.

v180 adds the missing temporal discipline:

- why the same posture is kept,
- why the same nudge is not repeated,
- why a local shift does not force a nervous visible change,
- and why a real scene break does justify a cleaner reassessment.

That makes the regie steadier without making it heavier.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_gm_table_style_hierarchy_scenario_patterns_and_non_recommended_thresholds_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`

because v180 is fundamentally a pass about making the existing hidden regie **more stable over time**, not about replacing the game, the world generator, or the scenario engine.
