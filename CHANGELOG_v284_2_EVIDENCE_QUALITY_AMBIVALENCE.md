# Changelog — v284-2 Evidence Quality, Causal Episodes & Ambivalence

Product version: **Graphwrite-RPG 0.2.84.2**.

## Added

- `branch_demo/development_evidence.py` deterministic structured-evidence synthesizer.
- Identified hostile-injury episode synthesis for aversion candidates/consolidation.
- Costly-support episode synthesis for `internalized_debt`.
- `ambivalence` durable adaptation for oscillating directional relationships.
- `episodeKey` support on trusted explicit development signals.
- Evidence-quality diagnostics (`episodeCount`, causal specificity, cost/severity score, direction switches).
- 10 dedicated v284-2 tests.
- `qa/jdr_evolution_evidence_quality_probe.py`.
- Release-gate stage for v284-2.
- `docs/jdr_evolution_evidence_quality_guide.md`.

## Changed

- `characterEvolutionRuntime` version → `character_evolution_depth_v2`.
- Evolution truth label now explicitly includes structured evidence quality.
- Relationship consolidation distinguishes central ambivalence from directional loyalty/aversion.
- Trusted fulfilled `high`/`extreme` cost commitments shift beneficiary trust by +2 instead of +1.
- Commitment and injury canonical payloads normalize causal/cost metadata used by v284-2.
- Same-call GM proposal sources are excluded from durable structured evidence synthesis and from the high-cost trust bonus.
- Explicit development-signal repetition deduplicates shared `episodeKey` records.

## Preserved

- v283 temporary/current adaptation layer.
- v284-1 forming/consolidated/challenged/retired lifecycle.
- Explicit trusted major/transformative development signals.
- Original `privateObjective` provenance.
- Role-scoped belief/privacy boundaries.
- v279 one-call behavioral economy.
- v282 generation-cost controls.
- Zero additional model calls for character evolution.

## Non-goals

- No trait inference from generic failures.
- No psychological diagnosis.
- No sentiment/embedding classifier.
- No extra LLM judge/critic.
- No retroactive reconstruction of missing causal metadata in older saves.
