# JDR — GM primary-line lifecycle, spend, retirement, and successor-line gate guide

## Goal

v184 made hidden GM regie better at deciding **which recent line is primary now** and which older or secondary line should stay in the background.

v185 adds the next missing distinction:

**once a line is primary, the regie should know whether that line is still alive, merely being carried by the table, already spent, or retired enough that a successor line may legitimately take over.**

The practical goal is to answer questions such as:

- why is the current primary line still the one to keep, even if the GM no longer needs to push it visibly?
- why is a line already being carried by the table but not yet fully spent?
- why is a line now spent and ready to retire?
- why should a successor line wait?
- why is a line retired because the scene overtook it or because the scene actually broke?

## What the pass does not do

v185 does **not**:

- create a scheduler of scene threads,
- build a ticket system of open and closed issues,
- simulate hidden player attention over long horizons,
- or replace posture / effect / uptake / support shape / line arbitration.

It adds a **small lifecycle discipline for the current primary line**.

## Where v185 sits in the chain

The hidden chain now reads:

**calibration → posture → intervention policy → MJ output contract**

then temporally:

**scene transition → posture continuity → light hysteresis → intervention effect state**

then operationally:

**table uptake → closure / release → support shape → recent-line arbitration**

then, only after that:

**primary-line lifecycle → keep / carry / retire / successor gate**

This order matters.
The runtime should first know:

- whether a line still exists,
- whether it is primary,
- whether the table is carrying it,
- whether it is overtaken,
- and whether a re-entry is legitimate.

Only then should it ask whether that primary line is still alive, already spent, or ready to yield to a successor.

## The new surface: `gmPrepRuntime.interventionLineLifecycle`

This is the v185 core surface.
It does not replace `interventionLineArbitration`.
It reads the **bounded lifecycle state of the current primary line**.

Current fields include:

- `lifecycleInferenceMode`
- `currentPrimaryLine`
- `primaryLineSpendState`
- `primaryLineLifecycleReason`
- `primaryLineLifecycleDirective`
- `keepPrimaryLineUntilSpent`
- `retirePrimaryLine`
- `allowSuccessorLine`
- `doNotDragSpentLine`
- `successorLineMustWait`

The important point is not the field count.
The important point is that v185 separates two questions that v184 still left partly fused:

1. **which line is primary now?**
2. **what is the lifecycle state of that primary line?**

## Spend states

Current bounded spend states are:

- `none`
- `live`
- `carried`
- `spent`
- `retired_overtaken`
- `retired_by_scene_break`

### `none`

There is no current primary line meaningful enough to manage.

### `live`

The primary line is still alive enough to remain the line of the beat.
It may still need support, or at least still deserves to hold space.

### `carried`

The table is carrying the line.
The GM should not open a successor line too early just because visible support is no longer needed.

### `spent`

The primary line has been paid enough by table uptake or clean release.
The regie should not drag it forward just because it was primary one beat ago.
A successor line may now become legitimate.

### `retired_overtaken`

The scene moved past the line.
The line is not merely spent; it has been overtaken or contradicted.

### `retired_by_scene_break`

A real scene break retires the primary line more cleanly.
This is different from soft continuity or local drift.

## Distinguish carried from spent

This is the main design rule of v185.

A line can be **carried** without being **spent**.

Examples:

- players have started driving the clarification themselves, but the beat is still resolving around it,
- a handoff is clearly alive and now table-led, but the line should not yet be treated as finished,
- a pressure line is still being metabolized by the table even though the GM does not need to stack more pressure.

By contrast, a line becomes **spent** when:

- the table has already paid it enough,
- closure is likely or ready to release,
- or the line no longer deserves to keep blocking a successor.

## How the system decides

## 1. Reuse the existing recent-line picture first

v185 obeys the memory-economy rule.
It first reuses:

- `interventionEffectState`
- `interventionUptakeState`
- `interventionSupportShape`
- `interventionLineArbitration`
- medium-term regie memory

It does **not** create another tracker of scene obligations.

## 2. Confirm which line is primary

v184 still decides:

- which line is primary,
- which lines are background,
- and which lines are dormant.

v185 starts from that answer rather than recomputing it.

## 3. Ask whether the primary line still lives, is carried, or is spent

Once the primary line is known, the runtime decides whether it is:

- still alive enough to keep,
- being carried by the table,
- already spent,
- retired because overtaken,
- or retired because the scene really broke.

This becomes `primaryLineSpendState`.

## 4. Derive a bounded successor-line gate

Only then does the runtime decide whether:

- the current line must still be kept,
- the line should now retire,
- or a successor line may legitimately open.

This yields cues such as:

- `keepPrimaryLineUntilSpent`
- `retirePrimaryLine`
- `allowSuccessorLine`
- `doNotDragSpentLine`
- `successorLineMustWait`

## Rich mode versus simple mode

v185 keeps graceful degradation honest.

### Rich mode

When capability is good enough, the runtime can more clearly distinguish:

- alive vs table-carried,
- table-carried vs truly spent,
- retirement by overtaking vs retirement by scene break.

### Simple mode

Under weaker budget, the runtime falls back to a smaller rule:

- if the current primary line is still visibly alive, keep it,
- if the table clearly spent it, retire it,
- if the scene clearly broke or overtook it, drop it,
- only then allow a successor line.

This is what `lifecycleInferenceMode = simple` is for.

The system stays honest:

- less nuance,
- no fake strategic foresight,
- but still cleaner line retirement.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries lifecycle-oriented fields such as:

- `primaryLineSpendState`
- `primaryLineLifecycleReason`
- `primaryLineLifecycleDirective`
- `keepPrimaryLineUntilSpent`
- `retirePrimaryLine`
- `allowSuccessorLine`
- `doNotDragSpentLine`
- `successorLineMustWait`

Operationally, this means:

- a line may remain primary even when the GM is mostly silent, because the table is still spending it,
- a spent line should not be dragged through another beat by inertia,
- and a successor line should not open while the current primary line still deserves to hold the beat.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects the lifecycle gate too.
This allows the table-facing contract to encode cues such as:

- keep the current primary line until it is really spent,
- retire a spent primary line cleanly,
- do not drag a spent line forward,
- do not open a successor line before the current one is spent,
- allow succession only once that spend becomes legible.

This matters because the contract is the last hidden step before visible MJ delivery.

## Regie memory reuse

v185 reuses the existing medium-term regie memory rather than introducing another store.
The next beat can therefore remember compactly:

- which line was primary,
- whether it was still live or merely carried,
- whether it became spent,
- whether it retired by overtaking or by scene break,
- and whether a successor line may now open.

This stays aligned with the main rule:

**reuse state, do not recreate logic from scratch.**

## Why this pass matters

Without v185, the regie may now choose the correct primary line yet still fail at its retirement timing.
That creates different failure modes from pre-v184 confusion:

- dragging a line that the table has already spent,
- switching too early to a successor line,
- mistaking “GM no longer needs to push” for “line is fully spent”,
- or keeping a once-primary line alive just because it was important one beat ago.

v185 fixes that with a small bounded layer.
The result is not a more abstract game.
It is a **cleaner spend-and-succession discipline for hidden GM regie**.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_scene_posture_contract_and_intervention_policy_guide.md`
- `docs/jdr_gm_intervention_uptake_closure_and_release_discipline_guide.md`
- `docs/jdr_gm_targeted_reentry_support_shape_and_non_mixing_guard_guide.md`
- `docs/jdr_gm_line_arbitration_primary_line_selection_and_dormant_line_guard_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`

because v185 is not a standalone subsystem.
It is a **small lifecycle layer** added on top of the existing hidden regie chain.
