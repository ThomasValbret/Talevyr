# JDR rules systems and actor taxonomy guide

This pass adds a more explicit bridge between **tabletop rule families**, **actor categories**, and the **runtime character model** used by the JDR branch.

The goal is not to reproduce any licensed rulebook wholesale.
The goal is to keep the branch honest about three things:

1. not every campaign style wants the same sheet,
2. not every actor has the same runtime weight,
3. a human PC and an AI PC should be structurally close enough to substitute for each other.

## 1. Actor taxonomy

The branch now distinguishes seven explicit actor categories:

- `player_human`
- `player_ai`
- `npc_figure_support`
- `npc_figure_threat`
- `npc_major_support`
- `npc_major_threat`
- `antagonist`

This does **not** remove the older broad buckets (`humans`, `aiPlayers`, `npcs`) because those still matter for compatibility and runtime grouping.
Instead, the new taxonomy sits **inside** those buckets.

### Why this matters

A figurant NPC, a recurring rival, and a full party member do not deserve the same memory depth, generation budget, or presentation weight.
This taxonomy lets the branch say so explicitly.

### Human PC and AI PC parity

`player_human` and `player_ai` now share the same sheet model on purpose.
They differ mainly by:

- control mode,
- private/runtime handling,
- substitution logic.

This supports the intended table behavior:

- a human player can be temporarily replaced by AI,
- an AI-held seat can later be handed to a new human player,
- the campaign does not need to be restarted for that substitution.

## 2. Canonical rules profiles

The branch now resolves each ruleset into a **canonical rules profile**.
That profile says what kind of sheet and resources should exist, rather than forcing every ruleset into the same simplistic stat line.

The pass anchors three strong families first:

- **Heroic D20** (`d20_light`) for D&D / Pathfinder-like adventure play
- **Investigator D100** (`investigator_d100`) for Call of Cthulhu-like investigative fragility
- **Gothic Hunger D10** (`gothic_hunger_d10`) for Vampire-like personal/political horror

The lighter fallback families remain:

- `rapid_d6`
- `edge_2d6`

## 3. Dice families

The rules profile now exposes:

- a primary die family,
- a resolution model,
- an initiative formula,
- and a support-dice list.

This keeps the branch compatible with tables that mainly organize play around:

- d6,
- d20,
- d100,

while still leaving room for auxiliary dice such as d2, d4, d8, d10, and d12.

The gothic hunger profile intentionally keeps a dedicated **d10 pool** model because a Vampire-like chronicle does not behave like a simple single-die d20 or d100 check economy.

## 4. Sheet columns

A rules profile can now declare distinct sheet columns instead of flattening everything into generic stats.
The current canonical columns are:

- `attributes` or `characteristics`
- `perks`
- `skills`
- `powers`

Some families can omit a column or keep it thin, but the branch now treats that structure explicitly.

### 4.1 Attributes / characteristics

These are the broad permanent values.
They are influenced by things such as:

- species / ancestry / lineage,
- age,
- background or history,
- sometimes occupation.

### 4.2 Perks

These represent durable advantages, feats, merits, edges, or background traits.
They can grant:

- passive bonuses,
- access flags,
- active options,
- skill support,
- or small attribute pressure.

### 4.3 Skills

These remain the practical center of play for many systems.
Their scale is now family-sensitive:

- bonus-oriented in heroic d20 play,
- percentile in investigator d100 play,
- dots/pool support in gothic d10-pool play,
- lighter steps in quickplay families.

### 4.4 Powers

Powers are now treated as a separate active column when the family supports them.
This covers things such as:

- spells,
- disciplines,
- occult rites,
- class features,
- supernatural gifts.

The pass does **not** yet provide a complete content library of every power tree.
It opens the structural seam so worlds and scenarios can stop pretending that all actives are the same.

## 5. Resource tracks

Generated actors can now carry explicit runtime-friendly resource tracks.
Examples by family:

### Heroic D20

- Health
- Survival / supply pressure

### Investigator D100

- Health
- Sanity
- Luck

### Gothic Hunger D10

- Health
- Willpower
- Hunger
- Humanity

These tracks are not yet full tactical sub-systems everywhere in runtime resolution, but they are no longer absent from the character model.

## 6. Species / ancestry families

The rules profile can now bias species/lineage options rather than always reading them only from the world pack.
Current broad families include:

- fantasy ancestries,
- urban gothic lineages,
- technological / synthetic / hybrid lines,
- extraterrestrial / player-instructed space opera placeholders,
- human-realist lines for investigative horror.

This is intentionally bounded.
The branch should not hardcode every possible setting canon into one universal list.

## 7. What changed in the character studio

The character studio now exposes:

- actor categories,
- richer rules-family summaries,
- generated rule columns,
- generated resource tracks,
- category-aware export routing.

Human PCs, AI PCs, and NPC categories are still exported into the existing three compatibility buckets, but each row now preserves its finer category.

## 8. What changed in runtime actors

Runtime actor rows now preserve, when available:

- `actorCategory`
- `actorCategoryLabel`
- `actorAlignment`
- `actorImportance`
- `controlMode`
- `swapCompatibleWith`
- `controlSwapReady`
- `rulesProfile`
- `rulesSheet`
- `resources`

This is the beginning of a more serious character runtime core.

## 9. What is still intentionally incomplete

This pass does **not** yet implement a full tactical engine for each family.
In particular, it does not yet provide:

- complete power lists,
- exhaustive equipment subsystems,
- full leveling rules,
- full combat resolution parity across d20 / d100 / d10-pool,
- total runtime use of every track in every turn resolution.

What it does provide is the structural groundwork so those later passes have somewhere honest to live.

## 10. Design rule for future passes

The branch should now evolve by keeping three layers distinct:

1. **rules family**
2. **actor category**
3. **runtime behavior**

A major antagonist in a gothic d10-pool chronicle and a major allied NPC in a heroic d20 expedition are both “major actors,” but they should still differ by:

- sheet semantics,
- resource pressure,
- memory depth,
- and scene behavior.

That distinction is now first-class instead of being left to ad hoc prompt wording.

## 11. v161 NPC runtime seam

The branch now layers a v161 NPC runtime seam on top of the earlier actor taxonomy.

Important distinction:

- `actorCategory` still answers **what kind of runtime actor this is**,
- `npcFrame.simulationTier` answers **how much dramatic/runtime weight this NPC currently carries**.

This allows a figure NPC to be promoted by play without immediately forcing a new public actor taxonomy.

Additional runtime fields now include:

- `npcFrame`
- `lastNpcRevisitFrame`
- `npcPromotionLog`

These fields stay lightweight and can be read by regie, debug, or future prompt layers.


## 11. Small GM-facing rules improvement added in this pass

This pass adds a lightweight but explicit **rules-family cue** for the MJ layer.
The point is not to encode whole licensed rulebooks.
The point is to keep each family from collapsing into the same adjudication reflex.

### D20 heroic
Move the scene through position, tempo, and consequence.
A miss should often still spend time, invite danger, or create exposure instead of stopping the fiction cold.

### D100 investigative
Do not hide the whole clue behind one roll.
Change certainty, completeness, safety, social fallout, or sanity cost instead.

### D10 pool horror
Victories should often keep a stain.
Hunger, willpower, status debt, or humanity pressure should remain legible after the win.

### D6 quickplay
Resolve briskly and show the price plainly.
This family gains clarity from tempo rather than from procedural density.

### 2D6 momentum
Mixed outcomes are structural, not exceptional.
The MJ should answer with a real complication, bargain, or fallout instead of a blank “nothing happens”.


## Increment v163 — NPC inquiry and group-pressure cues

The rules-facing layer now keeps two additional MJ cues alive across families:

- how to run an NPC as a clue-bearer,
- how to run an NPC group as a pressure unit.

This is deliberately small, but it prevents the major supported rules families from collapsing back into one generic adjudication style.

## v164 rule-side increment

The MJ post now receives additional rule-family micro-cues for:
- `npc_front_pressure`,
- `npc_relation_propagation`,
- `npc_investigation_scene`.

The design intent stays the same across rulesets: the same dramatic layer exists everywhere, but each rules family reminds the GM what that layer should cost or reveal in play.


## v165 rule-side increment

The MJ post now also receives family-specific micro-cues for:
- `npc_front_conflict`,
- `npc_witness_contradiction`,
- `scene_exit`.

The new `scene_exit` cue is intentionally small but useful: it reminds the MJ when the scene has already changed enough to cut forward cleanly rather than overplaying aftermath.


## v166 rule-side increment

The MJ post now also receives family-specific micro-cues for:
- `npc_coalition`,
- `npc_rumor`,
- `npc_credibility`,
- `scene_entry`.

The additional `scene_entry` cue is intentionally transversal and small: it reminds the MJ to start scenes with an actionable lane and visible pressure instead of a purely descriptive opening.


## Additional MJ cue cards added in v167

The rules cue card surface now also includes:

- `npc_coalition_rupture`
- `npc_rumor_contamination`
- `npc_dynamic_credibility`
- `turn_recap`

These are small MJ-facing constraints and reminders.
They exist to improve table handling across rule families without adding a new heavy rules subsystem.

## v168 addendum — rules support for scene pivots and prepared output

The MJ cue layer now includes a `scene_pivot` cue in addition to scene entry, scene exit, and turn recap.
Its role is to help the presenter restate pressure cleanly when the line of action changes, instead of letting the scene drift.

The prompt kit also gained stronger backstage constraints (`absolutelyUse`, `neverUse`, `tableOutputContract`) so the MJ can convert seeds into output without reciting system scaffolding.


## v169 addendum — spotlight handoff cue

A new cross-family MJ cue card was added:

- `spotlight_pass`

This cue is intentionally small but useful.
It reminds the MJ that a contracted beat should end by handing focus back to the next meaningful player-facing decision rather than by lingering in explanation.

## v170 addendum — pressure trimming cue

A new cross-family MJ cue card was added:

- `pressure_trim`

Its purpose is very practical.
When the scene is crowded or the table is under load, the MJ should cut secondary explanation and keep only:
- the dominant pressure,
- the immediate cost or consequence,
- and the next actionable handle.


## v171 MJ cue extension

The rules cue layer now also includes `question_lock`, so the visible MJ beat ends on one pointed playable question instead of a loose menu.

## v172 — seed economy note

The MJ backstage layer must now prefer remembered details and current front pressure before generating fresh seeds. Dynamic seeds are allowed, but only inside a bounded budget.


## v173 — Additional GM cue

`rulesCueCards` now also exposes `scene_window`.

Its role is to remind the MJ that continuity should be preserved at the level of the scene window:
what changed, what paid off visibly, and what still remains latent.


## v174 note

See `jdr_gm_multifront_scene_window_and_soft_output_calibration_guide.md` for the scene-window multi-front continuity, payoff-echo damping, and soft output-calibration layer.


## v175 note

`rulesCueCards` now also exposes `scenario_guard`, a transversal cue reminding the MJ to keep the scenario lane primary and let NPC detail serve play rather than replace it. See `jdr_gm_useful_information_delta_and_support_fronts_guide.md`.

## v176 note — clarify or push

The rules-side MJ support layer now includes a `clarify_or_push` cue.

Its role is not to force one pacing style.
It reminds the hidden MJ/regie layer that every visible answer spends bandwidth either on:

- clarification,
- or dramatic acceleration.

The system should arbitrate between the two based on open objectives, scenario yield, and current table load.

## v177 — same rules, different support envelopes

This pass formalizes that different runtime budgets may require different regie envelopes. The rules system stays the same; what changes is how much improvisational orchestration is delegated to the model versus precompiled backstage support.

## v178 note — style hierarchy is regie, not a second ruleset

The campaign/scene style hierarchy and the non-recommended thresholds belong to the **GM orchestration layer**.
They do not create alternate rulesets, alternate games, or alternate player declarations.

Their job is to answer questions such as:

- should the hidden GM push, hold, or narrow the current scene,
- which compiled support pattern is safest,
- whether a given density of inference is still honest under the runtime budget.

The rules system still governs resolution.
The actor taxonomy still supports scenario embodiment.
The new layer only decides how much regie complexity should be spent.

## Hidden-regie note — scene posture is not a rules subsystem

The v179 scene-posture layer belongs to hidden regie, not to the visible rules system.
It does not add a new resolution engine, a new actor taxonomy, or a new player-facing mode.

Its role is only to decide, backstage, whether the GM should:

- hold,
- observe,
- clarify,
- compress,
- pressure,
- escalate,
- release,
- or hand the beat back to players.

This keeps the distinction clear between:

- what the **game** is,
- and how the hidden regie chooses to support the current scene.

---

## v180 compatibility note — temporal regie discipline does not change the game layer

The new posture-continuity and scene-transition discipline belong to the **hidden regie layer**, not to the rules layer.

This matters because v180 could be mistaken for a new scene-state machine.
It is not.

What stays unchanged:

- player declarations,
- visible dice logic,
- actor categories,
- character-sheet structures,
- and the core rules families.

What changes is only the backstage discipline used by the MJ runtime to decide whether to:

- keep the same hidden posture,
- soften or harden it,
- avoid repeating the same nudge,
- or partially reset after a real scene break.

So v180 improves regie stability without silently introducing a new game.


## v181 — no player psychology subsystem

The intervention-effect pass does not create a hidden psychology model of the players.
It reads only short-lived operational signals useful to the GM layer:

- recent nudge family,
- visible relay by the table,
- same-scene continuity,
- dissipation or reset.

This preserves the paper-first and declarative logic of play.
The rules system still arbitrates actions and consequences; the effect layer only helps the GM avoid redundant or impatient follow-up nudges.


## v182 — still no player-psychology engine

The uptake layer does not add a hidden social or affective simulator.
It uses only bounded operational cues relevant to the GM runtime:

- recent intervention family,
- visible table response shape,
- continuity and scene-break status,
- compact relay and uptake summaries,
- one-shot reframe allowance.

So the rules system remains what arbitrates actions, declarations, and consequences.
The new layer only helps the GM runtime decide whether to:

- let players carry the line,
- leave partial uptake alone,
- release a line cleanly,
- or reopen support without stacking repeated nudges.

## v183 transverse reminder

The new targeted re-entry layer remains a **GM-regie discipline**, not a new player-facing rules subsystem.
It changes how the hidden MJ chooses to re-enter a line, not the declarative tabletop rules themselves.


## v184 note: recent-line arbitration is hidden regie discipline, not a new player-facing rule

The recent-line arbitration layer does not add a new visible rule to the game.

Players still:

- declare actions freely,
- hear one coherent MJ voice,
- and resolve actions through the same tabletop-facing shell.

What changes is only the hidden regie discipline:

- which recent line remains primary,
- which line stays background,
- and which dormant line should not be revived.

So v184 belongs to backstage orchestration, not to the player-facing rules kernel.
