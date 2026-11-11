# v285 — Deterministic Outcomes & AI Economy

Product version: **Graphwrite-RPG 0.2.85**.

- Added `branch_demo/deterministic_outcomes.py` and a profile-adaptive GM-enrichment policy.
- Economy now skips redundant GM generation for fully resolved non-semantic mechanical outcomes while preserving generation for freeform, search/investigation/interrogation and semantic/social work.
- Balanced uses local exposition for routine mechanical outcomes but keeps semantic actions and major outcomes generative.
- Rich keeps GM generation on every resolution.
- Existing deterministic physical/social exposition is reused; the internal local bridge is never emitted as a duplicate public GM paragraph.
- Added deterministic public reaction exposition so Economy can resolve reactions without provider silence.
- Added per-incident canonical injury recording. Failed reactions to an explicit `attack` can retain the known `sourceActorId` as `causedByActorId`; non-attack/unknown-cause paths remain unattributed.
- Generation-cost runtime upgraded additively to `generation_cost_runtime_v2`, preserving prior usage and adding `avoidedCalls` / `avoidedTokenCeiling`.
- Live regie displays provider calls avoided and the configured output ceiling not requested, with no claim about actual billing or exact token savings.
- Added `qa/jdr_deterministic_outcome_economy_probe.py` and v285 tests.
- No additional LLM inference/extraction/critic call introduced.
