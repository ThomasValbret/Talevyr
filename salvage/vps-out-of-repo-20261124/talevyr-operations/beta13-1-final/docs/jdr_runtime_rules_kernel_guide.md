# JDR runtime rules kernel guide

This document explains the new **runtime rules kernel** layer added after the first rules/profile passes.

Its job is simple:

- keep actor sheets expressive,
- keep ruleset families distinct,
- but prevent the live runtime from becoming brittle every time a new power, perk, resource, or subsystem appears.

In other words, the branch now separates:

1. **rich sheets**,
2. **rules profiles**,
3. **canonical runtime state**.

---

## 1. Why this layer exists

The branch already had:

- richer actor categories,
- several strong rules families,
- resource tracks,
- powers/perks/skills on sheets,
- and a live round / initiative runtime.

That was useful, but still risky.

Without a compiler layer, the runtime would gradually start depending on too many ruleset-specific details. That would make it fragile when introducing things such as:

- a speed boost,
- a hunger surge,
- a sanity shock,
- a temporary extra reaction,
- a survival penalty,
- or a future module that changes what a character can do for one scene.

The runtime rules kernel therefore exists to stop the live engine from needing to understand every sheet format directly.

---

## 2. The three layers

### A. Rich sheet
This is the expressive actor-facing structure.

It can contain:

- attributes / characteristics,
- perks,
- skills,
- powers,
- species / lineage,
- biography,
- private goals,
- equipment,
- custom resources,
- and future rules-specific fields.

### B. Rules profile
This is the family-level description of the ruleset.

It declares things such as:

- dice family,
- resolution model,
- support dice,
- initiative formula,
- sheet columns,
- resource tracks,
- progression style.

### C. Canonical runtime state
This is the stable live projection consumed by the engine.

The runtime now prefers a bounded state with fields such as:

- `initiative`
- `budgets`
- `tracks`
- `statuses`
- `modifiers`
- `availableActions`
- `declaredEffects`

This is the state the round/turn engine can depend on safely.

---

## 3. What gets compiled

For each actor, the compiler now builds a runtime projection from:

- actor identity,
- actor category,
- rules profile,
- current resources,
- current conditions,
- wounds,
- initiative bonus,
- declared runtime effects.

The result is stored in session state as:

- `runtimeRulesKernel`
- `actorRuntimeState`

So the session can keep both:

- the original expressive actor row,
- and the more stable runtime-facing projection.

---

## 4. Canonical budgets

The runtime kernel currently standardizes three basic budgets:

- `actions`
- `reactions`
- `movement`

This does **not** claim that every rules family truly works the same way.
It means the runtime keeps a stable internal language for:

- acting,
- reacting,
- moving,
- and modifying those capacities.

That is enough to absorb many later systems without rewriting the turn engine.

---

## 5. Canonical tracks

Resource tracks from the sheet are projected into canonical runtime tracks.

Examples:

- `health` stays `health`
- `sanity` becomes a runtime stress-like track
- `luck` remains a separate bounded track
- `survival` becomes supply/survival pressure
- `hunger` stays hunger
- `humanity` stays humanity

If an actor lacks a direct health resource, the compiler can still derive health from existing harm fields.

---

## 6. Optional rules modules

The runtime kernel also exposes **optional rules modules**.

These are not new full rulesets.
They are reusable pressure families such as:

- `mental_stability_module`
- `luck_module`
- `survival_module`
- `hunger_module`
- `humanity_module`
- `wounds_module`

This matters because a future ruleset should be able to reuse:

- sanity-like pressure,
- survival scarcity,
- hunger control,
- or luck,

without forcing a whole new runtime architecture.

---

## 7. Canonical effects

The runtime kernel also formalizes a small effect language.

Current effect kinds include:

- `modify_budget`
- `modify_track`
- `apply_status`
- `clear_status`
- `grant_action`
- `revoke_action`
- `modify_roll`
- `deal_harm`
- `heal_harm`

This is important because future additions such as:

- “increase speed”,
- “gain one extra reaction”,
- “lose sanity”,
- “cannot use social actions”,
- or “unlock dash this round”

can now be represented as canonical effects instead of hardcoding new runtime branches every time.

---

## 8. Why this is safer than direct runtime coupling

The runtime should not need to know:

- what a vampire discipline is,
- what a Call of Cthulhu occupation means,
- what a D20 feat really is,
- or what a future cybernetic module might imply in fiction.

What it needs to know is:

- which budgets change,
- which tracks change,
- which actions become legal or illegal,
- which statuses are applied,
- which rolls are modified.

That is the safety boundary introduced by the kernel.

---

## 9. What this pass does not claim

This pass does **not** claim that the engine already supports every possible tactical or dramatic edge case.

It does **not** claim:

- a full combat simulator,
- a finished equipment engine,
- exhaustive level progression,
- or a final action-economy model for every family.

What it does claim is narrower and more important:

- the runtime now has a stable canonical language,
- actor sheets can keep evolving above it,
- and new rules additions are less likely to break the live round engine.

---

## 10. Current storage points

In live session state, the main new fields are:

- `runtimeRulesKernel`
- `actorRuntimeState`

They are also exposed in:

- debug bundles,
- GM regie summaries,
- private actor views (for actor-local runtime inspection),
- hidden engine graph metadata.

---

## 11. Design rule going forward

The branch should keep following this rule:

- **sheets may become richer**,
- **rulesets may become more distinct**,
- **modules may be added**,
- but the live runtime should only consume the canonical compiled projection.

That is the main protection against runtime breakage when the rules layer deepens later.


## Runtime turn flow

The canonical kernel now feeds a separate `runtimeTurnState` layer. That live layer holds the active actor, current budgets, reaction window, and round cursor so initiative-to-action-to-reaction can evolve without coupling the engine directly to every ruleset detail. See `docs/jdr_runtime_turn_flow_guide.md`.
