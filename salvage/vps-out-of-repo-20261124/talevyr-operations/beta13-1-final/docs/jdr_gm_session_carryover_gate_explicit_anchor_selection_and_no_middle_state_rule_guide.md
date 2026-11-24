# JDR — GM session carryover gate, explicit anchor selection, and no-middle-state rule

## Goal

v192 taught hidden GM regie how to reopen a session after a `session_soft_close` without replaying the whole previous session.

v193 adds the next missing distinction:

**between sessions, the regie should keep either no carryover at all, or one explicit anchor only.**

The practical goal is to avoid the soft but harmful middle state where the game acts as if there were:

- a vague ongoing continuity,
- a half-remembered active front,
- several semi-alive objectives,
- or a mushy campaign journal standing in for an actual playable restart.

v193 therefore answers questions such as:

- should the new session inherit any explicit carryover at all?
- if yes, what is the single motor that should be named?
- is that motor best expressed as an objective, a front, or just one restart handle?
- when should the system prefer **no carryover** over a blurry multi-thread reminder?

## What this pass does not do

v193 does **not**:

- create a campaign planner,
- create an episode tracker,
- create a running journal of unresolved fronts,
- reopen the session-closure logic of v191,
- or replace the restart contract of v192.

It adds a **small between-session gate**.

## Where v193 sits in the chain

The hidden chain now includes:

**session closure discipline → session restart contract → session carryover gate**

This order matters.

The runtime should first decide:

- whether the previous beat was merely a scene close, a soft session stop, or an adventure close,
- how the next session should restart,
- and only then whether anything should be explicitly carried across the boundary.

## The new surface: `gmPrepRuntime.sessionCarryoverGate`

This is the v193 core surface.

It keeps the between-session decision deliberately hard-edged.

Current bounded states are:

- `no_carryover`
- `carryover_anchor`
- `fresh_start_after_adventure_close`
- `fresh_scene_reset`

The main invariant is simple:

**no diffuse middle state.**

## Meaning of each state

### `no_carryover`

No explicit between-session anchor should be named.

This is the correct choice when:

- more than one motor still competes,
- no single objective/front/handle stands out,
- or explicit carryover would become a fuzzy mini-journal.

### `carryover_anchor`

One explicit anchor is legitimate and useful.

This anchor must stay unique and compact.

It can be expressed through:

- `carryoverAnchorKind = objective`
- `carryoverAnchorKind = front`
- `carryoverAnchorKind = handle`

with at most one linked `carryoverNextHandle`.

### `fresh_start_after_adventure_close`

A closed adventure should not be reopened through a fake session anchor.

This is not “no carryover because we forgot”.
It is **no carryover because the previous arc is actually closed**.

### `fresh_scene_reset`

A scene break without a real between-session stop does not itself justify a session carryover layer.

## Explicit anchor selection

v193 keeps anchor selection deterministic.

The runtime prefers a single carryover anchor only when one motor clearly dominates.

Current deterministic priority is:

1. one dominant objective,
2. otherwise one clear active front,
3. otherwise one lone restart handle,
4. otherwise no carryover.

This means the runtime does **not** try to preserve every live thread.
It preserves at most one explicit motor.

## Why no-middle-state matters

Without v193, the hidden regie can produce a false kind of continuity:

- not enough structure to truly continue from,
- but too much residual reference to feel like a fresh restart.

That creates a muddy reopening where the table hears:

- several objectives at once,
- one half-named front plus one half-named handle,
- or a vague sense that “something is still active” without a real playable anchor.

v193 explicitly prefers:

- **nothing**,
- over **diffuse carryover**.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now carries carryover-oriented cues such as:

- `sessionCarryoverState`
- `carryoverAnchorKind`
- `carryoverAnchorLabel`
- `carryoverNextHandle`
- `noMiddleStateRule`
- `doNotKeepDiffuseCarryover`
- `doNotNameMultipleCarryoverMotors`
- `carryoverAnchorMustBeUnique`

Operationally this means the table-facing contract can now encode rules such as:

- keep either no carryover or one explicit anchor,
- if an anchor exists, name only that one motor,
- tie the restart to one next handle only,
- leave the restart unanchored rather than inventing diffuse continuity,
- do not spread the reopening across multiple fronts or objectives.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now also exposes the carryover gate so the GM policy layer can remain consistent with the restart contract.

This does **not** mean v193 creates a new action family.
It means the existing reopening policy now knows whether:

- it should reuse one explicit carryover anchor,
- or explicitly avoid implying any carryover at all.

## Relation to v191 and v192

### Relation to v191

v191 decides whether the previous session actually closed softly, closed the adventure, or only closed a scene.

### Relation to v192

v192 decides how to reopen:

- direct resume,
- very light recap,
- or fresh start after adventure close.

### Relation to v193

v193 then decides:

- what, if anything, survives explicitly across that boundary.

So the logic is:

- **closure** decides the kind of ending,
- **restart** decides the kind of reopening,
- **carryover** decides whether one explicit motor should persist between them.

## Design limits respected

This pass intentionally does **not** reopen the following already-stabilized balances:

- scene posture,
- continuity / hysteresis,
- intervention effect,
- uptake,
- support shape,
- line arbitration,
- primary-line lifecycle,
- successor birth / stabilization / normalization,
- successor residual memory / decay,
- session closure,
- session restart.

It only consumes their outputs where relevant.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_session_closure_ending_criteria_and_aftermath_handoff_contract_guide.md`
- `docs/jdr_gm_session_restart_minimal_resume_and_light_recap_contract_guide.md`
- `docs/jdr_gm_regie_medium_term_memory_and_continuation_pipeline_guide.md`

because v193 is a **small carryover gate** layered on top of the already-existing macro closure/restart chain.
