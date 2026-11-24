# Changelog — v284-1 Depth of Evolution

Product version: **Graphwrite-RPG 0.2.84.1**.

## Added

- `branch_demo/character_evolution.py`
  - conservative evolution policy;
  - durable adaptation candidates;
  - repeated-evidence consolidation;
  - explicitly-major-event consolidation;
  - directional relationship-history consolidation;
  - challenged/retired adaptation lifecycle;
  - explicit goal revision without mutating `privateObjective`;
  - role-scoped development evidence;
  - compact prompt projection.
- Trusted canonical `developmentSignals` metadata on consequence events.
- `characterEvolutionPolicy` accepted at session creation.
- Own-actor `view.characterEvolution` projection.
- 13 v284-1 tests.
- `qa/jdr_depth_of_evolution_probe.py`.
- Release-gate stage for v284-1.

## Changed

- `characterDevelopmentRuntime` upgraded to v2 and can respect an explicitly abandoned/replaced baseline goal.
- AI-PC/NPC development prompt can include up to three durable, revisable adaptations in the same existing generation call.
- Session metadata records the character-evolution runtime version.
- Global `characterEvolutionRuntime` is treated as player-view sensitive state.

## Safety / truth boundary

- Ordinary temporary conditions do not automatically become durable traits.
- Goal abandonment is never inferred from inactivity/non-pursuit.
- A single event promotes durable development only when trusted canonical metadata explicitly marks it major/transformative and durable.
- Same-call GM consequence proposals have `developmentSignals` stripped before auto-commit.
- Private development evidence only affects actors who could observe the canonical event.

## Compatibility

- v277–v284-1 selected modern contracts: green.
- current historical v245–v276/security/privacy gate: green.
- v279–v284-1 probes: green.
- full repository pytest still cannot collect four legacy LangGraph tests in this environment because `langchain_core` is unavailable; this is the same environment limitation documented by the prior audit/passes.

## Exact delta from v283

- 6 files added.
- 9 files modified.
- 0 files removed.
- A test-written timestamp change in `user_court_pair.json` was explicitly reverted before packaging.
