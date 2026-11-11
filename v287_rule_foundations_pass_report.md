# Graphwrite-RPG v287 — Rule Foundations

## Executive verdict

v287 deliberately stops short of a universal RPG-rule framework. It audits the rule machinery already present in v286, fixes two first-party reference systems, and makes their contracts operational in the existing turn/runtime kernel.

The key product decision is that **rules remain subordinate to v286 narrative-first adjudication**. A rule system can determine available structured actions, resource/action costs, target legality, a sheet-grounded check proposal and a mechanical result band. The GM still decides whether the check was appropriate and may accept, adapt or waive it according to the active ruling policy. Only the accepted ruling/consequences become canonical.

Two systems are now the reference cases:

- **Graphwrite Adventure** — structured d20 adventure/dungeon/tactical reference;
- **Graphwrite Freeform** — fiction-first, optional-check 2d6 reference.

The established `d20_light`, `investigator_d100`, `gothic_hunger_d10`, `rapid_d6` and `edge_2d6` packs remain supported compatibility systems. v287 does not falsely claim they have all been migrated to the new reference contract.

## Audit of what already existed

Before v287, the project already contained substantial rule infrastructure:

- five real rule families/profiles (d20, d100, d10 pool, d6 and 2d6);
- `runtime_kernel.py` with canonical action/reaction/movement budgets, tracks, statuses, modifiers and action legality;
- sheet generation and rules profiles;
- action target policies and a live action selector;
- deterministic reference resolution branches in `engine.py`;
- opposed social checks;
- freeform declarations and optional/explicit rolls;
- v286 GM ruling authority (`adaptive`, `table_fiat`, `advisory_only`).

The gap was not “no rules”. The gap was that the rule semantics were scattered across profile data, a global action-cost table and engine branches, with no small contract that could prove both a structured and a fiction-first system.

## RuleSystemContract v1

`branch_demo/rule_systems.py` introduces `rule_system_contract_v1`.

A reference contract describes:

- play mode;
- rule family and resolution model;
- primary die;
- initiative doctrine;
- turn economy;
- presence/absence of a first-class action catalog;
- role of freeform intent;
- opposed-check support;
- default GM authority;
- bounded situational modifiers;
- difficulty scale/outcome bands;
- action definitions, costs and target policies;
- outcome bands.

This is intentionally **not** yet a public universal plugin API. It is an internal contract proven by two deliberately different systems.

## Graphwrite Adventure

### Intended use

Structured adventure, dungeon crawl, tactical scenes and future roguelike/porte-monstre-trésor profiles where frequent mechanical actions can be resolved cheaply while important beats remain narrated by the GM.

### Core check

`d20 + sheet-grounded modifier + bounded situational modifier` against a proposed difficulty.

Default difficulty ladder:

- trivial/no meaningful uncertainty: 0;
- easy: 8;
- routine: 10;
- standard: 12;
- hard: 15;
- severe: 18;
- extreme: 22.

Reference outcome:

- natural 20 → critical success;
- natural 1 → mishap;
- total >= DC → success;
- total within 2 below DC → mixed success;
- otherwise → failure.

This result remains a **rules proposal** until v286 GM adjudication accepts/adapts it.

### Structured action catalog

The first-party catalog now includes:

- Move;
- Attack;
- Defend;
- Maneuver;
- Assist;
- Interact;
- Observe;
- Search;
- Study;
- Sneak;
- Parley;
- Resist;
- Recover;
- Protect;
- Use power;
- Freeform fallback.

The action economy comes from the active rule contract rather than an unrelated global default. Representative costs are:

- Move: one movement;
- Attack: one action;
- Maneuver/Sneak: one action + one movement;
- Resist: one reaction;
- ordinary structured actions: one action.

### Character-sheet grounding

Each reference action gets a compact deterministic `checkHint`:

- action/stat/skill;
- base modifier;
- actual sheet source where found (for example `skill:Marksmanship`);
- formula;
- proposed difficulty;
- roll policy;
- semantic-outcome flag.

Situational modifiers remain separate. The GM can therefore account for high ground, darkness, preparation, surprise or fictional advantage without rewriting the sheet.

## Graphwrite Freeform

### Intended use

Paper-like narrative play, investigation, social scenes, horror/political play and any scene where declarations should not be reduced to a menu.

### Primitive

`freeform` is primary. The runtime exposes only:

- free declaration;
- `resist` when an explicit reaction is needed.

Skills remain available to the GM/check compiler but do not become a mandatory action list.

### Optional check

When the GM considers a roll useful:

`2d6 + one relevant sheet modifier`

- 10+ → strong success;
- 7–9 → mixed success;
- 6- → failure that changes the situation rather than merely halting play.

Initiative is optional, turn economy is loose, and the default GM authority is **`table_fiat`**. An explicit session setting can still override this to `adaptive` or `advisory_only`.

## GM authority and narrative-first integration

v287 does not add a rules-arbiter LLM.

For reference checks, the existing GM call now receives a compact advisory frame containing:

- action;
- base sheet modifier;
- situational modifier;
- formula;
- proposed difficulty;
- suggested result.

The prompt explicitly states that rules propose the current resolution. Once the GM ruling is accepted, the mechanical result/consequences become canonical and must not be cosmetically reset.

This preserves the table-RPG hierarchy:

`fiction → rules proposal → GM ruling/narration → canonical consequence`.

## Runtime/UI integration

The canonical runtime and turn state expose the active `ruleSystemContract` and `playRegime`.

Structured action rows derive:

- costs from the reference system;
- legal target policy;
- sheet/check hints.

The `/play` action selector can display the check hint and cost compactly. Ruleset selection labels also distinguish structured and freeform reference systems.

## Compatibility

Compatibility classification now recognizes:

- `graphwrite_adventure` as d20;
- `graphwrite_freeform` as 2d6.

Legacy rule profiles retain their existing resolution paths. They receive compatibility metadata but are not automatically promoted to `referenceSystem=true`.

## AI/generative cost

Rule compilation, sheet modifier selection, legality, costs and reference resolution are deterministic. v287 adds **zero provider/model calls**.

The structural probe explicitly reports:

- `extraRuleModelCalls = 0`;
- Adventure structured catalog present;
- Adventure attack/action, move/movement and resist/reaction costs;
- sheet-grounded modifier source;
- reference d20 outcome;
- Freeform action catalog disabled;
- Freeform free declaration primary;
- reference 2d6 mixed outcome;
- Freeform `table_fiat` default.

## QA

Final independent validations performed after the changes:

- v287 dedicated tests: **13/13 passed**;
- modern v277→v287 selection: **116/116 passed**;
- supported historical/privacy/security block: **103/103 passed**;
- probes v279→v287, including split v284 passes: **10/10 status `ok`**;
- `python -m compileall`: passed;
- `node --check branch_demo_static/play-assets/play.js`: passed;
- real uvicorn HTTP smoke: passed, five turns, resolved scene, save successful;
- OpenAPI identity: `Graphwrite-RPG 0.2.87`.

The updated monolithic release-gate wrapper reproduced the known harness limitation: the real HTTP smoke and the 103 historical tests completed, then the outer 180-second timeout occurred after the next fresh pytest process had started. This is reported as a harness/wrapper completion limitation, not as a green monolithic run. The same modern processes were executed independently and completed in 116/116.

## Delta from v286

Exact hash comparison against the delivered v286 archive, after cache cleanup:

- **8 files added**;
- **10 files modified**;
- **0 files deleted**.

Added:

- `branch_demo/rule_systems.py`;
- `branch_demo_content/rulesets/graphwrite_adventure.json`;
- `branch_demo_content/rulesets/graphwrite_freeform.json`;
- `tests/test_v287_rule_foundations.py`;
- `qa/jdr_rule_foundations_probe.py`;
- `docs/jdr_rule_foundations_guide.md`;
- `CHANGELOG_v287_RULE_FOUNDATIONS.md`;
- `v287_rule_foundations_pass_report.md`.

## Explicit non-claims / deferred work

v287 does **not** claim:

- final balance of Graphwrite Adventure or Freeform;
- a finished universal third-party `RuleAdapter` API;
- grid/range/armor-heavy tactical simulation;
- automatic porting of existing commercial RPG systems;
- that every legacy ruleset uses the new reference resolver;
- that structured play should replace narrative play;
- narrative-beat batching or automatic structured AI tactics (future passes);
- real-player fun/balance validation.

The next rule work should be driven by actual structured/freeform play corridors. Generalization should be extracted from observed common needs, not designed in advance as a universal ontology.
