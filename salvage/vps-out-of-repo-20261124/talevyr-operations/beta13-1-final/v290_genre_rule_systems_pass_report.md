# v290 — Genre Rule Systems & GM Doctrines — pass report

## Objective

Promote mature existing rule families into a small set of solid genre references, while making the **GM management doctrine** different by genre rather than merely changing dice.

## Existing material audited

The pass reused rather than duplicated:

- `investigator_d100`: percentile characteristics/skills, Sanity/Luck, D100 resolver, investigation-specific GM cues;
- `gothic_hunger_d10`: d10-pool sheet, Hunger/Willpower/Humanity, gothic NPC and scene cues;
- `edge_2d6`: 2d6 strong/mixed/failure bands and consequence-forward guidance;
- historical rules-family micro-cues such as “do not hide the whole clue behind one roll” and “victories should often keep a stain”;
- v286 narrative-first GM ruling;
- v287 rule-system contract;
- v288 structured playtest fixes;
- v289 tactical cooperation.

The audit showed that the main missing element was **connection and authority**: the old profiles contained genre-specific ideas, but were still marked compatibility-only and did not expose a coherent first-party GM doctrine.

## Implemented systems

### Graphwrite Investigation

- family: D100 roll-under;
- freeform primary;
- table-fiat GM authority by default;
- target comes from the actual generated percentile skill/characteristic;
- failure never makes the entire investigation disappear;
- information doctrine distinguishes clue access from certainty, corroboration, interpretation, exposure and cost;
- explicit stability and luck capacity.

### Graphwrite Gothic

- family: d10 success pool;
- freeform/social primary;
- table-fiat GM authority;
- pool = attribute + skill, bounded;
- Hunger 1/5, Humanity 7/10, Willpower 5/5 in the reference sheet;
- GM doctrine couples desire with hunger, stain, debt, secrets, hierarchy and relational memory.

### Graphwrite Edge

- family: 2d6;
- structured-light catalog with freeform fallback;
- adaptive GM authority;
- mixed success is the central pressure valve;
- explicit Fallout, Heat/alert and Supply/charges tracks;
- three doctrine variants share the same engine: cyberpunk/scifi, dark-industrial/steampunk and grim-medieval.

## Important implementation corrections

### Percentile target truth

Before promotion, the v287 generic modifier path would have reduced D100 sheet values to a tiny generic range. v290 preserves the actual percentile value and uses it as the check target.

### Gothic pool truth

The historical d10 family was still simplified in the v287 generic proposal path. v290 uses generated sheet attributes and skills to produce a real `Nd10` pool and counts successes at 6+.

### Resource capacities

The historical character resource compiler treated `default` as both initial value and maximum. v290 lets profile rows declare an explicit `max`, enabling Hunger 1/5, Humanity 7/10, Stability 55/100, Luck 50/100 and Edge pressure tracks without altering legacy rows.

### Narrative-first compatibility

The old Edge prompt strip said backend bands were binding. New reference packs use doctrine-aligned prompt strips: rules propose, the GM rules, then accepted consequences become canonical.

## Tests

Dedicated v290 tests: **10/10 passed**.

They verify:

- three new catalog entries and preservation of legacy packs;
- Investigation D100 sheet target and clue-forward failure;
- Gothic real d10 pool and resource capacities;
- Edge structured-light catalog, mixed-success pressure and variants;
- distinct default GM authorities;
- genre doctrine in live GM prompt and rules cue cards;
- legacy IDs remain non-reference.

Recent rule/narrative/playtest block:

- v286 dedicated: **10/10 passed**;
- v287–v290 combined: **41/41 passed** after the v290 changes;
- v288 dedicated after final changes: **9/9 passed**.

The long multi-module wrapper still exhibits the already-known external harness timeout when many fresh pytest processes/probes are chained. A focused historical rules run also surfaced one old `/view` contract expecting pre-v277 actor/seat access without capability; that incompatibility is not reopened.

## Probe

`qa/jdr_genre_rule_systems_probe.py` → `status=ok`.

Representative values:

- Investigation target: 65 on the generated fixture; failure preserves a viable route;
- Gothic pool: 4d10 in the fixture, 3 successes, Hunger max 5, Humanity max 10;
- Edge: structured-light, mixed success, tracks include Fallout/Heat/Supply, three genre variants;
- legacy packs preserved;
- five total first-party reference rule systems;
- extra rule model calls: 0.

## HTTP smoke

Real uvicorn smoke under Graphwrite-RPG **0.2.90**:

- status ok;
- 5 turns;
- scene resolved;
- progress 4/4;
- save ok.

## Limits

This pass proves structural/mechanical differentiation and prompt-doctrine differentiation. It does **not** prove that a real model will run a compelling investigation, gothic chronicle or cyberpunk campaign. Genre-specific playtests remain necessary.

No separate steampunk or grim-medieval engine was created: both are currently Edge doctrine variants. This is deliberate until playtests demonstrate a mechanical divergence large enough to justify another system.
