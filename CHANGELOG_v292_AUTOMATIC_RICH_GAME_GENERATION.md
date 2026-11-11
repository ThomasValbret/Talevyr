# Changelog v292 — Automatic Rich Game Generation

Version : **Graphwrite-RPG 0.2.92**

## Added
- `branch_demo/launch_game_generation.py`.
- Minimal launch intent: game types, setting, conditional era, generation/library mode.
- Automatic world + rich campaign generation through existing World/Campaign Studio services.
- Scenario doctrines bound to the five reference rule systems.
- Party integration projection for generated scenarios.
- Explicit world blueprints for realistic, cyberpunk, steampunk, hard science and science fiction.
- v292 tests and deterministic generation probe.

## Changed
- New `/play` UI defaults to automatic rich generation.
- Game choices and provider/LLM configuration are visually and conceptually separated.
- Library selections are optional in automatic mode.
- `npc_and_cast` waits for `scenario_plan`.
- Provider scenario enrichment now modifies the live prepared scenario and appears in generation-plan summaries.
- Backend remains backward compatible: clients that omit `scenarioMode` keep the historical library/affinity behavior.

## Validation
- v292: 8 passed.
- v277–v292: 166 passed.
- historical supported gate: 102 passed, 1 deselected.
- real HTTP smoke: OK on Graphwrite-RPG 0.2.92.
