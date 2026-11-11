# JDR — GM line arbitration, primary-line selection, and dormant-line guard guide

## Goal

v183 made hidden GM regie better at answering:

- why a re-entry is or is not legitimate,
- what single minimal support shape is allowed now,
- and why mixed gestures should be refused.

v184 adds the next missing distinction:

**when several recent lines still exist in memory, the regie should know which one is the current primary line, which ones must stay in the background, and which dormant lines must not be revived.**

The practical goal is to answer questions such as:

- why does the regie still support this recent line rather than an older one?
- why should an older clarification remain in the background now that a newer handoff is the real line?
- why is an under-carried line not automatically the priority line anymore?
- why should a dormant or overtaken line not come back just because it was never perfectly closed?

## What the pass does not do

v184 does **not**:

- create a planner of open GM issues,
- create a narrative ticketing system,
- simulate hidden player intentions in depth,
- or replace posture / effect / uptake / support shape with a new subsystem.

It adds a **small arbitration layer between recent lines**.

## Where v184 sits in the chain

The hidden chain now reads:

**calibration → posture → intervention policy → MJ output contract**

then temporally:

**scene transition → posture continuity → intervention effect → uptake / closure → support shape**

then, only if multiple recent traces still matter:

**line arbitration → one primary line → secondary lines deferred → dormant-line guard**

This order matters.
The runtime should not choose a primary line before it already knows:

- whether a recent line still exists at all,
- whether that line is active, taken up, overtaken, or spent,
- and which support shape is actually legitimate.

## The new surface: `gmPrepRuntime.interventionLineArbitration`

This is the v184 core surface.
It does not replace `interventionSupportShape`.
It reads the **small competitive picture between recent lines**.

Current fields include:

- `arbitrationInferenceMode`
- `lineArbitrationReason`
- `lineArbitrationDirective`
- `primaryRecentLine`
- `secondaryLines`
- `singleSupportedLine`
- `supportPrimaryLineOnly`
- `deferSecondaryLine`
- `doNotReviveBackgroundLine`
- `dormantLineGuard`
- `secondaryLineWouldBeExcessive`
- `noLineMeritsReentry`

The important point is not the field count.
The important point is that v184 keeps four cases separate:

1. a recent line that is still the **primary** line,
2. a recent line that survives only as a **background** line,
3. a line that should stay **dormant**,
4. and a line that is already **overtaken** and should stop competing.

## Primary line versus secondary line

This is the main design rule of v184.

Examples:

- a newer handoff can become the primary line while an older clarification remains only background,
- a line can be weakly carried yet still stay secondary if the scene has clearly moved to a newer line,
- a line can be unresolved in a local sense and still not deserve renewed priority,
- a line can be primary even if an older line never received a perfectly clean release.

So v184 refuses to equate:

- not perfectly closed,
- and still deserving primary support now.

## Recent-line statuses

The runtime uses a small bounded status picture for the current recent line:

- `primary_reentry`
- `primary_hold`
- `primary_carried`
- `background`
- `dormant`
- `overtaken`
- `none`

### `primary_reentry`

The current recent line is still the one line worth supporting now.
A visible re-entry can still be legitimate, but only on that line.

### `primary_hold`

The line remains primary, but the right move is often still to let it breathe rather than reopen another line.

### `primary_carried`

The line remains the dominant line, but the table is already carrying it well enough that extra visible support would likely be noise.

### `background`

A line is still remembered, but it should no longer compete for the next visible GM move.

### `dormant`

A line may still exist in memory, yet the runtime should actively resist reviving it.
Typical causes:

- a scene-window shift,
- a newer primary line,
- or a line that belongs to a previous local scene logic.

### `overtaken`

The line is not merely weak.
It has been surpassed enough that it should stop competing.

### `none`

No recent line deserves support now.
This is not failure.
It is an explicit statement that the regie should not invent a re-entry.

## How the system decides

## 1. Reuse existing recent regie state first

v184 keeps the memory-economy rule.
It first reuses existing recent surfaces:

- `sceneTransitionDiscipline`
- `scenePostureContinuity`
- `interventionEffectState`
- `interventionUptakeState`
- `interventionSupportShape`
- medium-term regie memory

It does **not** create a new independent ledger.

## 2. Read the current recent line first

The runtime first determines whether the current recent line is:

- absent,
- overtaken,
- carried,
- held,
- or still a real re-entry candidate.

This becomes the compact `primaryRecentLine` candidate.

## 3. Compare against previous line memory

The runtime then reuses the previous line picture from medium-term regie memory.
If a previous line exists and it is not the same recent line, the runtime decides whether it should become:

- a background line,
- a dormant line,
- or simply drop out of the compact picture.

## 4. Decide whether only one line should stay supported

Only then does the runtime decide whether the current moment requires:

- one supported primary line,
- backgrounding of older lines,
- a dormant-line guard,
- or the explicit statement that no line merits re-entry now.

This becomes fields such as:

- `supportPrimaryLineOnly`
- `deferSecondaryLine`
- `doNotReviveBackgroundLine`
- `secondaryLineWouldBeExcessive`
- `noLineMeritsReentry`

## 5. Thread that single-line discipline into policy and contract

The runtime then exports the arbitration picture into:

- `interventionPolicy`
- `mjOutputContract`
- pipeline compact and table-output surfaces
- medium-term regie memory
- `/gm-regie` digests

So the visible MJ layer can inherit instructions such as:

- support one primary line only,
- leave secondary lines in the background,
- do not revive dormant lines,
- do not split a re-entry between competing recent lines.

## Dormant-line guard

This is the second design rule of v184.

A line should not come back just because it was once important.
Typical cases:

- an old clarification from the same scene is no longer the real line,
- a line belongs to a previous scene window,
- a line was overtaken by newer table motion,
- a line is only unresolved on paper, not alive in current play.

That is what fields such as:

- `doNotReviveBackgroundLine`
- `dormantLineGuard`
- `secondaryLineWouldBeExcessive`

are for.

## Rich mode versus simple mode

v184 keeps graceful degradation honest.

### Rich mode

When capability is high enough, the runtime can more clearly distinguish:

- primary line versus background line,
- background versus dormant,
- and “under-carried” versus “still primary”.

### Simple mode

Under weaker budget, the runtime falls back to a smaller rule:

- at most one recent line can stay primary,
- older lines do not compete unless obviously still central,
- and no dormant line should be revived for free.

This is what `arbitrationInferenceMode = simple` is for.
The system stays honest:

- less nuance,
- no fake planner intelligence,
- but still no parasite resurrection of older lines.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries line-arbitration fields such as:

- `lineArbitrationReason`
- `lineArbitrationDirective`
- `primaryRecentLine`
- `secondaryLines`
- `supportPrimaryLineOnly`
- `deferSecondaryLine`
- `doNotReviveBackgroundLine`
- `secondaryLineWouldBeExcessive`
- `noLineMeritsReentry`

Operationally this means:

- a re-entry can remain legitimate, but only for one line,
- an older line can remain remembered without competing,
- and a dormant line can be explicitly refused.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects line arbitration too.
This allows the table-facing contract to encode cues such as:

- support one primary line only,
- leave secondary lines in the background,
- do not revive a dormant background line,
- do not split one visible move across multiple recent lines.

This matters because the contract is the last hidden step before visible MJ delivery.

## Regie memory reuse

v184 reuses the existing medium-term regie memory rather than introducing another store.
The next beat can therefore remember compactly:

- what the last primary line was,
- which lines were backgrounded,
- whether a dormant-line guard was active,
- and whether no line merited re-entry.

This stays aligned with the main rule:

**reuse state, do not recreate logic from scratch.**

## Why this pass matters

Without v184, the regie can still make a clean-looking but misplaced move:

- reanchor the wrong line,
- reopen an old clarification after a newer handoff became central,
- let a secondary line contaminate the current beat,
- or revive a dormant line simply because it was never perfectly closed.

v184 fixes that with a small bounded layer.
The result is not a heavier game.
It is a **cleaner primary-line discipline for hidden GM regie**.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_posture_continuity_hysteresis_and_scene_transition_discipline_guide.md`
- `docs/jdr_gm_intervention_effect_persistence_active_nudge_and_decay_discipline_guide.md`
- `docs/jdr_gm_intervention_uptake_closure_and_release_discipline_guide.md`
- `docs/jdr_gm_targeted_reentry_support_shape_and_non_mixing_guard_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`

because v184 is not a standalone subsystem.
It is a **small line-arbitration layer** added on top of the existing hidden regie chain.
