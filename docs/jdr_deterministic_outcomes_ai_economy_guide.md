# Graphwrite-RPG v285 — deterministic outcomes and AI economy

## Purpose

v285 reduces provider use **after the game kernel already knows enough to resolve and expose an outcome**. It does not make the rules engine pretend to know semantic content that only a GM/model can invent or select.

The boundary is:

```text
mechanical result known + local public exposition complete
    -> provider enrichment is optional

meaning itself still missing
    -> provider remains required
```

This is a narration-routing optimization. It does not change the roll, progress, threat, harm, inventory or canonical consequence already computed by the runtime.

## Existing behavior reused

The engine already contained deterministic layers that were previously followed by a GM generation in many paths:

- `TurnResolution` and rule-family outcome bands;
- progress/threat changes;
- harm and item effects;
- `_physical_resolution_translation()` + `_physical_world_exposition_text()`;
- social opposed resolution + `_social_world_exposition_text()`;
- canonical consequences and temporal facts;
- generation-cost profiles introduced in v282.

v285 does not replace those systems. It stops paying for a second narration when they already contain the useful public outcome.

## Policy

`branch_demo/deterministic_outcomes.py` owns the routing policy.

Default `mode=profile_adaptive` maps to:

| generation profile | effective mode | provider behavior |
|---|---|---|
| `economy` | `prefer_local` | local for complete mechanics; provider retained where meaning is missing |
| `balanced` | `selective` | local for routine mechanics; provider for semantic actions and major outcomes |
| `rich` | `gm_always` | provider on every GM resolution |
| `custom` | `selective` unless explicitly overridden | conservative default |

Explicit escape hatches remain:

- `prefer_local`
- `selective`
- `gm_always`

The policy affects only enrichment after resolution, never the mechanical outcome.

## Semantic actions are not treated as cheap mechanics

The default semantic set is:

```text
search
investigate
interrogate
parley
```

Freeform also remains generative by default.

A successful `search` can mechanically establish `success`, but the rule result alone does not say **which clue was found**. Likewise an opposed social success does not necessarily contain all dialogue/content needed for a satisfying exchange.

Therefore Economy deliberately keeps provider generation for these paths. This avoids saving calls by flattening the game.

## Balanced major-outcome rule

Balanced retains GM enrichment for:

```text
critical success
strong success
failure
mishap
```

Routine `success` / `mixed success` on non-semantic actions can use local exposition.

This is intentionally a value tradeoff rather than a hard technical requirement. The policy remains configurable.

## Internal deterministic bridge versus public exposition

When a provider call is skipped, `_produce_gm_response()` returns a compact `local_resolution_bridge()` used for continuity/internal state.

That bridge is **not appended as a second public GM paragraph**.

The player instead receives the existing deterministic exposition generated after state mutation. This prevents the old duplication:

```text
GM generated paragraph
+ deterministic world exposition saying much the same thing
```

## Reactions

Reactions previously lacked a complete local public exposition. v285 adds a bounded deterministic reaction sentence based only on:

- known trigger;
- known source actor, if present;
- resolved outcome band.

It deliberately does not invent:

- a motive;
- a new NPC intention;
- a hidden world fact;
- an attacker where none is known.

Economy can therefore skip the GM provider on an ordinary reaction without producing silence.

## Deterministic causal injury incidents

v284-2 can learn from repeated hostile injuries only when canonical history identifies a real hostile cause. v285 connects one existing path where this information is actually known: a reaction window opened with:

```text
trigger = attack
sourceActorId = <identified actor>
```

If the reactor suffers harm on failure/mishap, the canonical incident carries:

```text
incidentId
causedByActorId
causeType = hostile_actor
severity / harmDelta
```

For an ordinary action failure, or a reaction to another trigger, the incident remains causally conservative:

```text
causedByActorId = ""
causeType = hazard
```

v285 does **not** infer that the target of a failed attack counterattacked, because the current rules path does not establish that fact.

## Generation-cost accounting v2

`generationCostRuntime` is migrated additively from v1 to v2.

Existing counters are preserved. New live counters are:

```text
avoidedCalls
avoidedTokenCeiling
```

`avoidedTokenCeiling` means:

> the configured output-token ceiling of a provider call that Graphwrite-RPG intentionally did not request.

It does **not** mean:

- actual saved tokens;
- actual input-token reduction;
- money saved;
- provider cache behavior;
- billing data.

This distinction is surfaced in the UI and probe output.

## Regie/UI

The launch profile descriptions now explain outcome routing rather than only raw call ceilings.

The live generation-cost card exposes:

- actual provider calls recorded;
- requested output-token ceilings;
- avoided calls;
- avoided output ceiling;
- canonicalization mode.

GM regie also reports the effective deterministic-outcome mode and generation-cost profile.

## Probe

Run:

```bash
python qa/jdr_deterministic_outcome_economy_probe.py
```

The synthetic fixture exercises four resolutions:

```text
resist success
sneak mixed success
search success
force failure
```

Expected provider-use pattern:

```text
economy  : 1 provider / 3 avoided
balanced : 2 provider / 2 avoided
rich     : 4 provider / 0 avoided
```

It also executes a real failed reaction to an identified attack and verifies:

- zero provider call for that Economy reaction;
- local public exposition exists;
- canonical harm incident names the actual source actor;
- `causeType=hostile_actor`.

The probe is structural. It is **not** a human-preference or model-quality claim.

## Non-goals

v285 does not:

- replace semantic GM work with templates;
- invent attack targets/damage not already supported by the rules path;
- infer hidden causes;
- estimate actual provider billing;
- remove the Rich fully-generative mode;
- remove same-call canonical proposals from v282;
- add any new inference/critic/extraction model call.

## Truth contract

The v285 optimization can be summarized as:

> If Graphwrite-RPG already knows what mechanically happened and already has an adequate public local exposition, generation is enrichment and may be skipped according to profile. If the missing information is semantic, generation remains part of the game rather than being sacrificed for a lower call count.
