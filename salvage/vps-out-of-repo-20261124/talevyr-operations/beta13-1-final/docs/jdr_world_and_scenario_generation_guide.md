# JDR branch world and scenario generation guide

This document explains, in natural language **and** in technical terms, how the current world and campaign generation pipeline works in the LangSuite JDR branch.
It is the main guide to the **world and scenario generation pipeline** of the branch.

It is written with two audiences in mind:

- someone who wants to understand *what the generator is trying to achieve for play*
- someone who wants to understand *which mechanism produces which output inside the codebase*

---

## 1. Design intent

The JDR branch does **not** try to simulate an infinite world.
It prepares enough world truth, pressure, timing, narrative structure, and recovery lanes so the AI GM can stay coherent even with lighter local models.

The guiding rule is:

- generate enough **before play** to avoid incoherent invention every turn,
- keep enough **headroom during play** to preserve surprise,
- separate what belongs to the **player**, the **table**, the **GM**, and the **hidden architecture**,
- and avoid corridor design by preparing **several legitimate opening lanes** rather than one “correct” path.

The branch therefore treats generation as a stack of distinct mechanisms, not one giant “magic world builder” prompt.

This guide explicitly supports **stranger-first campaign entry logic** and **multi-lane scenario logic instead of a corridor**.

---

## 2. High-level pipeline

The current pipeline has four large layers:

1. **world generation**
   - decide the large truths of the world
   - produce regions, factions, pressure, timelines, clocks, meeting affordances, and support documents
2. **campaign generation**
   - decide what kind of adventure or pressure frame fits inside that world
   - produce fronts, beats, revelation structure, entry frames, lead web, and support documents
3. **runtime preparation**
   - convert world + campaign into a `preparedScenario` used by a live session
   - choose one initial entry frame while keeping alternatives available
4. **memory clustering**
   - seed the generated truth into classified memory collections so the runtime and future tools do not mix everything into one pile

These layers are connected, but they are **not the same thing**.
A campaign depends on the world, but is not identical to the world.
The runtime depends on both, but does not replace them.
The memory layer stores useful slices of both, but does not flatten them into one undifferentiated blob.

---

## 3. World generation inputs

The world foundry accepts broad axes that let players or the branch steer the type of world to build:

- `era`
- `genre`
- `magicLevel`
- `techLevel`
- `tone`
- `horrorMode`
- `secrecy`
- `detailDepth`
- `surpriseMode`
- `coherenceBias`
- `complexityLevel`

### In natural language

These are the major dials that answer questions such as:

- Is this ancient, medieval, industrial, near-future, or far-future?
- Is it heroic fantasy, grim fantasy, transhuman science fiction, cosmic horror, or urban gothic?
- Is magic absent, rare, common, feared, or infrastructural?
- Is secrecy mostly open, institutional, occult, or state-driven?
- Is the table supposed to feel heroic, paranoid, grim, mystic, decadent, or survival-driven?

### In technical terms

The world builder normalizes these axes before it does anything else. They act as constraints on almost all downstream structures:

- region naming
- faction pressure
- pillars and invariants
- forbidden elements
- story engines
- meeting affordances
- timeline density
- critique advice
- world documents

---

## 4. Complexity levels

The world pipeline supports five complexity levels:

- `minimal`
- `basic`
- `medium`
- `major`
- `extended`

This is **not** decorative. The setting changes how much structure is prepared in advance.

### For the world layer, complexity influences:

- number of regions
- number of factions
- number of seeds
- number of story engines
- number of coherence tests
- number of improv lanes
- timeline density
- world clock density

### For the campaign layer, complexity influences:

- number of fronts
- number of beats
- number of contingency routes
- number of scene templates
- number of NPC templates
- reveal schedule density
- pressure forecast density
- number of entry frames and lead lanes

### In natural language

This lets the branch adapt to model budget:

- lightweight local model → `minimal` or `basic`
- medium local model → `medium`
- stronger local or API model → `major` or `extended`

The goal is to prevent a small model from drowning in too much precomputed structure while still allowing a stronger model to benefit from a richer scaffold.

---

## 5. World foundry mechanisms, one by one

This section explains each major mechanism in the **world generation** layer.

### 5.1 Genre blueprint

**Natural language**

A genre blueprint is the branch’s way of not reinventing fantasy, grimdark, transhuman SF, mythos horror, or urban gothic from nothing every time.
It gives the generator a coherent supply of:

- locations
- hooks
- archetypes
- species
- institutions
- faction bases
- region bases
- landmarks
- tags
- pillar templates
- forbidden templates

**Technical role**

The genre blueprint is the first large source of reusable structure. It is looked up from the selected genre and then sampled according to complexity and seed.

---

### 5.2 Pillars

**Natural language**

Pillars are the truths the world should keep expressing scene after scene.
They are not trivia. They are the setting’s repeating spine.

Example function:

- “scarcity is political before it is natural”
- “identity is negotiable in law and technology, but not emotionally free”
- “old pacts are often more binding than current law”

**Technical role**

Pillars are assembled from genre templates plus axis-sensitive additions. They later influence player-facing briefs, GM dossiers, and critique logic.

---

### 5.3 Invariants

**Natural language**

Invariants are the things the generator is not supposed to casually contradict.
They are the world’s non-trivial operating constraints.

Examples:

- the era must still show up in transport, law, and everyday leverage
- the technology level must remain visible in problem solving
- magic level must stay compatible with the world’s declared assumptions
- horror mode should shape escalation rather than be forgotten after setup

**Technical role**

Invariants are explicit lines included in the world frame and later used by critique and memory seeding.

---

### 5.4 Forbidden elements

**Natural language**

These are anti-drift rules.
They stop the world generator or later runtime from solving tension by smuggling in a completely different genre logic.

Examples:

- no sudden spellcasting culture in a no-magic setting
- no clean supernatural explanation that replaces material pressure in grim fantasy
- no casual fantasy miracle replacing hard science in transhuman SF

**Technical role**

Forbidden elements are generated from genre and magic-level templates and included in the world frame and GM-facing material.

---

### 5.5 Regions

**Natural language**

Regions are not just map points. They are functional pieces of the world, each with a pressure and a landmark.
They tell the generator *where* different kinds of conflict and travel pressures live.

**Technical role**

Each generated region has at least:

- `name`
- `function`
- `pressure`
- `landmark`

They are sampled from genre bases and then decorated with pressure/function roles.

---

### 5.6 Factions

**Natural language**

Factions are how the world keeps moving without player input. They are not just flavor labels.
They create agendas, leverage, methods, and weaknesses the scenario can later use.

**Technical role**

Each faction carries fields such as:

- `name`
- `agenda`
- `method`
- `weakness`
- `signature`
- `leverage`

These later feed fronts, hidden architecture, critique, and scenario rescue moves.

---

### 5.7 Scenario affinities

**Natural language**

Scenario affinities are the generator’s way of saying:

> “Given this world, what kinds of adventures fit naturally?”

This stops the campaign layer from choosing a shape that fights the world too hard.

**Technical role**

The world foundry emits `scenarioAffinities`, which are later consumed by campaign generation and memory seed.

---

### 5.8 Story engines

**Natural language**

Story engines are reusable motion sources.
They answer the question:

> “If the table drifts, what can still push the fiction forward without inventing unrelated nonsense?”

Examples of function:

- bureaucratic pressure
- ritual deadline
- infrastructure failure
- political opportunism
- debt and blackmail

**Technical role**

The world foundry generates named engine cards with recommended use and pressure shape. These are referenced by critique and GM-facing documents.

---

### 5.9 Coherence tests

**Natural language**

Coherence tests are small sanity checks the system can invoke before allowing a dramatic reveal or escalation.
They are there to catch drift before it becomes canon.

**Technical role**

They are stored as `coherenceTests` and consumed by critique and future recovery logic.

---

### 5.10 Improv lanes

**Natural language**

Improv lanes let the GM adapt without rebuilding the setting from scratch.
They are structured “safe ways to improvise.”

**Technical role**

The generator emits `improvLanes`, which describe bounded adaptation paths anchored in world truth.

---

### 5.11 Temporal layer: world timeline and clockworks

**Natural language**

The branch does **not** simulate centuries of history like a full world simulator.
Instead, it prepares a bounded time structure so the world feels like it already existed before the session and will continue to move if the players hesitate.

This layer gives the world:

- a short timeline
- moving clocks
- a sense of near-future pressure

**Technical role**

The world foundry emits:

- `worldTimeline`
- `worldClockworks`

Their density depends on complexity.

---

### 5.12 World state vectors

**Natural language**

World state vectors are a compact operational reading of the world.
They tell the runtime and the GM stack what kind of pressure dominates right now.

Examples of meaning:

- social instability
- mythic pressure
- civic temperature
- mobility friction

**Technical role**

Each vector records:

- `name`
- `meaning`
- `bias`
- `source`

---

### 5.13 World critique lane

**Natural language**

This is the first real self-critique mechanism of the world layer.
It asks:

- what is already strong,
- what may drift,
- what could contradict itself,
- how the runtime should recover if that happens,
- how confident the system should be in the current world frame.

**Technical role**

The world critique lane produces:

- `strengths`
- `risks`
- `contradictionRisks`
- `salvageMoves`
- `reviewQuestions`
- `confidence`
- `worldLoadAdvice`

This is not yet a deep multi-agent critique stack, but it is a real review surface.

---

### 5.14 Meeting affordances

**Natural language**

This mechanism matters because the campaign should not assume the PCs already know each other.
The generator therefore prepares plausible contexts where strangers or partial strangers can share a beginning.

Examples by principle:

- co-presence in a public place
- official contact
- transit overlap
- shared witness event
- contained crisis
- contract queue

The classic “traveler’s tavern” survives here as a **family of entry principles**, not as a single fixed cliché.

**Technical role**

The world layer emits `meetingAffordances`, which are then reused by campaign entry logic and memory seed.

---

### 5.15 World documents by audience

**Natural language**

The world generator does not stop at data. It also produces documents tailored to different audiences.
That is how the branch prevents the player, table, GM, and hidden layers from collapsing into one text.

**Technical role**

The document bundle includes at least:

- `playerGuide`
- `tableAtlas`
- `gmDossier`
- `tableSituation`
- `contradictionSheet`
- `gmEscalationSheet`
- `assemblyAtlas`
- `publicAtlas`
- `hiddenAtlas`

---

## 6. Campaign generation mechanisms, one by one

This section explains each major mechanism in the **campaign generation** layer.

### 6.1 Campaign axes

**Natural language**

These axes answer questions such as:

- Is this a conspiracy, heist, investigation, expedition, crisis, or survival frame?
- How quickly should truths surface?
- How hard should consequences hit?
- Are the PCs already bonded, weakly connected, or mostly strangers?
- How opaque is the mystery?
- How twist-heavy should the structure be?

**Technical role**

The campaign scaffold normalizes:

- `skeletonType`
- `revelationPace`
- `difficulty`
- `partyBond`
- `mysteryOpacity`
- `prepDepth`
- `twistBudget`
- `complexityLevel`

If no explicit campaign complexity is provided, the campaign can inherit the world complexity.

---

### 6.2 Fronts

**Natural language**

A front is a pressure that keeps moving, whether the players touch it or not.
Fronts are how the scenario avoids becoming inert or corridor-like.

**Technical role**

Each front records:

- `name`
- `drive`
- `pressure`
- `escalation`

The campaign scaffold uses world faction and region truth when building them.

---

### 6.3 Revelation ladder

**Natural language**

The scenario should not only have a secret; it should know **how the secret becomes knowable over time**.
That is the role of the revelation ladder.

**Technical role**

It emits ordered steps that usually move from contradiction → pressure agent → hidden truth.

---

### 6.4 Contingency routes

**Natural language**

These are “what happens if the players do not do the expected thing?” routes.
They prevent dead ends and over-railroading.

**Technical role**

Each route stores a named recovery pattern, such as:

- hard left turn
- failed plan route
- no clue route

---

### 6.5 Scene templates

**Natural language**

The scenario needs repeatable scene functions so it can keep producing meaningful moments without flattening everything into exposition.

**Technical role**

Scene templates usually include:

- pressure scene
- revelation scene
- leverage scene
- consequence scene
- rumor scene
- exit scene

---

### 6.6 Improvisation guardrails

**Natural language**

These are the anti-chaos rules of the scenario layer.
They remind the runtime and future generators not to burn through twists, opacity, or world truth too casually.

**Technical role**

The campaign scaffold emits `improvGuardrails` text keyed to:

- opacity mode
- prep depth
- twist budget
- existing fronts/routes

---

### 6.7 NPC templates

**Natural language**

The branch should not wait until the first live turn to discover that it needs a witness, broker, ally, or fixer archetype.
The scenario therefore seeds some template roles before play starts.

**Technical role**

The campaign scaffold emits `npcTemplates`, usually with:

- role
- need
- fear

---

### 6.8 Narrative beats

**Natural language**

Narrative beats are not a single script. They are prepared major motions.
They help the scenario feel paced without becoming a tunnel.

**Technical role**

The scaffold emits `narrativeBeats`, and the runtime later tracks an `activeBeat`.

---

### 6.9 Hidden architecture

**Natural language**

This is the concealed causal structure of the scenario.
It answers questions such as:

- who really benefits,
- what is actually going on,
- what the apparent problem is hiding,
- what exits remain possible.

**Technical role**

The scaffold emits `hiddenArchitecture`, fed by faction, region, hidden truth, and exit logic.

---

### 6.10 Entry frames

**Natural language**

Entry frames are how the campaign begins without forcing “you are already a party” by default.
They are multiple legitimate starting patterns.

Examples of function:

- strangers in a shared public space
- a contact brings them together
- a transit incident binds them temporarily
- a witness event makes them intersect
- a contained crisis removes the option of easy exit

**Technical role**

The scaffold emits `entryFrames` and the runtime chooses a `selectedEntryFrame` for the live session while keeping alternatives in reserve.

---

### 6.11 Lead web

**Natural language**

An RPG corridor is boring.
The lead web is the branch’s answer to that problem at the very beginning of play.
It provides several valid first things to care about.

**Technical role**

The scaffold emits `leadWeb`, a set of clue/pressure/route nodes that point toward regions, factions, fronts, and scene functions.

---

### 6.12 Lane matrix

**Natural language**

The lane matrix is the connective tissue that keeps multiple openings from dissolving into incoherent branching.
It says how openings, leads, routes, and beats still belong to the same underlying scenario.

**Technical role**

The scaffold emits `laneMatrix`, which cross-references entry frames, leads, routes, and beats.

---

### 6.13 Player discovery model

**Natural language**

Part of the pleasure of tabletop RPG is discovering your companions and the adventure.
The system therefore needs an explicit model of:

- what the PCs know about each other at start,
- what they do not know,
- what the players can infer,
- what remains for later revelation.

**Technical role**

The scaffold emits `playerDiscoveryModel` with rules for starting knowledge, party familiarity, and table discovery.

---

### 6.14 Reveal schedule and pressure forecast

**Natural language**

This is the campaign’s bounded temporal layer.
It is how the branch says:

- what tends to surface over time,
- what worsens if players delay,
- how the scenario keeps moving.

**Technical role**

The scaffold emits:

- `revealSchedule`
- `pressureForecast`

---

### 6.15 Campaign state vectors

**Natural language**

Like world state vectors, but focused on the adventure.
They summarize how exposed, unstable, pressured, or entangled the campaign currently is.

**Technical role**

They are emitted as `campaignStateVectors`.

---

### 6.16 Campaign critique lane

**Natural language**

The campaign critique lane asks:

- is the scenario too brittle,
- too opaque,
- too twist-heavy,
- too dependent on a single clue,
- too likely to contradict itself if the players drift?

**Technical role**

It emits:

- `strengths`
- `risks`
- `contradictionRisks`
- `rescueMoves`
- `confidence`
- `twistBudget`

---

### 6.17 Campaign documents by audience

**Natural language**

As with the world layer, the campaign should not expose the same truth to everyone.
The branch therefore builds documents for multiple audiences.

**Technical role**

The campaign document bundle includes:

- `playerBrief`
- `tableBrief`
- `gmDossier`
- `tableSituation`
- `contradictionSheet`
- `gmRescueSheet`
- `playerStartSheet`
- `gmEntrySheet`

---

## 7. Runtime preparation

The live session does not regenerate the whole world each turn.
It receives a `preparedScenario`.

### In natural language

This is the package the game actually plays with.
It is the bridge between offline preparation and live scene handling.

### In technical terms

`preparedScenario` now retains, among other things:

- world critique
- campaign critique
- world state vectors
- campaign state vectors
- world documents
- campaign documents
- entry frames
- selected entry frame
- lead web
- lane matrix
- player discovery model
- active beat
- active front
- summary text

This is why the AI GM does not have to start from nothing at turn one.

---

## 8. Memory clustering and generation

The memory layer is intentionally classified.
The current collections are:

- `player_biography`
- `world_lore`
- `campaign_frame`
- `rules_reference`
- `npc_notes`
- `source_material`
- `gm_notes`

### In natural language

This avoids mixing:

- a player’s biography
- the cosmology of a fantasy world
- the architecture of a ship
- a house rule note
- and a GM rescue idea

into one giant text bucket.

### In technical terms

The current generation stack seeds memory with:

- world summaries
- story engines
- scenario affinities
- world critique lane
- world state vectors
- contradiction sheet
- escalation sheet
- meeting affordances
- campaign summaries
- beats
- hidden architecture
- campaign critique lane
- campaign state vectors
- contradiction sheet
- rescue sheet
- entry frames
- lead web
- lane matrix
- player discovery model

---

## 9. Why this is not a corridor generator

The branch explicitly tries to avoid the logic:

> one hook → one clue → one path → one twist → one resolution

It does this by preparing:

- multiple entry frames
- multiple lead lanes
- contingency routes
- fronts
- scene templates
- rescue moves
- world and campaign critique lanes
- player discovery logic

This does **not** mean infinite freedom.
It means the scenario has enough structure to survive deviation without collapsing into nonsense.

---

## 10. Practical reading order for a human GM or developer

If you want to understand the world/scenario pipeline quickly, the best order is:

1. world axes
2. complexity profile
3. regions + factions
4. story engines
5. world critique lane
6. meeting affordances
7. campaign axes
8. fronts + hidden architecture
9. entry frames + lead web + lane matrix
10. campaign critique lane
11. prepared scenario
12. memory seed

---

## 11. What is still intentionally missing

This pipeline is already real, but it is still bounded.
It does **not yet** provide:

- deep multi-agent critique loops for world generation
- full historical simulation
- deep faction simulation across long campaign time
- vector retrieval / embeddings for memory
- complete audience separation for every single downstream artifact
- a fully extracted standalone generator package

The branch is therefore already structurally serious, but still deliberately pragmatic.

---

## 12. Code entry points

Main current code seams:

- `branch_demo.world_studio.generate_world_frame`
- `branch_demo.campaign_studio.generate_campaign_frame`
- `branch_demo.engine.create_game_session`
- `branch_demo.memory_cluster.seed_project_memory`
- `branch_demo.generation_manifest.generation_docs_manifest`

These are the seams most likely to matter later if the generation stack is extracted into a more independent package.

## Pregenerated, imposed, and hybrid player character structures

The generator now treats **player-facing character structure** as a first-class campaign layer instead of an out-of-band table habit.

This means a campaign frame can explicitly say whether it works best with:

- fully player-authored characters,
- AI-assisted partial backstories,
- AI-assisted background-only scaffolds,
- fully generated biographies,
- optional pregenerated sheets,
- or deliberately **imposed / curated** sheets.

The important point is that this is still a **choice surface**.
It is not silently forced on the table.
A scenario can recommend imposed sheets because its strongest dramatic effects depend on prior entanglement, hidden motives, or fast-start roleplay, while still exposing that recommendation as a parameter.

### Why imposed sheets exist in the generator

Some sessions gain a lot from characters who already:

- know one another,
- carry asymmetrical information,
- have private obligations,
- are tied to the opening pressure before the first scene,
- and cannot be replaced by generic “adventurer” shells.

This is especially useful for:

- mythic / occult horror,
- tense investigations,
- court or debt dramas,
- and one-shots where the table wants to start close to the dramatic core.

### What the generator stores

Campaign generation now emits a `playerCharacterFrame` describing:

- the default authorship mode,
- the default provision mode,
- the default party knowledge mode,
- the default hidden-objective mode,
- and the governance mode for deciding those parameters.

The governance mode can honestly represent several table realities:

- **random**,
- **player vote**,
- **manager / GM choice**,
- **hybrid**.

### Live runtime consequence

During session bootstrap and staged launch, the runtime can now:

- enrich PCs with biography payloads,
- attach relationship seeds between PCs,
- attach hidden personal objectives,
- mark whether a sheet is effectively locked or still open to revision,
- and keep all of this consistent with the generated campaign frame.

The generator does **not** assume that AI owns the stats.
Players can still choose their own stats while receiving world-linked biography prompts, partial scaffolds, or prewritten pressure hooks.

## Party retention and why the adventure keeps mattering

The branch already had opening frames and discovery logic.
It now also models a more explicit **party retention layer**.

This lives in `partyRetentionModel` and explains, in-world:

- why the group starts moving,
- why they do not trivially disengage,
- what pressures keep them orbiting the same front,
- and what follows them if they try to walk away.

This is not meant to railroad the table.
It is meant to generate **credible adhesion**.
A good retention model gives the players room to split, hesitate, or disagree while still making the scenario react coherently.

## NPC personal histories as world-bound dossiers

Live NPC rows are now enriched with structured biographies derived from the generated world and campaign frame.
Those dossiers include:

- origin,
- social position,
- institutional tie,
- formative event,
- present obligation,
- fear,
- secret,
- leverage,
- relation to faction / front,
- reason for intersecting the scenario now,
- what they want from the PCs,
- what they hide from the PCs,
- and voice cues.

The aim is not novelistic excess.
The aim is to make NPCs feel like they come from **this** world, under **this** pressure, rather than from a generic archetype drawer.


## Secret revelation staging, private player briefings, and long-form PJ drama

The generator now models three additional structures for the player side of the campaign.

### 1. Secret revelation staging

A campaign can now emit a `secretRevelationModel`. This is not the same thing as having a secret. It describes **how secrets become playable over time**.

It stores, in a structured way:

- a reveal mode (`none`, `staged`, `player_timed`, `gm_curated`),
- reveal windows tied to beats and pressure,
- the likely costs of revealing too early,
- the likely costs of waiting too long,
- and GM guidance about how to escalate disclosure without dumping omniscient truth.

This matters especially for pregenerated or imposed characters, mythos horror, and intrigue-heavy play, because the generator can now produce hidden truths that are meant to be revealed *dramatically* rather than *immediately*.

### 2. Private briefings by player

The campaign now also supports a `privateBriefingMode`. The important point is that the generator does not merely create a biography: it can prepare a **private handout** for each player.

A private briefing is distinct from world lore and from the public party frame. It can contain:

- the player’s visible motive,
- the private pressure behind it,
- what must be hidden for now,
- the current reason to remain in the adventure,
- a first relationship pressure with another PC,
- the hidden objective if the table uses them,
- and a practical cue about how to play the opening without collapsing the secret immediately.

Modes are intentionally graded (`none`, `light`, `standard`, `dense`) so the table can decide how much private material it wants. Dense briefings are especially useful when the GM deliberately imposes pre-generated sheets, when the players vote for a heavily structured start, or when the scenario depends on asymmetrical information.

### 3. Relationship drama over time

Static relationship seeds are helpful, but they are not enough when the goal is roleplay rather than simple tactical coordination. The generator now also emits a `relationshipDramaModel` at campaign level and `relationshipArcSeeds` at actor level.

This structure is meant to support long-form interpersonal play:

- opening alignment (why the tie works at the start),
- stress tests (how pressure turns the tie into a liability or proof of loyalty),
- and reckoning (what must eventually be confessed, forgiven, weaponized, or refused).

The design rule is important: **fracture should create scenes, not automatically break the campaign**.

That means the relationship model does not assume everyone stays friendly. It assumes that even mistrust, resentment, debt, jealousy, or asymmetrical duty can remain dramatically useful if the common pressure still holds.

### Choice and governance

These three structures remain governed parameters. They can be:

- decided by the GM or session manager,
- selected by player vote,
- mixed through a hybrid governance model,
- or left to a randomized/campaign-driven default.

This is deliberate. Some tables want full authorship freedom. Others want pre-generated characters with hidden motives, pre-existing ties, and curated timing of revelation. Both are supported.

### Runtime result

During bootstrap or staged launch resolution, each human actor may now receive:

- `privateBriefing`,
- `privateHandout`,
- `secretRevelationPlan`,
- `relationshipArcSeeds`,
- and expanded `sheetPolicy` fields describing the selected briefing / reveal / relationship-drama modes.

This makes the player-facing layer denser without collapsing the separation between world, scenario, and character logic.


## Style-sensitive character pressure: mythic horror is not D&D by default

One important correction introduced in this pass is that **secret density, private briefings, imposed sheets, and long-arc PJ drama are no longer treated as if every campaign wanted them equally**.

The generator now emits a `tableStyleProfile` inside the campaign layer. This profile is derived from the generated world and the scenario skeleton, unless the caller deliberately forces another style. In plain language, this means the branch now distinguishes between table grammars such as:

- `heroic_adventure`
- `mystery_pressure`
- `mythic_horror`
- `intrigue_web`
- `survival_pressure`
- `mission_ensemble`

This profile does **not** hard-force the table to play one way. It is a recommendation bundle that says, roughly:

- how appropriate imposed / pregenerated sheets are,
- how dense private briefings should be by default,
- whether secrets are ambient spice or a central dramatic engine,
- how heavy long-term PJ relationship pressure should be,
- and what kind of player-agency warning should accompany those defaults.

### Why this matters

A mythos-horror table often benefits from asymmetry, private contamination, staggered disclosure, and pre-existing entanglement. A D&D-like heroic adventure often benefits more from open quest framing, player-authored heroes, lighter private handouts, and bonds that grow through action rather than through hidden dossiers.

Without this distinction, the generator would overfit one kind of drama and make every campaign feel slightly like the same game wearing a different skin.

### What the profile changes in practice

`tableStyleProfile` influences the **recommended defaults** used by `playerCharacterFrame`, especially:

- `defaultProvisionMode`
- `defaultAuthorshipMode`
- `defaultKnowledgeMode`
- `defaultSecretObjectiveMode`
- `defaultSecretRevealMode`
- `defaultPrivateBriefingMode`
- `defaultRelationshipDramaMode`

The important word is still **recommended**. Explicit payload parameters, GM choices, player votes, or random governance can still override these defaults.

### Result

The branch can now say honestly: "this generated campaign *leans* toward dense private briefings and loaded hidden objectives" or "this generated campaign *leans* toward player-authored heroes with light private asymmetry" — without pretending that one answer fits every table.


## Fine-grained character governance, biography permission, and adversity tuning

The large style categories and simple character profiles are now explicitly treated as a **simple layer**, not as the only layer.

Under that simple layer, the campaign can now expose a finer parameter surface through `playerCharacterFrame`. In practice, this means the branch distinguishes between:

- a **simple profile** such as `open_party`, `guided_party`, `pregenerated_pressure`, or `closed_circle_pressure`,
- and the **underlying parameters** those profiles imply.

Those underlying parameters now include, at minimum:

- `characterAuthorshipMode`
- `characterProvisionMode`
- `partyKnowledgeMode`
- `secretObjectiveMode`
- `secretRevealMode`
- `privateBriefingMode`
- `relationshipDramaMode`
- `personalHistoryMode`
- `personalHistoryIntensity`
- `adversityMode`
- `adversityIntensity`
- `adversityScope`
- `playerBiographySubmissionMode`

### Backend manager, votes, and randomization

The session manager or backend controller still decides whether the players may vote. The important refinement is that this can now be decided **per parameter**.

So the branch can now support tables where:

- players vote on only a few aspects,
- the manager fixes some parameters directly,
- one parameter is randomized while another stays curated,
- or the whole character-pressure package is randomized together.

This is represented through parameter governance data rather than through one vague global switch.

### Personal history can be off, light, or heavy

The system no longer assumes that every campaign wants the same depth of personal history. `personalHistoryModel` therefore separates:

- whether personal history generation is enabled at all,
- the mode used to generate it,
- and the intensity of that history.

This matters because some games want deep prior entanglement and old wounds, while others want the characters mostly defined by present action. If personal history is disabled, the generator can still prepare present-pressure hooks without pretending to know a large backstory.

### Adversity between PCs is a dial, not a binary

The new `partyAdversityModel` makes it explicit that inner-party adversity is not one thing. It can be:

- absent,
- optional / random,
- always present,
- or tuned to a much stronger regime.

Its scope and intensity can also vary. A campaign can therefore range from:

- mild conflicts of interest,
- hidden rivalry,
- incompatible loyalties,
- competing objectives,
- up to hostile or last-one-standing structures where the table deliberately wants that kind of play.

This is important because a murder-party is not just “secrets but more”. It is a different social contract and must be selected or allowed deliberately.

### Player-written biography must be validated before writing

This is now treated as an explicit **biography submission policy**, not as a loose convention.

The right for players to write their own biography is now represented as a real submission policy. In practice, the branch can distinguish between cases such as:

- no player-written biography,
- free player submission,
- guided player submission,
- partial submission,
- or confirmation required before free writing.

The rule is applied **before** the biography is accepted into the actor sheet. This matters because the branch should not pretend to preserve scenario structure if it accepts arbitrary biography text in modes where the campaign was explicitly built around pregenerated pressure or controlled asymmetry.

### Memory consequence

Campaign memory seeding now carries not only the style profile and relationship/secret models, but also the campaign-level `personalHistoryModel` and `partyAdversityModel`. Player biography memory may also include the selected biography-submission rule and the corresponding private pressure.


## Server instance / online group layer (v128)

The JDR branch now begins to distinguish between **session-level play state** and **longer-lived online player/group state**.

This does not change the world/scenario generator itself. Instead, it adds a layer above the staged lobby so that an internet-facing deployment can start to track:

- player accounts,
- recurring groups,
- invite-based membership,
- and group-level links to prepared sessions.

This matters because a join code is enough for a one-shot local table, but not for a recurring online campaign circle.

The new server layer is deliberately narrow for now:

- it supports registration and login,
- it supports group creation and invite redemption,
- it can link an already-created play session to a persistent group,
- but it does not yet claim fully player-driven session launch.

That future step was left explicit rather than faked.

The important structural distinction is now:

- **group** = long-lived social container,
- **session** = concrete runtime instance,
- **lobby** = per-session staging / negotiation,
- **manager code** = current session authority.

This makes later browser-facing campaign portals much easier to add without confusing social identity, campaign continuity, and actual runtime authority.


## AI runtime orchestration and actor memory policy (v129)

The branch now distinguishes more clearly between:

- **generation truth** (world/scenario/character preparation),
- **runtime role orchestration** (which AI role is supposed to do what),
- and **actor memory retrieval policy** (how much stored identity/context an AI actor may pull back during play).

### One LLM can now carry many roles

The first-class assumption is no longer “multi-model or nothing”.
The runtime now supports a mode where **one provider/model can carry several director roles**.
This is the right default for many real tables:

- one Ollama host,
- one LM Studio host,
- one remote API,
- or one player temporarily supplying the table model.

The important point is that the roles stay separated in the director stack even when they resolve to the same underlying slot.
So the branch can still think in terms of adjudication, cast direction, narration, and presentation without forcing several models from day one.

### Deterministic split if several slots exist

When several provider slots are present, the branch now supports a **deterministic split** rather than blind dispatch.
The idea is simple:

- foundation roles,
- adjudication roles,
- cast roles,
- presentation roles

can be distributed predictably across the available slots.

This means the same setup produces the same role-to-slot mapping.
That is important if a table later lets different players contribute different local or remote models.

### Manual per-role routing remains possible

If the manager wants stricter control, the runtime can switch to **manual per-role slot assignment**.
So the orchestration ladder is now:

1. single LLM / many roles,
2. deterministic split across several slots,
3. manual per-role binding.

### Frontend consequence

The `/play` surface now exposes routing controls both:

- before bootstrap, in the director workshop,
- and after bootstrap, in live GM regie.

This means routing is no longer only a hidden backend truth.
The user can now explicitly manage:

- routing mode,
- provider slots,
- role-slot assignment,
- role provider/model overrides,
- and actor retrieval policy.

### Separate actor memory retrieval for AI PCs and NPCs

The branch now separates actor retrieval policy into two distinct buckets:

- `aiPlayers`
- `npcs`

Each can be enabled or disabled independently.
This matters because a long-form AI PC may benefit from retrieval-backed continuity, while a table may prefer lighter or no retrieval for NPCs.

In natural language, the system can now support all of these cases honestly:

- AI PC retrieval on, NPC retrieval off,
- AI PC retrieval off, NPC retrieval on,
- both on,
- both off.

The current retrieval modes remain bounded and pragmatic rather than magical:

- `disabled`
- `light`
- `standard`
- `deep`

So the branch now acknowledges the cost/identity trade-off instead of pretending one memory policy fits every actor.

### Important truth about hot swapping

The branch now carries:

- provider slots,
- routing modes,
- slot ownership metadata,
- and “supports hot swap” capability hints.

But this does **not** yet mean the runtime fully automates real model loading/unloading for every provider.
So the orchestration grammar is now real, while full provider-side hot swap execution remains a later step.


## Scene/speaker routing discipline (v130)

The JDR branch now adds an important runtime layer above raw role orchestration: **scene/speaker discipline**.
This does not change the world or campaign generator itself, but it changes how generated material is allowed to surface during live play.

### Why it was needed

A tabletop session does not usually look like a crowd of five NPCs, three AI players, a narrator, and a rules arbiter all speaking at once.
Even in text form, that would be noisy and expensive.
Most scenes need:

- one main visible speaker,
- sometimes a second bounded intervention,
- and many silent entities whose state still matters but does not become immediate output.

The branch now models that explicitly.

### New runtime truth

The runtime can now store a `sceneSpeakerPolicy` and a live `sceneSpeakerRuntime`.
This lets the manager decide whether a scene should remain:

- fully GM-mediated,
- or routed through a bounded speaker router.

The policy also decides:

- whether NPC direct speech is allowed,
- whether companion direct speech is allowed,
- whether AI players may initiate when they become scene focus,
- how many visible speakers are allowed at once,
- and whether a minimal future audio seam should remain open.

### Why this helps one-model play

This is especially important for the “one LLM, many roles” path.
A single model can safely carry narration, adjudication, and cast-facing functions if the runtime keeps **visible speech serialised and bounded**.
So the scene router is now one of the main reasons the branch can scale sensibly from:

- one model,
- to several routed slots later,
- without pretending that all cast entities should become simultaneously visible voices.

### Why this also helps future audio

Audio remains secondary for now, but the router opens a minimal seam for later work.
Because the runtime already knows which one or two voices are actually scene-visible, future voice work can attach to a bounded set of outputs instead of to the entire cast.
That is why the branch now keeps an `audioPlan` inside scene runtime even though voice itself is not yet a first-class feature.

## Rules systems and actor taxonomy

The branch now treats **rule family** and **actor category** as real preparation inputs rather than as cosmetic labels.

This matters because a D20 heroic expedition, a D100 investigative horror session, and a gothic D10-pool chronicle do not want the same sheet, the same resource tracks, or the same actor depth.

The generator now distinguishes at least these actor categories:

- human PCs,
- AI PCs,
- figure NPCs (support or threat),
- major NPCs (support or threat),
- antagonists.

Human PCs and AI PCs stay intentionally close so a seat can pass from one to the other without rebuilding the campaign.

See also: `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`.
---

## Runtime note — canonical rules kernel

The branch now separates **rich character sheets** from the **live runtime projection**.

This matters because the rules layer is expected to keep growing. If the live round engine depended directly on every detail of every family, adding a new perk, resource, or power would gradually make the runtime brittle.

The session therefore now stores:

- `runtimeRulesKernel`
- `actorRuntimeState`

These fields hold a canonical runtime projection built from actor sheets, resources, conditions, wounds, and declared runtime effects. The runtime then consumes stable fields such as budgets, tracks, statuses, available actions, and modifiers instead of learning each ruleset detail directly.

This does not replace the richer sheet. It protects the runtime from becoming over-coupled to sheet detail.


## Live turn flow after generation

Generation now hands off to a bounded live turn-flow layer. Worlds, scenarios, biographies, and rules profiles still prepare the table, but actual play now uses a separate runtime-turn state for active actor, current budgets, and reaction windows.


## Runtime action legality

During live play, the branch now distinguishes between the rich character sheet and a bounded legality layer. The frontend may still accept free descriptive text, but the backend now also validates canonical action tags, budget costs, target requirements, and refusal reasons before an action resolves.

### 6.12 NPC runtime normalization

**Natural language**

Scenario-time NPC templates can stay compact, but the runtime should still know what kind of dramatic object it is dealing with.

**Technical role**

The branch now normalizes `campaignFoundry.npcTemplates` into a v161-ready shape and attaches `npcFrame` to live NPC rows, along with light relation memory and promotion traces.


## NPC runtime normalization and enriched template seeds

The campaign layer no longer treats NPC templates as almost-empty placeholders only.
A scenario-time template can now seed:

- dramatic function,
- role relation hints,
- voice posture,
- social posture,
- world / intrigue anchors,
- initiative hooks.

This matters because later runtime passes now let some NPCs carry embodied beats.
The generator therefore prepares not only who they are, but also **how they can move a scene** without requiring full autonomous simulation.


## Increment v163 — scenario-time NPC seeds for inquiry and group pressure

Campaign foundry can now seed two extra lightweight NPC handles:

- `investigationSeed`
- `groupProfileSeed`

These are not meant to over-author every NPC.
They simply help the runtime know which figures can naturally carry clues, and which ones should read as squads, crowds, survivor knots, or other group pressures.

## v164 generation increment

Campaign-side NPC templates now seed more of the live runtime by optionally providing:
- `frontProfileSeed`,
- `relationWebSeed`,
- richer investigation and false-lead pressure.

This keeps the ALMT-driven scenario preparation connected to later live NPC behavior without requiring a heavy offline simulation.


## v165 generation increment

Campaign-side NPC templates can now also seed:
- competing front hints,
- publicity sensitivity / status-biased propagation,
- slightly richer front rivalry pressure.

This keeps scenario generation aligned with the newer runtime layers instead of leaving the live system to invent all faction rivalry and contradiction pressure from scratch.



## v166 generation increment

Campaign-side NPC templates can now also seed:
- `coalitionSeed`,
- `rumorProfileSeed`,
- `credibilitySeed`.

This means ALMT-time preparation can now decide, in advance but lightly:
- which faces naturally close ranks together,
- whether a development should spread through an institution or through local talk,
- and which witnesses should begin from higher or lower credibility before live contradiction emerges.


## Hidden GM prep and seed discipline

The runtime now keeps a hidden GM prep layer that can compact the recent history, preserve priority details, and suggest the next seed families to use.

This matters because scenario richness should not mechanically inflate live prompt size.
The branch now moves toward a model where generation richness and runtime guidance are filtered through compact backstage preparation instead of being forwarded raw to the MJ prompt.

## v168 addendum — front-prioritized continuation

Prepared fronts are no longer only campaign architecture material.
They now directly help the MJ layer prioritize continuation scenarios through `gmRegieMemory.frontPriorityLadder` and `gmPrepRuntime.continuationScenarios`.

This means the next beat can be chosen from active world pressure rather than from undifferentiated recent history.


## v169 addendum — continuation reservoir by scene family

Prepared continuation is no longer only a flat ranked list.
The hidden regie now keeps a bounded reservoir of continuations by scene family (`inquiry`, `conflict`, `social_pressure`, `survival`, `transition`, `pressure`).

This makes the next playable push easier to keep aligned with the current table situation while still respecting active fronts.

## v170 addendum — generated richness must survive runtime rotation

The branch now assumes that scenario richness and beat seeds are not enough by themselves.
They must also survive runtime reuse without becoming repetitive.

This is why the hidden MJ layer now keeps a bounded seed portfolio with wear / rotation logic and contracts the visible answer more aggressively when the current scene mode or table load demands it.


## v171 regie note

Front pressure now also indexes the backstage seed portfolio by **front + scene type** so inquiry, conflict, social pressure, and survival do not draw from one undifferentiated continuation pool.

## v172 — anticipation without prompt bloat

The hidden MJ layer now uses explicit preparation windows and a short forecast so the scenario can be minimally anticipated between interventions without turning the runtime into a heavy branching planner.


## v173 — GM scene-window continuity note

The scenario layer can now be re-used by the hidden GM prep through **scene windows**.
This means the continuation logic should prefer:
- one dominant scene-window throughline,
- one front that currently matters most,
- and a short memory of payoffs already made visible,
instead of reopening several competing lines every turn.


## v174 note

See `jdr_gm_multifront_scene_window_and_soft_output_calibration_guide.md` for the scene-window multi-front continuity, payoff-echo damping, and soft output-calibration layer.


## v175 note

The hidden GM layer now also evaluates whether a seed adds **useful informational delta** to the current scenario, remembers support fronts that remain active backstage, and estimates the remaining clarification cost before producing table-facing output. See `jdr_gm_useful_information_delta_and_support_fronts_guide.md`.

## v176 note — scenario-first seed selection

The scenario-generation stack now assumes that the hidden MJ/regie layer can rank still-open scenario objectives and evaluate seeds by net scenario yield.

This means scenario material is no longer only filtered by novelty, front relevance, or local continuity.
It is also filtered by whether it meaningfully advances an objective that is still open.

This extension is intentionally hidden-facing.
It should help the runtime prepare better continuations for the general scenario without exposing more structural machinery to the players.

## v177 — scenario support under variable capability

The scenario layer remains primary. Capability profiles, table-autonomy profiles, compiled patterns, and graceful degradation only change how the runtime supports scenario delivery. They do not redefine the scenario grammar or the core table contract.

## v178 note — scenario structure stays primary

The new style-hierarchy and threshold layer does not demote the scenario.
On the contrary, it reinforces that compiled support patterns must remain tied to the live scenario structure:

- entry,
- pressure,
- clarification,
- light inquiry,
- pivot,
- survival,
- conflict,
- player breathing room.

This keeps the design centered on **scenario use** rather than on local decorative behavior.
A compiled pattern is now chosen not only because it fits the capability budget, but because it matches the current scenario shape honestly.

## Regie note — scenario structure now feeds posture, not only generation

The v179 pass does not change how worlds or scenarios are generated.
What it changes is what happens **after** scenario structure has been identified at runtime.

The hidden GM can now use the live scenario structure not only to choose support patterns, but also to derive:

- a scene posture,
- an intervention policy,
- and a bounded MJ output contract.

This preserves the design rule that scenario structure should inform play support without silently creating a second game.

---

## v180 runtime reading note — beats are not automatically scene breaks

The world and scenario stack prepares multiple possible pressures, pivots, beats, and entry lanes.
But runtime regie still needs to decide how to **carry them over time**.

v180 adds an important reading rule at runtime:

- a new beat is **not automatically** a new scene,
- a local tonal change is **not automatically** a structural pivot,
- and a structural pivot does **not automatically** require discarding all recent regie continuity.

This matters because the generator can legitimately provide rich scenario structure without forcing the live runtime to over-reclassify the scene every beat.

The continuity discipline therefore protects the scenario layer from two opposite mistakes:

- over-resetting hidden posture too often,
- or pretending that every local variation deserves a new regime.


## v181 — scenario continuity through active nudges

The intervention-effect layer reinforces the existing scenario-first rule.
A recent GM push may remain active across a few beats, which helps the runtime keep the current scenario lane alive without inventing a new push every turn.

This matters because scenario continuity is not only about fronts and windows.
It is also about letting a recent clarification, handoff, or pressure move actually produce consequences before the regie adds another visible gesture.


## v182 — scenario continuity also depends on table uptake

The scenario layer remains primary.
But once a clarification, pressure push, or handoff has already been launched, continuity is not only about whether that nudge is still active.
It is also about whether the **table has already taken over the line usefully**.

v182 therefore adds a small runtime reading rule:

- if players are already carrying the line, scenario continuity is often better served by silence,
- if uptake is only partial, the runtime should leave room before adding new pressure,
- if uptake is weak or misdirected, one light reframe may be enough,
- if the line is overtaken by scene evolution, continuity should be reassessed rather than restacked.

This keeps scenario support aligned with paper-first play:
continuity is preserved by letting the table develop useful momentum, not by repeatedly restating the same GM line.

## v183 transverse reminder

Targeted re-entry support shapes are not new scenario generators.
They are late-stage hidden regie choices that help the existing scenario hold its line more cleanly when a recent question, push, compaction, or handoff needs either silence, a light reanchor, a compact restatement, or no resurrection at all.


## v184 note: line arbitration is not a new scenario planner

Recent-line arbitration does not generate new scenario branches.

It only helps hidden GM regie avoid a small but recurring mistake:

- reviving an older line because it still exists in memory,
- even when the scene is already working on a newer primary line.

So v184 improves scenario handling discipline,
not scenario generation breadth.
