# Passe v286 — Narrative-First Adjudication & Generative Economy

## Verdict

v286 corrects the most important doctrinal weakness of v285. Graphwrite-RPG no longer treats a mechanically resolvable outcome as sufficient reason to remove the GM from the normal play loop. The default path now preserves **one GM narrative call per resolved beat**, while the economy comes from eliminating auxiliary orchestration and duplicate public exposition.

This is a behavioral correction, not a rewrite. Existing deterministic outcomes, canonical consequences, temporal memory, durable provider effects and command authority remain intact.

## Baseline audit

The v285 path was inspected before modification. The main observations were:

1. the engine often produced a deterministic resolution;
2. `_produce_gm_response` was called before all beat consequences were finalized;
3. deterministic physical/social exposition could then be appended after GM prose;
4. the v285 economy policy could skip the GM entirely for routine mechanical outcomes;
5. the direct behavioral pipeline already avoided the older rules-arbiter/narrator chain unless `layered_legacy` was explicitly selected.

The useful part of v285 was therefore **not** “replace narration with deterministic prose”; it was the proof that the engine can distinguish semantic generation from already-known mechanics and can account for calls deliberately not made.

## Implementation

### Narrative adjudication module

A new `branch_demo/narrative_adjudication.py` provides:

- normalized narrative adjudication policy;
- GM ruling authority modes;
- compact same-call ruling instruction;
- hidden `<gm_ruling>` parsing;
- validation against the current rules suggestion;
- runtime ruling counters and provenance.

### Ruling-before-canon

Action and reaction flow now follows:

```text
rules suggestion
→ GM narration/ruling
→ validate ruling
→ final TurnResolution
→ apply harm/items/progress/threat
→ append canonical consequences
```

A valid adaptation is stored as canonical `gm_ruling` provenance containing suggested and final values and the GM reason.

### One public narrative voice

After a successful provider-backed narrative-first beat, deterministic physical/social exposition, transition frames and proactive-world beat text are not emitted as additional public GM narration. Their structured state and memory contributions remain available.

### Authority modes

- `adaptive`: bounded deviation, logged and reasoned;
- `table_fiat`: stronger traditional GM authority over the current beat, including `waive` for a roll that should not have applied;
- `advisory_only`: rules result locked, GM still narrates.

`table_fiat` cannot rewrite already committed history. Structured opposed-social resolution is still locked until its downstream result dependencies are safely refactored.

### Generative economy

The economy profile now preserves a GM narrative floor:

- maximum live calls/turn: 2;
- one call reserved for the GM resolved beat;
- non-GM auxiliary calls cannot consume that final slot;
- GM output ceiling remains concise;
- retries remain constrained;
- expensive pre-game enrichment remains disabled in Economy.

Thus “Economy” means **less orchestration and shorter output**, not “no narrator”.

### Legacy preservation

The v285 behavior survives explicitly as:

```text
behaviorPolicy.adjudicationMode = deterministic_local_legacy
```

Its old probe now opts into that mode, so the optimization remains measurable and reversible without masquerading as the v286 default.

## Quantified routing result

The synthetic v286 probe shows:

```text
default narrative-first direct pipeline: 1 GM provider call
explicit layered legacy pipeline:          3 provider calls
```

It also verifies:

- ruling metadata is absent from public prose;
- one bounded adaptation changes the final resolution before canon;
- Economy reserves the last slot for the GM;
- optional `table_fiat` can waive a current roll;
- one provider-backed GM narration is present in the integration path;
- no deterministic physical/social/transition/proactive paragraph is emitted as a second public narrative voice;
- canonical `gm_ruling` provenance records the final adaptation.

This is a routing/structure measurement, not a claim that the scripted prose is fun or that one specific real LLM is a good GM.

## Cost truth

v286 deliberately makes more GM calls than the local-outcome default introduced by v285 in some routine cases. That is intentional. For a role-playing game, removing the central narration to maximize a counter is the wrong optimization objective.

The intended economy is instead:

```text
NO mandatory rules-arbiter LLM
NO mandatory narrator-intermediate LLM
NO duplicate deterministic public narration
NO unnecessary clarification/reformulation calls
YES one GM narrative beat
YES AI-PC call when an AI-PC actually acts
```

No fake currency saving is claimed.

## QA

Final validations performed:

- supported historical block: 103/103;
- v277–v286 selected modern block: 103/103;
- v286 dedicated tests: 10/10;
- identity + v286 targeted block: 14/14 before the final added UI test, followed by v286 10/10 after it;
- v279 behavioral economy probe: `ok`;
- v280 longitudinal behavior probe: `ok`;
- v281 temporal memory probe: `ok`;
- v282 consequence/cost probe: `ok`;
- v283 character-development probe: `ok`;
- v284-1 depth probe: `ok`;
- v284-2 evidence-quality probe: `ok`;
- v285 deterministic-outcome probe: `ok` in explicit legacy mode;
- v286 narrative-first probe: `ok`;
- Python compileall: green;
- JS syntax check: green;
- real uvicorn/HTTP smoke: Graphwrite-RPG 0.2.86, 5 turns, scene resolved, save successful.

## Remaining limitations

1. The probes validate routing and state semantics, not real-model narrative quality or human fun.
2. Opposed-social mechanical resolution is still locked for adaptation because downstream structures consume the exact band.
3. `table_fiat` applies to the current uncommitted beat; retrospective retcon remains an explicit canonical operation, not a hidden model privilege.
4. Economy still relies on provider quality: a single weak GM call can be worse than a richer pipeline. v286 preserves the ability to A/B the legacy layered pipeline rather than claiming universal superiority.
5. The project-wide full pytest collection still depends on the legacy LangGraph dependency situation documented by the original audit; v286 does not redefine that historical limitation.

## Conclusion

The engine's responsibilities are now clearer:

- rules suggest;
- state/canon constrain;
- the GM adjudicates and narrates;
- transaction/persistence layers guarantee integrity;
- deterministic prose is a fallback, not the game's normal voice.

This makes generative economy compatible with the actual product identity: a tabletop RPG rather than a deterministic rules engine with optional text decoration.
