# Graphwrite-RPG v286 — Narrative-First Adjudication & Generative Economy

Product version: **Graphwrite-RPG 0.2.86**.

## Intent

v286 corrects the doctrinal overreach introduced by the v285 deterministic-outcome optimization. Graphwrite-RPG is a tabletop role-playing game runtime: narration and GM adjudication are the normal interface between fiction, rules and canon. Deterministic rules remain valuable as suggestions, consistency checks and fallback material, but they do not replace the GM merely because a mechanical result is already calculable.

## Changes

- Added `branch_demo/narrative_adjudication.py`.
- Default behavior is `narrative_first` adjudication with a single GM narrative beat.
- Rules results are passed to the same GM call as an adjudication suggestion.
- The same GM response may return hidden `<gm_ruling>` metadata; metadata is stripped before public narration.
- `adaptive` authority may change a current result within configured bounds and must provide a reason.
- Optional `table_fiat` authority may modify the current ruling more broadly or explicitly waive a roll that should not have applied; the decision is logged and cannot rewrite already committed canon.
- `advisory_only` keeps the mechanical result locked while preserving GM narration.
- Structured opposed-social results remain mechanically locked until their downstream dependency is refactored safely.
- The action and reaction pipelines apply a valid GM ruling before committing the beat's consequences.
- Adapted rulings produce a canonical `gm_ruling` event with suggested/final values and reason.
- Invalid/out-of-policy ruling metadata falls back to the rules suggestion and deterministic continuity rather than silently committing an inconsistent model response.
- Direct GM pipeline remains one provider call. `rules_arbiter → narrator → GM` survives only as `layered_legacy` for explicit A/B/regression use.
- Deterministic physical/social/transition/proactive prose is no longer emitted as a second public narrative voice after a successful narrative-first GM beat.
- Economy profile now reserves one live provider-call slot for the GM resolved beat; non-GM auxiliary calls cannot consume it.
- Economy remains concise by reducing preparation, retries, auxiliary calls and output ceilings — not by deleting the GM narration.
- Setup UI now exposes GM ruling authority: Adaptative, Table libre, or Règles strictes.
- Regie surfaces adjudication mode and adapted/total GM rulings.
- v285 deterministic-local behavior remains explicitly available through `adjudicationMode=deterministic_local_legacy` and remains covered by its regression probe.

## QA

- supported historical gate: **103 passed**;
- v277–v286 modern selected block: **103 passed** after the final v286 additions;
- v286 dedicated tests: **10 passed**;
- v279–v286 probes: all `ok`;
- real HTTP smoke: `Graphwrite-RPG 0.2.86`, five turns, resolved scene, save successful;
- JS syntax and Python compile checks: green.

No real-model narrative-quality claim is made by these scripted probes.
