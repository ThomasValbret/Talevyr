# Graphwrite-RPG v290 — Genre Rule Systems & GM Doctrines

## Purpose

v290 promotes three mature historical rules families into first-party reference systems without replacing the legacy packs:

- `investigator_d100` → `graphwrite_investigation`
- `gothic_hunger_d10` → `graphwrite_gothic`
- `edge_2d6` → `graphwrite_edge`

The new systems reuse the existing character-sheet shapes, runtime kernel, canonical consequences, v286 GM ruling boundary, v288 playtest adaptations and v289 cooperation layer. The important addition is not a new dice abstraction: each system now declares how the GM should manage information, failure, conflict, resources and narrative cost.

## The five reference systems

### Graphwrite Adventure
Structured d20 adventure. Action catalog, action/movement/reaction economy, temporary tactical edges, GM-adaptive rulings.

### Graphwrite Freeform
Fiction-first 2d6 reference. Free declaration remains primary, checks are optional, GM defaults to `table_fiat`.

### Graphwrite Investigation
Promoted from Investigator D100.

- real percentile target from the generated sheet;
- freeform declaration first;
- optional initiative;
- core clues remain reachable;
- failure changes time, exposure, certainty, safety, stress, trust or access rather than deleting the investigation;
- health, stability and luck are explicit tracks.

GM central question:

> What do they learn, how certain is it, and what does learning it cost?

### Graphwrite Gothic
Promoted from Gothic Hunger D10.

- real d10 pool built from attribute + skill;
- freeform/social play first;
- Hunger 1/5, Humanity 7/10 and Willpower tracks in generated reference characters;
- success may still leave hunger, stain, debt, status exposure or relational consequences;
- secrets are treated as social leverage, not generic lore.

GM central question:

> What does the character get, and what hunger, stain, debt, secret, fear or hierarchy does that success leave behind?

### Graphwrite Edge
Promoted from Edge 2D6.

- structured-light action catalog with freeform fallback;
- 10+ strong, 7–9 mixed, 6- pressure-forward failure;
- explicit Fallout, Heat/alert and Supply/charges tracks;
- designed for consequence-forward cyberpunk/science-fiction and reusable for dark-industrial/steampunk or grim-medieval profiles;
- mixed success advances the objective while moving a concrete pressure.

GM central question:

> What do they achieve, and which pressure, trace, resource, exposure or obligation moves because of it?

## Edge genre variants

These are doctrine variants, not new engines:

- `cyberpunk_scifi`: heat, trace, gear, contacts, time;
- `dark_industrial_steampunk`: fuel, machinery, class, pollution, supply;
- `grim_medieval`: wounds, fatigue, morale, disease, oaths, supply.

A future pass may make one of these a separate system only if playtests show that its mechanics diverge enough to justify the extra surface.

## GM doctrine contract

Reference systems may provide `gmDoctrine`:

- `centralQuestion`
- `failureDoctrine`
- `informationDoctrine`
- `conflictDoctrine`
- `resourcePressure`
- `gmPriorities`
- `avoid`
- `generationEconomy`
- optional `genreVariants`

The doctrine is inserted into the existing v286 GM prompt. It adds **zero model calls**.

## Rules remain proposals

v290 does not undo v286. A rule result is still advisory until the current GM ruling. The accepted ruling then drives consequences and canon. New prompt strips were rewritten so the promoted systems do not inherit old wording such as “backend bands are binding”.

## Legacy compatibility

The old packs remain present:

- `investigator_d100`
- `gothic_hunger_d10`
- `edge_2d6`

`referenceSystem` remains false for them. Existing campaigns therefore do not silently change rules because v290 exists.

## QA truth

`qa/jdr_genre_rule_systems_probe.py` is a synthetic structural probe. It verifies actual sheet-grounded percentile targets, d10 pools, Edge pressure tracks and distinct doctrine IDs. It is **not** a claim that a real LLM produces better horror, intrigue or cyberpunk narration.
