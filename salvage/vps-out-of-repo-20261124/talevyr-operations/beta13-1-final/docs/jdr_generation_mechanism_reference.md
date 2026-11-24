# JDR generation mechanism reference

This document is a mechanism-by-mechanism reference for the current world and scenario generator.
It complements the main guide by describing every major mechanism in direct language.

---

## Reading note

Each mechanism is described with three lenses:

- **What it means in play**
- **What it does in the code**
- **Why it exists instead of letting the AI invent everything live**

---

## World mechanisms

### 1. World axes
- **In play:** the major identity dials of the setting
- **In code:** normalized fields such as era, genre, magicLevel, techLevel, tone, horrorMode, secrecy, detailDepth, surpriseMode, coherenceBias, complexityLevel
- **Why it exists:** to keep later generation anchored and reproducible

### 2. Complexity profile
- **In play:** how “thick” the prepared world is
- **In code:** a blueprint that changes counts for regions, factions, seeds, engines, tests, lanes, timeline, clocks
- **Why it exists:** so weak models do not choke and stronger models can prepare more support

### 3. Genre blueprint
- **In play:** the inherited grammar of the selected genre
- **In code:** template source for locations, hooks, archetypes, institutions, regions, landmarks, tags, pillars, and forbidden templates
- **Why it exists:** to stop the system from improvising genre convention from zero every time

### 4. Pillars
- **In play:** the setting’s repeating truths
- **In code:** a short list of thematic structural claims stored in the world frame
- **Why it exists:** to keep scenes aligned with the setting’s core character

### 5. Invariants
- **In play:** the “do not casually contradict this” layer
- **In code:** constraints derived from era, technology, magic, and horror assumptions
- **Why it exists:** to prevent internal contradiction

### 6. Forbidden elements
- **In play:** explicit anti-drift rules
- **In code:** a list of prohibited genre-breaking moves
- **Why it exists:** because otherwise surprise becomes incoherence

### 7. Regions
- **In play:** where pressure lives geographically
- **In code:** generated rows with name, function, pressure, and landmark
- **Why it exists:** to give the world local texture and routing anchors

### 8. Factions
- **In play:** social bodies that push back
- **In code:** generated rows with agenda, method, weakness, signature, leverage
- **Why it exists:** to give the scenario active institutions rather than scenery

### 9. Scenario affinities
- **In play:** which adventure forms naturally fit this world
- **In code:** generated fit cards later reused by campaign generation
- **Why it exists:** to reduce mismatch between world and scenario form

### 10. Story engines
- **In play:** reusable ways the world keeps producing movement
- **In code:** generated named engine cards with use and pressure logic
- **Why it exists:** to avoid dead, decorative settings

### 11. Coherence tests
- **In play:** sanity checks before a big reveal or escalation
- **In code:** generated test prompts/questions
- **Why it exists:** to catch drift early

### 12. Improv lanes
- **In play:** bounded ways to adapt when players drift
- **In code:** generated adaptation lanes
- **Why it exists:** to let improvisation stay inside the same world

### 13. World timeline
- **In play:** the recent past and near future of the setting
- **In code:** `worldTimeline`
- **Why it exists:** to avoid a world that feels frozen until the PCs arrive

### 14. World clockworks
- **In play:** ongoing pressures or countdowns
- **In code:** `worldClockworks`
- **Why it exists:** to let the world move even in player delay

### 15. World state vectors
- **In play:** a compact mood/pressure reading
- **In code:** vectors with name, meaning, bias, source
- **Why it exists:** to help runtime and critique use a compressed but meaningful world state

### 16. World critique lane
- **In play:** a self-review before play starts
- **In code:** strengths, risks, contradictionRisks, salvageMoves, reviewQuestions, confidence, advice
- **Why it exists:** to catch empty richness and contradiction risk before it reaches the table

### 17. Meeting affordances
- **In play:** plausible contexts for strangers to begin near one another
- **In code:** generated entry context cards tied to the world
- **Why it exists:** because campaigns should not default to “you already know each other”

### 18. World documents by audience
- **In play:** player guide, table atlas, GM dossier, contradiction sheet, escalation sheet, assembly atlas, public/hidden atlas
- **In code:** `documentBundle`
- **Why it exists:** because players, table, and GM should not receive the same truth at the same time

---

## Campaign mechanisms

### 19. Campaign axes
- **In play:** the adventure’s structural dials
- **In code:** skeletonType, revelationPace, difficulty, partyBond, mysteryOpacity, prepDepth, twistBudget, complexityLevel
- **Why it exists:** to control scenario form rather than letting it float

### 20. Fronts
- **In play:** moving pressures
- **In code:** front cards with drive, pressure, escalation
- **Why it exists:** to stop the adventure from going inert

### 21. Revelation ladder
- **In play:** staged disclosure of hidden truth
- **In code:** ordered reveal steps
- **Why it exists:** to avoid all-at-once exposition or arbitrary late twists

### 22. Contingency routes
- **In play:** fallback motion when players drift or fail
- **In code:** named route cards with guidance
- **Why it exists:** to prevent hard dead ends

### 23. Scene templates
- **In play:** repeated functional scene types
- **In code:** template cards such as pressure, revelation, leverage, consequence, rumor, exit
- **Why it exists:** to keep pacing purposeful and varied

### 24. Improvisation guardrails
- **In play:** anti-chaos reminders for the scenario layer
- **In code:** bounded text guardrails keyed to opacity, prep depth, twist budget
- **Why it exists:** to stop improvisation from eating structure

### 25. NPC templates
- **In play:** predeclared role types likely to matter
- **In code:** template cards with role, need, fear
- **Why it exists:** to reduce blank-page NPC improvisation

### 26. Narrative beats
- **In play:** prepared major motions, not a script tunnel
- **In code:** `narrativeBeats`
- **Why it exists:** to support pacing without railroading

### 27. Hidden architecture
- **In play:** the concealed causal truth
- **In code:** `hiddenArchitecture`
- **Why it exists:** to keep clues, fronts, and reveals tied to one real structure

### 28. Entry frames
- **In play:** multiple plausible openings for a group that may not know each other yet
- **In code:** `entryFrames` + `selectedEntryFrame`
- **Why it exists:** because party formation is itself part of play pleasure

### 29. Lead web
- **In play:** several real first leads rather than a corridor
- **In code:** `leadWeb`
- **Why it exists:** to prepare multiple initial approaches that still belong to the same scenario

### 30. Lane matrix
- **In play:** the connective grid between openings, clues, routes, and beats
- **In code:** `laneMatrix`
- **Why it exists:** to keep branching structured rather than noisy

### 31. Player discovery model
- **In play:** what each player knows, does not know, and may gradually learn about companions and the adventure
- **In code:** `playerDiscoveryModel`
- **Why it exists:** because discovering the group is part of the fun

### 32. Reveal schedule
- **In play:** what tends to surface over time
- **In code:** `revealSchedule`
- **Why it exists:** to make timing legible and bounded

### 33. Pressure forecast
- **In play:** what worsens if the table delays or misreads the situation
- **In code:** `pressureForecast`
- **Why it exists:** to preserve urgency without arbitrary punishment

### 34. Campaign state vectors
- **In play:** compact pressure reading of the current scenario frame
- **In code:** `campaignStateVectors`
- **Why it exists:** to give runtime and critique a summary state they can reuse

### 35. Campaign critique lane
- **In play:** self-review of the scenario before the first turn
- **In code:** strengths, risks, contradiction risks, rescue moves, confidence, twist advice
- **Why it exists:** to reduce brittle or over-twisted scenarios

### 36. Campaign documents by audience
- **In play:** player brief, table brief, GM dossier, contradiction sheet, rescue sheet, player start sheet, GM entry sheet
- **In code:** `documentBundle`
- **Why it exists:** to separate what is shown, what is withheld, and what is reserved for rescue/coherence work

---

## Runtime and memory mechanisms

### 37. Prepared scenario
- **In play:** the actual package the live game uses
- **In code:** `preparedScenario` in session state
- **Why it exists:** to keep live play coherent without recomputing everything each turn

### 38. Memory seed
- **In play:** the classified memory trace of the prepared world and campaign
- **In code:** `seed_project_memory(...)`
- **Why it exists:** to let future retrieval and hub integration rely on structured stored knowledge instead of flat summaries

### 39. Connector manifest
- **In play:** mostly invisible, but vital for integration and maintenance
- **In code:** `/api/play/memory/connectors` and `/api/play/generation/docs`
- **Why it exists:** to make the branch discoverable to future tooling such as MemoryHub

---

## Closing note

The current generator is no longer just “one big prompt that makes a setting.”
It is a layered system with explicit mechanisms, each meant to solve one practical problem of long-form playable narrative coherence.

## Player character frame

- **What it means in play:** the campaign can explicitly recommend player-authored PCs, assisted PCs, optional pregens, or imposed pregens.
- **What it does in the code:** stores default authorship, provision, knowledge, secret-objective, and governance modes under `playerCharacterFrame`.
- **Why it exists:** to let scenario structure and player-facing character structure reinforce one another without silently forcing one table style.

## Party retention model

- **What it means in play:** the scenario now explains why the group starts, why it stays, and what follows if it tries to leave.
- **What it does in the code:** stores `initialTriggers`, `stayDrivers`, `hardConstraints`, `divergenceTolerance`, and `walkAwayConsequences` under `partyRetentionModel`.
- **Why it exists:** to improve medium-term adhesion without pretending the only solution is a railroad.

## Runtime character control

- **What it means in play:** staged launch and bootstrap can now carry pregenerated biography pressure, relationship seeds, and hidden personal agendas into the live roster.
- **What it does in the code:** writes `characterControl`, plus per-actor `biographyPayload`, `relationshipSeeds`, `sheetPolicy`, and optional `privateObjective`.
- **Why it exists:** because some of the best roleplay comes from structured asymmetry, prior ties, and table-visible choice about how much is authored versus imposed.

## NPC world-bound biographies

- **What it means in play:** NPCs no longer feel like only role labels and agendas; they carry a local past and a practical present.
- **What it does in the code:** enriches live NPC rows with structured dossier fields and a derived summary text, then stores them in `npc_notes`.
- **Why it exists:** to couple actor generation more tightly to world and campaign truth.


## Additional player-side mechanisms introduced after the initial retention pass

### Secret revelation model

- **What it means in play:** a secret is no longer only a fact to hide; it can now have a timing structure. The generator prepares windows where disclosure becomes especially playable.
- **What it does in the code:** stores `secretRevelationModel` with `mode`, `revealWindows`, `prematureRevealCosts`, `lateRevealRisks`, and GM-facing guidance.

### Private briefing mode

- **What it means in play:** each player can receive a private handout rather than only a public biography frame. This is especially useful for pregenerated/imposed sheets, horror investigations, intrigue play, and hidden objectives.
- **What it does in the code:** `playerCharacterFrame` now stores `defaultPrivateBriefingMode`, and live human actors can receive `privateBriefing` plus `privateHandout`.

### Relationship drama model

- **What it means in play:** ties between PCs are not only static links; they can now carry a dramatic trajectory across the campaign.
- **What it does in the code:** stores `relationshipDramaModel` at campaign level and `relationshipArcSeeds` per actor; live state also carries `characterControl.relationshipArcs`.

### Runtime private player view

- **What it means in play:** the session can expose a player-specific private layer instead of showing only the public state.
- **What it does in the code:** `GET /api/play/sessions/{session_id}/view` can now include actor-bound `privateBriefing`, `privateHandout`, `privateObjective`, `secretRevelationPlan`, and `relationshipArcSeeds` when called with an `actorId`.


## Table style profile

- **What it means in play:** a statement of *how this campaign is naturally meant to pressure the players*, not just what the fiction contains.
- **What it does in the code:** computes `tableStyleProfile` from world genre / horror / secrecy and scenario skeleton, unless the caller explicitly provides another `tableStyleMode`.
- **Why it exists:** because mythic horror, intrigue-heavy play, survival play, and heroic adventure do not use secrets, private handouts, imposed sheets, or PJ drama in the same way.

The profile is used as a recommendation layer rather than as a hard law. It feeds the default values later exposed inside `playerCharacterFrame`, `secretRevelationModel`, `relationshipDramaModel`, and GM / player campaign documents. Explicit per-parameter choices still override the profile when present.


## Character parameter governance

- **What it means in play:** a simple campaign profile can remain available, but the table can still govern each important character-pressure parameter separately.
- **What it does in the code:** stores simple profiles, parameter catalogues, allowed vote categories, and per-parameter option sets under `playerCharacterFrame`, while the lobby/runtime can resolve manager choice, player vote, or randomization.
- **Why it exists:** because one global “players choose / GM chooses / random” switch is too crude for real tables.

## Personal history model

- **What it means in play:** personal history can be disabled, kept light, or made central, depending on the kind of game being prepared.
- **What it does in the code:** stores `personalHistoryModel` with enablement, mode, intensity, and downstream guidance for biographies and private briefings.
- **Why it exists:** because mythic horror, D&D-like adventure, mission play, and murder-party structures do not all want the same amount of prior-life material.

## Party adversity model

- **What it means in play:** inner-party adversity is configurable, from no meaningful conflict to lethal or last-one-standing play.
- **What it does in the code:** stores `partyAdversityModel` with mode, intensity, scope, and principles that influence player biographies, private briefings, and long-form relationship pressure.
- **Why it exists:** because interpersonal conflict should be selectable, scalable, and honest, not silently implied by the presence of secrets.

## Biography submission policy

- **What it means in play:** the table can explicitly decide whether players may write their own biography, how freely, and under what constraints.
- **What it does in the code:** propagates `playerBiographySubmissionMode` and derived submission policy into `sheetPolicy`, lobby validation, and biography upsert behavior.
- **Why it exists:** because the system should validate authorship rights before accepting player biography text, especially when the campaign relies on imposed sheets or controlled asymmetry.


## Online group-play groundwork (adjacent runtime surface)

This is not a generation mechanism, but it is now an important adjacent runtime surface for the JDR branch.

- **What it means in play:** the branch can start to represent recurring online players and recurring campaign groups instead of treating every session as an isolated join-code event.
- **What it does in the code:** adds a small server-instance layer with player registration/login, play groups, invite redemption, and group-level session linking.
- **Why it exists:** because internet-facing campaign continuity needs more than a staged lobby; it needs persistent human/group identity above the session itself.

This layer is intentionally modest. It does not yet claim full player-launched session creation or hardened hosted auth.


## Director routing / provider-slot orchestration

This is an adjacent runtime mechanism rather than a pure generator mechanism.

- **What it means in play:** one table model can carry many AI roles, or several provider slots can be assigned deterministically without the table becoming an opaque swarm of anonymous calls.
- **What it does in the code:** stores `providerRouting` with routing mode, provider pool, family assignments, and per-role slot binding in the director stack/runtime surfaces.
- **Why it exists:** because the branch must scale from one local model to several contributed models without inventing blind routing logic.

## Actor retrieval policy (AI PCs vs NPCs)

This is a runtime memory mechanism coupled to the existing classified memory cluster.

- **What it means in play:** AI PCs and NPCs no longer have to share the same long-memory behavior.
- **What it does in the code:** stores `actorRagPolicy` with separate `aiPlayers` and `npcs` buckets, each with enablement, mode, and retrieval depth.
- **Why it exists:** because identity continuity for AI PCs and memory cost for NPCs should be governable separately.



## Scene/speaker router

This is a runtime orchestration mechanism rather than a pure generator mechanism.

- **What it means in play:** the table may contain many actors, but only one primary visible voice and at most one bounded secondary visible voice should usually surface at once.
- **What it does in the code:** stores `sceneSpeakerPolicy` and `sceneSpeakerRuntime`, mediates whether output stays GM-faced or allows a bounded secondary direct speaker, and keeps an `audioPlan` seam for later voice work.
- **Why it exists:** because routing visible speech is more important than merely declaring many AI roles, especially when one LLM may carry several functions.

## Audio seam / voice preload seam

This is an adjacent runtime seam, not yet a full product feature.

- **What it means in play:** the branch can reserve a place for later player voice input and AI text-to-speech without pretending that voice is already fully implemented.
- **What it does in the code:** keeps `playerVoiceBridgeOpen`, `aiTtsSeamOpen`, and `preloadVoices` inside scene speaker policy/runtime.
- **Why it exists:** because later audio should attach to the same scene/speaker routing discipline rather than becoming a separate uncontrolled output path.

## Rules system profiles

### What it means in play

The branch no longer assumes that every character sheet can be reduced to one generic stat row.
A heroic D20 party, a D100 investigator crew, and a gothic D10-pool coterie now expose different sheet semantics and resource tracks.

### What it does in the code

Character generation resolves each ruleset into a canonical `rulesProfile`, then derives a `rulesSheet` for each generated actor.
That sheet can contain:

- attributes or characteristics,
- perks,
- skills,
- powers,
- resource tracks.

### Why it exists

Without this layer, later runtime logic cannot stay honest about sanity, hunger, willpower, spell-like powers, or different skill scales.

## Actor taxonomy

### What it means in play

A figurant NPC, a recurring ally, a major threat, and a full party seat do not deserve the same generation weight or runtime treatment.

### What it does in the code

Generated and normalized actors can now carry:

- `actorCategory`
- `actorImportance`
- `actorAlignment`
- `controlMode`
- `swapCompatibleWith`
- `controlSwapReady`

### Why it exists

This lets the branch distinguish player seats from lightweight scene-color NPCs while still preserving PJ humain ↔ PJ IA substitution.
### Runtime mechanism — runtime rules kernel
- **In play:** the hidden layer that keeps the round engine stable even when rulesets, perks, powers, or tracks become richer
- **In code:** `runtimeRulesKernel` plus `actorRuntimeState`, compiled from rules profiles, resources, conditions, wounds, and declared runtime effects
- **Why it exists:** so a new rule such as “increase speed”, “gain one extra reaction”, “lose sanity”, or “unlock a feeding action” does not require the core runtime to learn a new ruleset-specific branch every time

### Runtime mechanism — canonical effect schema
- **In play:** the way special abilities or temporary state changes stay legible to the engine
- **In code:** bounded effect kinds such as `modify_budget`, `modify_track`, `apply_status`, `clear_status`, `grant_action`, `revoke_action`, `modify_roll`, `deal_harm`, `heal_harm`
- **Why it exists:** to keep new rules additions additive rather than structurally dangerous for the round/initiative runtime


## Runtime turn flow

The runtime now has a dedicated turn-flow mechanism on top of the canonical kernel: `runtimeTurnState`, `scene.activeActorId`, `scene.runtimePhase`, and `scene.reactionWindow`. This is where initiative, action spend, reaction windows, and round advance live.


## runtime_action_legality

- layer: runtime
- purpose: validates action tags, costs, targeting, and refusal reasons before action resolution
- main fields: `runtimeTurnState.actors.*.actionCatalog`, `runtimeTurnState.actors.*.currentLegalActionIds`, `lastResolution.actionLegality`
- guide: `docs/jdr_runtime_action_legality_guide.md`

## scene_flow_modes

- layer: runtime
- purpose: keeps free scenes, structured pressure scenes, and strict combat rounds distinct instead of forcing the whole product into one initiative regime
- main fields: `scene.flowMode`, `scene.flowLabel`, `tableSync.sceneFlowMode`, `tableSync.lastIntentBroadcast`
- guide: `docs/jdr_scene_flow_modes_guide.md`
