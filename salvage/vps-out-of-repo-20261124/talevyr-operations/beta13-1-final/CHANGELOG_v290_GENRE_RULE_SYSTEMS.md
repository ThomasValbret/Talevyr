# CHANGELOG — v290 Genre Rule Systems & GM Doctrines

- Promoted three historical rules families into first-party reference systems:
  - `graphwrite_investigation`
  - `graphwrite_gothic`
  - `graphwrite_edge`
- Preserved `investigator_d100`, `gothic_hunger_d10`, and `edge_2d6` as unchanged compatibility packs.
- Upgraded the rule contract to `rule_system_contract_v2`.
- Added explicit genre GM doctrine fields for failure, information, conflict, resources, priorities and generation economy.
- Graphwrite Investigation now uses real percentile sheet values as D100 targets instead of crushing them into a small generic modifier.
- Graphwrite Gothic now builds a real d10 pool from attribute + skill.
- Added proper reference resource capacities: Investigation stability/luck, Gothic Hunger 1/5 and Humanity 7/10, Edge Fallout/Heat/Supply.
- Graphwrite Edge is now a structured-light reference system with freeform fallback and cyberpunk/scifi, dark-industrial/steampunk, and grim-medieval doctrine variants.
- Added doctrine cue card and compact genre doctrine frame to the existing GM prompt; zero extra model calls.
- Rewrote new reference prompt strips to respect the v286 narrative-first GM ruling boundary.
- Corrected a pre-existing missing import for `deterministic_outcome_policy` surfaced by focused historical-regression testing.
- Added 10 dedicated v290 tests and `qa/jdr_genre_rule_systems_probe.py`.
- Version bumped to 0.2.90.
