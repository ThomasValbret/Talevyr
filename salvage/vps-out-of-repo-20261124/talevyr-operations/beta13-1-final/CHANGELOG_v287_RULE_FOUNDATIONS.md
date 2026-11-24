# CHANGELOG — v287 Rule Foundations

## Added

- `branch_demo/rule_systems.py` and `rule_system_contract_v1`.
- First-party `Graphwrite Adventure` structured d20 ruleset.
- First-party `Graphwrite Freeform` fiction-first 2d6 ruleset.
- Reference-system action costs, target policies, difficulty scales and GM authority defaults.
- Sheet-grounded action/check hints in runtime turn state.
- `qa/jdr_rule_foundations_probe.py`.
- v287 release-gate tests/probe.

## Changed

- Reference action economy now comes from the active rule contract instead of the legacy global action table.
- GM prompts receive compact advisory sheet/situation/formula/difficulty information for reference checks.
- Session default GM ruling authority is inherited from the active reference rule system unless explicitly overridden.
- Compatibility classification recognizes the new d20 and 2d6 reference-system IDs.
- `/play` ruleset labels distinguish structured and freeform reference systems and structured action options can display check hints.
- Product/API version: `0.2.87`.

## Preserved

- v286 narrative-first GM authority.
- Free declaration as an escape hatch in structured play and as the primary primitive in Freeform.
- Historical rule packs and their existing resolution paths.
- No additional LLM/provider call for rule compilation or resolution.
