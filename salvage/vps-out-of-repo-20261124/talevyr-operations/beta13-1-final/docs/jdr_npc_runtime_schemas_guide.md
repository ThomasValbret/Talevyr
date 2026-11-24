# JDR runtime guide — NPC runtime schemas, light relational memory, and promotion

This pass adds a bounded **v161 NPC runtime layer**.

The goal is not to turn every PNJ into a heavyweight autonomous simulation agent.
The goal is to make NPCs:

- easier for the MJ to reuse coherently,
- easier to bring back without emotional reset,
- easier to promote when the table unexpectedly attaches to them,
- and still cheap enough for the paper-first branch.

## 1. Core rule

A runtime NPC is still the existing actor row inside `actors.npcs[*]`.

The v161 layer adds three explicit runtime surfaces:

- `content.scenario.campaignFoundry.npcTemplatesNormalized`
- `actors.npcs[*].npcFrame`
- `state.lastNpcRevisitFrame`
- `state.npcPromotionLog`

This means the branch keeps one NPC object, not two parallel systems.

## 2. `npcTemplatesNormalized`

Scenario-time `campaignFoundry.npcTemplates` remain compatible with the earlier compact format:

- `name`
- `role`
- `need`
- `fear`

At runtime, the branch now normalizes them into a richer v161-ready shape with:

- `templateId`
- `version`
- `sourceKind`
- `dramaticFunctions`
- `relationRoleHint`
- `moralColorHint`
- `simulationTierHint`
- the legacy compatibility fields `role / need / fear`

This keeps scenario generation lightweight while making runtime use more explicit.

## 3. `npcFrame`

Each live NPC row now gets a compact `npcFrame` attached directly to the actor.

It contains:

- identity block,
- dramatic function block,
- voice model,
- posture model,
- knowledge pocket,
- relation memory,
- promotion state.

Important design rule:
`npcFrame` stores **playable compression**, not exhaustive transcripts.

## 4. Voice model

The runtime now stores a compact voice card rather than giant prose:

- `register`
- `density`
- `frankness`
- `evasiveness`
- `pressureResponse`

This is enough to help the MJ or the NPC director answer in a recognizable way without overbuilding the character.

## 5. Relation memory

The relation memory stays deliberately small.

It tracks:

- interaction count,
- first scene seen,
- last scene seen,
- linked actor ids,
- trust label,
- relation charge,
- last meaningful event,
- recent compressed signals.

It does **not** try to store every sentence exchanged at the table.

## 6. Revisit frame

When the same NPC becomes relevant again in a later scene, the branch can now emit:

- `state.lastNpcRevisitFrame`
- a history event with `source = npc_revisit_frame`
- `messageClass = npc_memory`

This mirrors the already-existing location revisit pattern:

- same NPC,
- but not emotionally reset,
- and the MJ gets a ready-to-use reminder line.

## 7. Promotion log

Some NPCs start as figurants and become important because the table keeps touching them.

The branch now records that explicitly in `state.npcPromotionLog`.

Typical reasons include:

- repeat presence,
- player attachment,
- investigation dependency,
- survival dependency,
- manual GM override.

The runtime only promotes when enough actual table contact accumulated.
It does not promote every NPC automatically.

## 8. GM regie impact

GM regie now sees, per NPC:

- `simulationTier`
- `relationRole`
- `dramaticFunctions`
- `templateId`
- `interactionCount`
- `trustLabel`

This helps the MJ read quickly:

- who is still a figurant,
- who has become relationally charged,
- and which NPC has started to matter beyond their original scene function.

## 9. Table exposition impact

`tableExposition` now has room for:

- `npcMemoryText`
- `npcMemoryKind`

This does not force the frontend to show a full extra widget immediately.
It simply makes the signal available to the table-facing layer.

## 10. What this pass still does not claim

This is still **not**:

- a full psychological simulation,
- a campaign-wide exhaustive NPC database,
- or a replacement for the MJ’s judgement.

It is a bounded runtime seam so NPCs can feel more situated, more reusable, and more dramatically legible.


## 11. Initiative hooks and incarnated beats

The runtime now treats `initiativeHooks` as first-class compact handles.
They are still lightweight, but they now let an NPC carry a **scene-bearing beat** explicitly.

This means the runtime can select one of the NPC’s prepared hooks and materialize it as:

- `state.lastNpcBeatFrame`
- `history.source = npc_incarnated_beat`
- `tableExposition.npcBeatText`

This layer stays bounded:
one embodied beat per NPC per scene is the normal ceiling unless hostile escalation changes the dramatic kind.

## 12. Richer templates without heavy simulation

`npcTemplatesNormalized` can now preserve richer seeds:

- voice seed,
- posture seed,
- initiative hooks,
- world / intrigue anchors.

This keeps scenario generation useful to runtime play while still avoiding a heavyweight agent model.


## 13. V163 extension — investigation and group profiles

`npcFrame` now also has room for two extra bounded blocks:

- `investigationProfile`
- `groupProfile`

These are not full subsystems.
They are compact play cards so the runtime can know:

- how a given NPC carries a clue,
- and whether this NPC should be treated as a readable group pressure source.

## v164 extension

`npcFrame` now also carries:
- `frontProfile` for bounded front / faction embodiment,
- `relationWeb` for lightweight propagation between linked NPCs.

These additions stay within the same cheap runtime philosophy: compact state, explicit frames, and no heavyweight autonomous NPC simulation.


## v165 extension

The runtime now also supports:
- `lastNpcFrontConflictFrame` for competing embodied fronts,
- `lastNpcWitnessContradictionFrame` for graded testimony divergence,
- more asymmetric relation propagation depending on secrecy/publicity and relative NPC status.

These additions remain lightweight and scene-facing: they help the MJ arbitrate live scenes without converting NPCs into heavyweight autonomous agents.


## v166 extension

`npcFrame` now also carries:
- `coalitionProfile`,
- `rumorProfile`,
- `credibilityProfile`.

The runtime may now emit:
- `lastNpcCoalitionFrame`,
- `lastNpcRumorFrame`,
- `lastNpcCredibilityFrame`.

These additions are explicitly regie-oriented: they compress coalition state, rumor channel, and witness hierarchy into bounded frames instead of leaving the MJ prompt to reconstruct them from raw interaction history.


## 15. Coalition rupture, rumor contamination, and hidden GM prep

The runtime now also recognizes three second-order social shifts:

- `lastNpcCoalitionRuptureFrame`
- `lastNpcRumorContaminationFrame`
- `lastNpcDynamicCredibilityFrame`

These do not replace the earlier coalition / rumor / credibility surfaces.
They refine them.

The runtime also keeps a compact backstage MJ surface:

- `state.gmPrepRuntime`

This hidden prep runtime exists to collect, compact, prioritize, seed, and prepare the next playable pressure after visible actions.
It is explicitly meant to reduce prompt bloat in the GM layer.

## v168 addendum — MJ regie memory

The NPC runtime now feeds a second hidden layer for the MJ:
- `gmRegieMemory` for bounded medium-term retention,
- `gmPrepRuntime.continuationScenarios` for front-prioritized next beats,
- `gmPrepRuntime.pipeline` for explicit collect/compact/seed/table-output preparation.

This keeps the PNJ layer from becoming raw graph noise at regie time.

## v170 addendum — GM seed portfolio attached to NPC-facing regie

The NPC runtime layer still stays lightweight, but the backstage GM layer around it now keeps:

- `gmPrepRuntime.amorcePortfolio`
- `gmPrepRuntime.sceneMode`
- `gmPrepRuntime.tableLoadBand`

This matters because embodied NPC beats are now more likely to recur across several turns.
The portfolio layer helps the MJ reuse them without sounding mechanically repetitive.

## v172 extension

The runtime now keeps `amorceBudget`, `dynamicAmorces`, `preparationWindows`, and `shortForecast` inside `gmPrepRuntime`, plus compact budget/dynamic summaries inside `gmRegieMemory`.


## v175 note

NPC-facing richness remains subordinate to scenario continuity. The GM/regie layer now tracks useful informational delta, support-front memory, and clarification cost so NPC detail is surfaced only when it changes the next playable scenario handle. See `jdr_gm_useful_information_delta_and_support_fronts_guide.md`.
