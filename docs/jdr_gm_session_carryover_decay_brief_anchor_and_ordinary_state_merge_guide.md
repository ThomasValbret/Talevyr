# JDR — GM session carryover decay, brief explicit anchor, and ordinary-state merge guide

## Goal

v193 imposed a hard inter-session rule:

- either **no carryover**,
- or **one explicit anchor only**.

That solved diffuse continuity, but it left the next weakness exposed:

**once play has actually resumed, the carryover anchor should not keep lingering as a special contract longer than needed.**

v194 adds the missing terminal discipline:

- keep the anchor explicit **briefly** if the restart still needs it,
- then merge it into the **ordinary current state**,
- then clear it entirely as a special carryover contract.

This is not a campaign journal.
It is a **small deterministic decay layer** for the explicit inter-session anchor.

## What the pass does not do

v194 does **not**:

- create a campaign planner,
- create a session ledger,
- reopen v191 session closure,
- reopen v192 restart logic,
- or weaken the v193 either-or rule.

The anchor rule stays the same:

- either nothing,
- or one explicit anchor.

v194 only decides **how that explicitness ends cleanly after restart**.

## Where v194 sits in the chain

The hidden macro chain now reads:

**session closure → session restart → session carryover gate → session carryover decay**

That order matters.

The runtime should first decide:

- whether a real session stop happened,
- whether restart needs a direct resume or a light recap,
- whether any between-session anchor exists at all,

and **only then** decide:

- whether the anchor still needs to remain explicit now,
- whether it can become ordinary current state,
- or whether it should already disappear as a special contract.

## The new surface: `gmPrepRuntime.sessionCarryoverDecay`

This is the v194 core surface.
It does not replace `sessionCarryoverGate`.
It reads the **post-restart afterlife** of the explicit carryover anchor.

Current fields include:

- `sessionCarryoverDecayInferenceMode`
- `sessionCarryoverDecayState`
- `sessionCarryoverDecayReason`
- `sessionCarryoverDecayDirective`
- `carryoverDecaySolution`
- `keepCarryoverAnchorExplicitly`
- `mergeCarryoverIntoOrdinaryState`
- `clearExplicitCarryoverContract`
- `fullyDissipateCarryoverAnchor`
- `doNotLetCarryoverLinger`
- `doNotKeepReannouncingCarryover`
- `carryoverNowOrdinary`

## States

Current bounded states are:

- `none`
- `keep_explicit_anchor`
- `merge_into_ordinary_state`
- `fully_dissipated`
- `fresh_scene_reset`

### `none`

There is no explicit carryover anchor to decay.

Typical cases:

- no carryover was selected in v193,
- or the scene does not currently rely on a special inter-session anchor.

### `keep_explicit_anchor`

The restart still needs one brief explicit anchor.

Typical case:

- first beat after resume,
- anchor is clear,
- and the runtime wants to reopen from that anchor **once** before demoting it.

### `merge_into_ordinary_state`

The explicit carryover anchor has already done its job.
It should now be treated as the **ordinary current motor** rather than a special restart contract.

Typical case:

- the same anchor is still present on the next beat,
- and current objective / resume handle / next handle already match that anchor.

### `fully_dissipated`

The anchor should no longer appear as a special carryover contract at all.
Its explicitness has already been consumed.

Typical case:

- the same anchor was already merged on the previous beat,
- so naming it again as carryover would just create lingering pseudo-status.

### `fresh_scene_reset`

A true fresh start or scene break clears any explicit carryover contract.

## Deterministic progression

v194 is intentionally deterministic.

The intended progression is small:

1. **first resumed beat** → `keep_explicit_anchor`
2. **same anchor still present on the next beat** → `merge_into_ordinary_state`
3. **same anchor still hanging around after merge** → `fully_dissipated`

This is the core anti-linger rule.

## How the system decides

## 1. Reuse v191–v193 first

v194 reuses existing macro outputs:

- `sessionClosureDiscipline`
- `sessionRestartContract`
- `sessionCarryoverGate`
- current open objectives
- current short forecast
- recent regie memory

It does **not** create another large tracker.

## 2. Confirm there is a real explicit anchor

If there is no selected carryover anchor, the state is simply `none`.

## 3. Compare with the previous anchor snapshot

The runtime checks whether the same anchor is already present in recent regie memory.

This is what lets v194 distinguish:

- first explicit mention,
- already-used anchor,
- already-merged anchor.

## 4. Check whether the current ordinary state already matches the anchor

The runtime then asks whether the anchor is already reflected in:

- the dominant objective,
- the restart handle,
- or the first forecast handle.

If yes, the anchor has probably already finished its special job.

## 5. Choose one deterministic decay step

Only then does it choose:

- keep explicit briefly,
- merge into ordinary state,
- or fully dissipate.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries carryover-decay cues such as:

- `sessionCarryoverDecayState`
- `keepCarryoverAnchorExplicitly`
- `mergeCarryoverIntoOrdinaryState`
- `clearExplicitCarryoverContract`
- `fullyDissipateCarryoverAnchor`
- `doNotLetCarryoverLinger`
- `doNotKeepReannouncingCarryover`
- `carryoverNowOrdinary`

This matters because the carryover gate is still allowed to say:

- *there is one anchor*,

while v194 can now add:

- *but it no longer needs to be spoken as a special carryover contract.*

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now distinguishes:

- when the anchor must still be named explicitly,
- when it should be treated as ordinary current state,
- and when it should no longer be reannounced at all.

This is what fields and cues such as these are for:

- `treat_the_old_carryover_anchor_as_ordinary_current_state_now`
- `stop_renaming_the_old_carryover_anchor_as_special`
- `drop_the_explicit_carryover_contract_once_it_has_done_its_job`
- `let_the_explicit_carryover_anchor_linger_past_the_restart_reanchor`
- `keep_reannouncing_an_old_carryover_anchor_after_it_has_merged`

## Graceful degradation

Under weaker budget, v194 stays honest.

It falls back to a smaller deterministic rule:

- if the anchor has just opened play, keep it explicit **once**,
- if it has already opened play, merge or clear it,
- do not let it float as a fuzzy inter-session status.

## Why this pass matters

Without v194, the system can become clumsy in a new macro way:

- keep naming the same carryover anchor too long,
- keep treating a resumed objective as if it were still a special restart contract,
- or let the carryover layer survive after it has already served its only useful purpose.

v194 fixes that with a small bounded layer.

The result is not a campaign-memory expansion.
It is a **clean end to the explicit carryover contract once the restart is already underway**.

## Points affected in this pass

Touched directly:

- `branch_demo/engine.py`
  - new `sessionCarryoverDecay` surface
  - propagation into `interventionPolicy`
  - propagation into `mjOutputContract`
  - pipeline / compact / tableOutput / digest integration
- `branch_demo/generation_manifest.py`
- prompt kit rules and hidden prep prompt
- dedicated v194 tests

## Points intentionally not rebalanced

Untouched in their decision logic:

- posture
- continuity
- effect persistence
- uptake / closure
- support shape
- line arbitration
- primary lifecycle
- successor birth / stabilization / normalization
- successor residual memory / residual decay
- session closure
- session restart
- session carryover gate

v194 only consumes them.
It does not reopen them.
