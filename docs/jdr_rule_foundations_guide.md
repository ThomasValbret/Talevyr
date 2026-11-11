# Graphwrite-RPG v287 — Rule Foundations

## Purpose

v287 deliberately fixes **two playable reference rule systems** before Graphwrite-RPG attempts a universal rule API. Both systems compile into the same session/runtime/canonical-state infrastructure, but they make different promises about how much structure is presented to the player.

The governing doctrine inherited from v286 is unchanged:

> Rules are structured support for the table. The GM remains the narrative adjudicator. A rules result is a proposal for the current beat until the GM ruling is accepted; the resulting consequences then become canonical.

## RuleSystemContract v1

`branch_demo/rule_systems.py` exposes `rule_system_contract_v1` with the following useful capabilities:

- `mode`: structured / freeform / compatibility/custom;
- `family` and `resolutionModel`;
- primary die and initiative doctrine;
- turn economy;
- whether an action catalog is first-class;
- whether freeform intent is primary or fallback;
- opposed-check capability;
- GM authority defaults;
- bounded situational modifiers;
- difficulty scale / outcome bands;
- action definitions: stat, skill, target policy, roll policy, costs;
- outcome bands.

Only the two v287 systems are marked `referenceSystem=true`. Historical rulesets are projected through a compatibility description; v287 does **not** pretend they were fully redesigned.

## Graphwrite Adventure

Structured reference system intended for dungeon/adventure/tactical play while preserving a freeform escape hatch.

### Core check

`d20 + one sheet-grounded proficiency/modifier + situational modifier` against a proposed DC.

Default difficulty scale:

- trivial: no meaningful check / DC 0;
- easy: 8;
- routine: 10;
- standard: 12;
- hard: 15;
- severe: 18;
- extreme: 22.

Reference resolution:

- natural 20: critical success;
- natural 1: mishap;
- total >= DC: success;
- total within 2 below DC: mixed success;
- otherwise: failure.

These bands are **not immutable GM law**. v286 ruling authority applies after the proposed check/outcome. The GM can waive an unnecessary check, adapt a difficulty/outcome under policy, or use `table_fiat` when the table deliberately wants stronger paper-GM authority.

### Action economy

The first-party contract, rather than a hidden generic table, defines costs. Examples:

- Move: 1 movement;
- Attack: 1 action;
- Maneuver/Sneak: 1 action + 1 movement;
- Search/Study/Parley/Recover: 1 action;
- Resist: 1 reaction;
- Freeform: 1 action as the structured escape hatch.

The action catalog includes Move, Attack, Defend, Maneuver, Assist, Interact, Observe, Search, Study, Sneak, Parley, Resist, Recover, Protect, Use power and Freeform.

### Sheet grounding

For each structured action the runtime computes a compact check hint from the character sheet. It exposes:

- stat / skill family;
- base modifier;
- exact modifier source when a matching skill exists;
- formula;
- proposed difficulty;
- target policy;
- action cost.

A situational modifier is intentionally kept separate so the fiction/MJ can add or remove it rather than baking circumstances into the character sheet.

## Graphwrite Freeform

Fiction-first reference system. It is not a menu-driven version of Adventure.

### Declaration

`freeform` is primary. `resist` exists as the explicit reaction primitive. Character skills remain available to the GM as interpretive/check support, but they are not projected into a mandatory action menu.

### Optional check

When the GM decides uncertainty deserves a roll:

`2d6 + one relevant sheet modifier`

- 10+: strong success;
- 7–9: mixed success;
- 6-: failure that changes the situation rather than merely stopping play.

Default initiative is optional and turn economy is loose. The default GM authority is `table_fiat`, matching the paper-RPG doctrine that a check can be waived or reframed when fiction already settles the question.

## GM situational authority

For reference-system rolls, the generated `ruleCheckProposal` carries base sheet modifier, current situational modifier, formula and difficulty. The same GM call that narrates the beat receives that proposal as **advisory** context.

v287 does not introduce a rules-arbiter model and adds no generation call. v286 remains the adjudication boundary.

## UI behavior

The structured action selector now receives rule-system-derived costs and check hints. A structured action can therefore display its sheet modifier/difficulty alongside action/movement/reaction costs. Freeform exposes only free declaration plus reaction support; it is not silently populated from every skill on the sheet.

## What v287 deliberately does not claim

- final mathematical balance of either system;
- a universal external-plugin RuleAdapter API;
- complete redesign of all historical rules packs;
- grid movement, range geometry, armor taxonomy or a full tactical combat simulator;
- automatic conversion of arbitrary commercial RPG rules;
- that rules replace GM judgment.

The next generalization should be extracted only after these two systems have been exercised in representative structured and freeform scenarios.
