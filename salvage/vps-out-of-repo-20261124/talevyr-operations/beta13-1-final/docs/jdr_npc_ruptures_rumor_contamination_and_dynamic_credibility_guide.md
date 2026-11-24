# JDR — NPC coalition rupture, rumor contamination, dynamic credibility, and hidden GM prep guide

## Goal

Extend the v166 NPC layer without turning the social runtime into a heavy simulation.

This pass adds four bounded things:

- coalition rupture,
- rumor contamination between local and institutional layers,
- dynamic witness credibility under exposure, fear, and scene pressure,
- a hidden GM prep phase that compacts and prepares the next beat instead of dumping raw history into the LLM.

## Runtime surfaces

New state frames:

- `state.lastNpcCoalitionRuptureFrame`
- `state.lastNpcRumorContaminationFrame`
- `state.lastNpcDynamicCredibilityFrame`
- `state.gmPrepRuntime`

New prompt dossier surfaces:

- `promptDossier.gmSystemPromptKit`
- `promptDossier.gmHiddenPrepSystemPrompt`

New history sources:

- `history.source = npc_coalition_rupture`
- `history.source = npc_rumor_contamination`
- `history.source = npc_dynamic_credibility`

## Coalition rupture

The runtime now distinguishes:

- a coalition forming,
- a coalition holding,
- and a coalition visibly cracking.

A rupture frame exists so the MJ can expose:

- who stops closing ranks,
- why the alignment breaks,
- and what immediate opening or danger this creates.

This keeps the table-level effect playable without requiring a full diplomatic simulator.

## Rumor contamination

A rumor no longer only has a scope.
It can now cross scopes.

Typical cases:

- institutional talk leaking into the street,
- local talk contaminating a bureaucratic chain,
- a contained rumor becoming publicly legible too early.

The runtime stores this as a bounded frame instead of asking the MJ prompt to infer it every time from raw history.

## Dynamic credibility

The previous credibility layer ranked witnesses by access and stability.
This pass adds a dynamic layer.

Witness priority can now shift depending on:

- public exposure,
- fear,
- current scene pressure.

This does **not** erase the earlier credibility model.
It modulates it.

The point is to let the MJ ask:

- who should drive the inquiry **right now**,
- who becomes risky to trust in public,
- whose version stays usable under pressure.

## Hidden GM prep phase

The important non-visible addition is `gmPrepRuntime`.

It is built as a compact backstage layer that does five things:

- collect the recent visible outcome,
- compact the useful trace,
- prioritize what matters most,
- select one primary seed and one reserve seed,
- prepare the next playable pressure.

This means the GM-facing runtime now tries to answer, after each action:

- what should be remembered first,
- what should be compressed,
- which prompt seeds should be used next,
- which continuation threads should remain in reserve.

## GM system prompt kit

The prompt dossier now carries a bounded GM system kit with:

- `mustDo`
- `mustNotDo`
- `neverSay`
- `amorceUsage`
- hidden prep phases

This exists so the GM layer has explicit backstage discipline instead of relying only on one giant master prompt.

## Regie impact

`/gm-regie` now exposes:

- `rulesNpcCoalitionRuptureCue`
- `rulesNpcRumorContaminationCue`
- `rulesNpcDynamicCredibilityCue`
- `rulesTurnRecapCue`
- `gmSystemPromptKit`
- `gmHiddenPrepSystemPrompt`
- `gmPrepRuntime`
- richer `npcRegieDigest`

The important design rule is unchanged:

**the regie should compress and prepare, not forward raw combinatorics to the LLM.**

## Table projection

`tableExposition` now includes:

- `npcCoalitionRuptureText`
- `npcRumorContaminationText`
- `npcDynamicCredibilityText`

These remain table-facing hints, not backend jargon.

## What this layer is not

It is not:

- a full social graph simulator,
- a hidden omniscient planner that writes the whole campaign alone,
- a transcript archive of every backstage inference.

It is a bounded social-regie aid that helps the MJ stay sharp while keeping prompt load under control.

## v168 follow-up — hidden preparation pipeline

The hidden prep introduced in v167 is now more explicit and less prompt-heavy.
The MJ layer no longer only receives `gmPrepRuntime`; it now also keeps a bounded `gmRegieMemory` and an explicit continuation list driven by active fronts.

This is meant to reduce LLM load while preserving continuity.
