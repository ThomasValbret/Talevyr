# JDR AI runtime orchestration guide

This guide describes the **current truthful runtime orchestration surface** for the JDR branch.
It does **not** pretend that every declared AI role is already a fully autonomous agent.
Instead, it explains what is real now, how a single LLM can carry many roles, how several provider slots can be split deterministically, and how actor memory retrieval can be enabled separately for AI PCs and NPCs.

---

## 1. Design rule: one façade, several roles

The JDR branch keeps a single table-facing MJ façade, but that façade is backed by a **director stack** with distinct roles such as:

- `world_foundry`
- `campaign_architect`
- `rules_arbiter`
- `perception_dispatcher`
- `npc_director`
- `companion_director`
- `narrator`
- `gm_presenter`

The practical rule is:

- the table should not have to think in terms of eight separate bots,
- but the runtime should still know that adjudication, NPC guidance, party guidance, and presentation are not the same thing.

---

## 2. First-class orchestration modes

### `single_llm_multi_role`

This is the new **default-first mentality**.
A single provider/model can carry several director roles.
That matters because most real tables will start with one local model or one API-backed model, not with a fleet of models.

In this mode:

- all roles resolve to the same provider slot,
- the stack still keeps the roles conceptually separate,
- but runtime routing remains simple and deterministic.

This is the safest starting point for:

- local Ollama tables,
- local LM Studio tables,
- early hosted deployment,
- or small groups where only one person contributes the model.

### `deterministic_split`

This mode is for when several provider slots exist.
The runtime does **not** distribute calls blindly.
Instead, it uses a deterministic family split:

- **foundation** roles
- **adjudication** roles
- **cast** roles
- **presentation** roles

Each family is assigned to a slot in a stable order.
That means the same provider pool and same routing mode produce the same role-slot mapping.

This is useful when:

- one player offers a strong narrator-friendly model,
- another offers a cheaper rules model,
- a local LM Studio server is reserved for fast adjudication,
- or an Ollama slot is kept for cast / dialogue work.

### `manual_per_role`

This is the most explicit mode.
Each role can be pinned to a specific provider slot.
It should be used when the table or manager wants strict control.

---


## Cockpit-only staged repair seam

Recent cockpit passes now distinguish clearly between:

- staged routing repair,
- staged warning-delta preview,
- staged redistribution preview,
- staged effort/value ranking,
- and explicit commit seam.

The important truth boundary is:

- **staging is not committing**,
- **preview is not applying**,
- **ranking is not guaranteeing**.

The cockpit may now show a bounded **next explicit step** for a staged repair, but this remains cockpit-only and does not imply:

- live runtime mutation,
- successful post-commit outcome,
- or hidden auto-apply.

## 3. Provider slots

A provider slot is a structured row describing a callable LLM surface.
Each slot currently stores:

- `id`
- `label`
- `provider`
- `model`
- `baseUrl`
- `ownerScope`
- `supportsHotSwap`

Important truth:

- `supportsHotSwap` is currently a **declared capability hint**, not a full live model-loader for every provider.
- The branch can already route deterministically between slots, but it does **not** yet fully orchestrate real LM Studio / Ollama model load-unload policies by itself.

So the current state is:

- **routing truth exists**,
- **slot metadata exists**,
- **frontend controls exist**,
- **full provider-side hot swapping remains a later step**.

---


## 3b. Slot readiness truth

The branch now distinguishes more carefully between:

- a slot that is merely configured,
- a slot that is probably cold,
- a slot that is warm-intended but still ambiguous,
- a slot that is loaded as standby,
- and a slot that is active right now.

The important states are now:

- `hot_active`
- `loaded_standby`
- `warm_cold_ambiguous`
- `configured_cold`
- `configured_unassigned`
- `missing_provider`
- `missing_model`
- `blocked_missing_api_key`
- `blocked_missing_base_url`

This layer is intentionally coarse.
It is there to tell the operator which paths are safer or riskier for live fallback, not to claim real hardware/provider telemetry.

## 3c. Bounded slot reachability truth

The branch now also separates:

- **launch-side reachability truth**
- and **runtime single-probe reachability truth**

This new layer is narrower than slot readiness.
It does not try to say whether a slot is warm or narratively preferable.
It only helps answer whether the branch can honestly say:

- “configured only; runtime probe deferred”,
- “credential-ready but intentionally unprobed”,
- “one bounded runtime probe reached the endpoint”,
- or “one bounded runtime probe failed”.

Important truth boundary:

- local slots may receive a single bounded reachability probe at runtime,
- cloud/API slots are still not treated as live-monitored health targets,
- and the shell deliberately avoids becoming a monitoring console.


## 3d. Cockpit synthesis and bounded operator clarity
## 3e. Cockpit staged-repair preview truth

The MJ cockpit now also exposes a bounded staged-repair preview layer.

This layer answers, in a limited way:

- what a staged routing repair is trying to improve,
- which warning codes would likely disappear,
- which warning codes would likely remain,
- and whether the staged patch appears to improve, trade, or preserve the current cockpit warning set.

Important boundary:

- this is **warning-delta preview only**,
- it is derived from the **current cockpit truth only**,
- it does **not** imply live runtime apply,
- and it does **not** guarantee the final runtime outcome.


The branch now also exposes a bounded **MJ cockpit synthesis** above the raw truth layers.

This synthesis does not replace:

- slot readiness,
- launch/runtime reachability,
- model-truth confidence,
- or fallback containment.

Instead it groups them into a compact operator snapshot answering:

- which roles are grouped where,
- which slots currently carry continuity pressure,
- where table-facing roles are concentrated,
- and where fallback remains thin.

Important boundary:

- this is still a bounded operator synthesis,
- not a monitoring console,
- not a live metrics panel,
- and not a provider benchmark surface.

## 4. Single-model now, several models later

The branch now explicitly supports the progression:

1. **one model / many roles**,
2. **several slots with deterministic routing**,
3. **manual per-role assignment**.

This progression is important because it prevents an early mistake:
pretending that multi-LLM play is mandatory before the single-model path is good.

The current implementation therefore prefers:

- a clean single-model route first,
- then deterministic multi-slot routing,
- and only then fine-grained manual routing.

---

## 5. Frontend truth

The `/play` surface now exposes these controls in two places:

### Setup / workshop side

Before bootstrap, the user can configure:

- routing mode,
- provider pool,
- per-role slot binding,
- per-role provider/model overrides,
- actor memory retrieval policy for AI PCs,
- actor memory retrieval policy for NPCs.

### GM regie side

After bootstrap, the manager can reconfigure live:

- routing mode,
- provider pool,
- per-role slot choices,
- pinning,
- active role,
- actor RAG policy for AI PCs,
- actor RAG policy for NPCs.

This means the frontend is no longer limited to a single hidden provider/model tuple once the session is running.

---

## 6. Separate actor memory retrieval: AI PCs vs NPCs

The JDR branch now separates actor retrieval policy into two buckets:

- `aiPlayers`
- `npcs`

Each bucket can be configured independently with:

- `enabled`
- `mode`
- `topK`
- collection defaults

### Why this matters

Long campaigns may justify stronger retrieval for AI PCs because they need:

- continuity of identity,
- private motives,
- relationship evolution,
- secret pressure,
- long-form memory of the campaign.

NPCs may or may not need the same depth.
In some tables, using retrieval for every NPC would be unnecessary overhead.
So the branch now supports all four useful states:

- AI PC retrieval on, NPC retrieval off
- AI PC retrieval off, NPC retrieval on
- both on
- both off

### Current modes

- `disabled`
- `light`
- `standard`
- `deep`

These currently drive a bounded retrieval depth rather than a free-form autonomous memory policy.
That is deliberate.
The branch is still keeping runtime costs understandable.

---

## 7. What collections actor retrieval uses

By default:

### AI PCs
Retrieval may search:

- `player_biography`
- `campaign_frame`
- `world_lore`
- `rules_reference`
- `source_material`

### NPCs
Retrieval may search:

- `npc_notes`
- `campaign_frame`
- `world_lore`
- `source_material`

This keeps player-private identity material and NPC mediation material separated.

---

## 8. What is real now vs later

### Real now

- role-aware director stack
- provider slots
- routing modes
- frontend setup + regie controls
- separate actor retrieval policy for AI PCs and NPCs
- deterministic routing plans in session state
- provider/model/base URL overrides by role

### Not yet fully implemented

- true automatic LM Studio/Ollama model loading and unloading orchestration
- fully autonomous multi-agent PJ/PNJ society with continuous private memory reasoning loops
- a player-facing hosted flow where users safely plug their own LLMs from a polished internet portal
- MCP-style “plug your model here” onboarding

So the current runtime is **structured and honest**, but it is not yet the final hosted multi-LLM experience.

---

## 9. Practical reading for the roadmap

The correct next interpretation of this work is:

- the branch now has a usable orchestration grammar,
- the frontend can already govern it,
- and the memory retrieval cost can now be managed separately for AI PCs and NPCs.

That creates a sane path toward future steps such as:

- true player-contributed provider slots,
- hosted slot governance,
- role-aware hot swap strategies,
- and stronger agentive PJ/PNJ runtime behavior.


## 8. Scene/speaker router (v130)

The next truthful runtime step is not “more simultaneous agents”.
It is a **bounded speech discipline** layer.
Real tabletop scenes rarely need many visible voices at once:
usually the table receives one primary answer, sometimes with a second short intervention.
The branch now exposes this as a first-class runtime policy rather than leaving it implicit.

### What the router does

The scene/speaker router sits between perception / regie intent and final visible output.
Its job is to decide, for the current scene window:

- who is the **active visible speaker**,
- whether a **secondary visible speaker** is allowed,
- whether NPCs may speak directly or stay GM-mediated,
- whether AI companions may speak directly or stay GM-mediated,
- whether AI players may initiate when they become the scene focus,
- and what minimal audio-preload seam should be prepared for later use.

This means the runtime now distinguishes more clearly between:

- **many entities existing in the world**, and
- **very few entities being allowed to speak visibly right now**.

### Why this matters

This is important for three reasons:

1. **play readability** – written scenes become much clearer when the runtime does not let every entity emit text at once;
2. **single-LLM viability** – one model can safely carry several roles if visible speech is serialised and disciplined;
3. **future audio** – text-to-speech and voice-bridge work become tractable when the system already knows which one or two voices should be prepared.

### Current routing policies

The branch currently exposes:

- `sceneSpeakerPolicy.mode`
  - `scene_router`
  - `gm_facade_only`
- `maxVisibleSpeakers`
  - currently clamped to `1` or `2`
- `allowSecondarySpeaker`
- `npcDirectSpeech`
  - `gm_mediated`
  - `router_if_room`
- `companionDirectSpeech`
  - `gm_mediated`
  - `router_if_room`
- `aiPlayerInitiative`
  - `their_turn_only`
  - `router_when_active`

### What happens in practice

If the table stays in `gm_facade_only`, the runtime still computes cast pressure and companion reactions, but visible output remains channelled through the GM surface.
If the table uses `scene_router`, the runtime may expose one bounded secondary voice when policy permits it.
That is a deliberate ceiling, not a missing feature.
The branch is currently optimised for **controlled scene readability**, not for a swarm transcript.

### Runtime state

The router now maintains a live `sceneSpeakerRuntime` block which tracks values such as:

- `activeSpeaker`
- `secondarySpeaker`
- `sceneFocus`
- `inputSpeaker`
- `lastDecision`
- `audioPlan`

This state is surfaced in GM regie so the manager can see what the current speech discipline is doing.

## 9. Audio seam: open, but secondary

Audio is still a later feature, but the branch now keeps a minimal seam open so that later voice work does not require architectural surgery.
The current runtime policy can declare:

- `playerVoiceBridgeOpen`
- `aiTtsSeamOpen`
- `preloadVoices`

Truthful limit:

- this is **not** yet a full voice product,
- not a live MCP audio bus,
- and not a complete TTS / STT integration layer.

What it *is* now is a reserved routing-aware place where future player voice input or AI text-to-speech preparation can be attached.
The key design rule is that audio should follow the same bounded scene router instead of becoming a parallel uncontrolled stream.

## 10. Relationship to actor retrieval policy

The scene/speaker router does not replace actor retrieval.
Instead, it gives retrieval a more disciplined use case.
The branch can now reason more cleanly like this:

1. decide **who is allowed to speak**,
2. decide **what kind of context that speaker actually needs**,
3. then load only the relevant memory slices.

That makes later memory use more cost-aware and less blunt than “every actor always gets all of its memory”.

## v214 addendum — role-local fault containment is now part of runtime truth

The runtime now distinguishes more explicitly between:

- a role being configured,
- a role being callable,
- a role returning usable output,
- and a role being recoverable locally.

For the covered roles (`gm_presenter`, `narrator`, `npc_director`, `companion_director`, plus a lighter `rules_arbiter` path), the orchestration surface now includes a bounded fault-containment ladder:

- normalize / repair if possible,
- one bounded retry on the same slot,
- fallback to another configured slot when available,
- and a deterministic fallback if the rich path still fails.

This is still not a dynamic optimizer.
It is a survival layer.

## v217 — slot model truth and no-fake-load-telemetry discipline

The runtime now distinguishes more explicitly between:

- a named model on a slot,
- an endpoint reached by a bounded probe,
- and a slot that can honestly be treated as the strongest current role-bearing path.

This new `slotModelTruth` layer exists to prevent false operator confidence.

Important rule:

- a reachable endpoint does **not** automatically prove that the named model is loaded,
- and the branch still refuses fake load telemetry.

The runtime/regie can now surface:

- `slotModelTruth`
- `roleBearingConfidence`

But the ordinary play surface must not drift into hidden model telemetry.


## Turn wait-state truth

The runtime now also carries a bounded **turn wait-state truth** layer.

This layer is intentionally light:

- very short waits stay invisible,
- perceptible waits may surface a small fiction-compatible banner,
- longer waits may surface a soft stall watch,
- but the branch still refuses fake progress bars, percentages, ETAs, or model-loading theatre.

This is operational truth with a light hand, not a monitoring console.

## Bounded continuity nudge truth after long wait

The branch now also distinguishes between:

- a long wait that still plainly belongs to the current turn,
- a long wait during an open reaction window,
- and a long wait where **one very light continuity nudge** may be justified.

Important truth boundary:

- this is **not** a fake turn-advance engine,
- it does **not** steal turn ownership from the active actor,
- and it does **not** claim that the backend has resolved anything just because the table has waited.

So the runtime truth is now deliberately small:

- `hold_turn_owner`
- `blocked_reaction_window`
- `blocked_missing_turn_owner`
- `bounded_nudge_eligible`

The branch still refuses:

- fake progress telemetry,
- hidden automatic scene advancement,
- and any nudge policy that would quietly consume the player-facing turn.

## Micro-nudge shape discipline after long wait

Once v219 says that a very light continuity nudge may be justified, the runtime still keeps a second guard on the **shape** of that nudge.

The new `microNudgeShapeTruth` layer distinguishes between:

- keeping the ordinary wait surface only,
- allowing one one-breath diegetic line,
- and withholding a repeated line when the same micro-nudge would loop too quickly.

This keeps the branch from turning a justified long-wait nudge into rhythmic filler.


## Scene-aware micro-nudge cooldown

The runtime now also exposes a bounded `microNudgeCooldownTruth` layer.

This layer stays downstream from:

- `turnWaitTruth`,
- `continuityNudgeTruth`,
- and `microNudgeShapeTruth`.

It does not create a second pacing engine.
It only tells the branch whether the **same scene** has had enough breathing room for another tiny diegetic line, whether a cause-shift variation is acceptable, or whether the branch should suppress the nudge to avoid a rhythmic wait-loop.

## Shared wait-texture policy

The runtime now exposes a bounded `waitTexturePolicy` manifest alongside:

- `turnWaitTruth`
- `continuityNudgeTruth`
- `microNudgeShapeTruth`
- `microNudgeCooldownTruth`

This layer does not add a new pacing engine.
It only defines which wait-texture layer should currently own the visible hint:

- the base wait surface,
- the continuity watch layer,
- or the micro-nudge overlay.

The design goal is coherence across `/play` and `/table`, with no stacked or dueling wait hints.

## Shared wait-texture reset
The orchestration layer now also exposes a bounded `waitTextureResetTruth` manifest so cross-surface wait hints can stop carrying over across a real scene break or lighter continuity boundary.


## Cockpit write-back discipline

The MJ/operator cockpit can now expose a small number of bounded routing repair actions.

These actions are strictly **staged only**:

- they update the current controls,
- they do not auto-apply to the live runtime,
- and they do not implicitly mutate active role selection, warm-role policy, or provider-pool structure.

This keeps the branch operator-readable without turning it into a runtime thrash surface.


## Cockpit staged-repair distribution preview

The operator cockpit can now preview, in a bounded way, which roles would move and how slot pressure would redistribute if a staged routing repair were applied. This remains a static cockpit glimpse only and does not simulate runtime outcome.


## Staged repair priority ranking

The MJ cockpit now also exposes a bounded staged-repair priority layer.

This layer is deliberately modest.
It uses only the already-available staged preview truth:

- warning deltas,
- role moves,
- pressure redistribution glimpses,
- and a small effort/value reading.

It does **not**:

- simulate runtime,
- claim a best repair,
- or guarantee the outcome of an apply step.

The right reading is:

> bounded operator hint only.

## Cockpit post-commit acknowledgement

The MJ cockpit now carries a bounded **post-commit acknowledgement** layer.

This layer only says that an explicit cockpit/runtime commit happened and that staged markers should now be interpreted as cleared for that commit. It does **not** imply runtime success, healthy reachability, successful model load, or operational stability. Those questions remain governed by the ordinary runtime truth layers.


## Post-commit reread guidance

After an explicit cockpit commit, the operator cockpit may now expose a bounded reread order:

- operator snapshot first,
- affected role rows next,
- then runtime reachability or model truth for touched slots when useful.

This remains manual guidance only. It does not auto-verify runtime success.

## Single-glance cockpit seam flow

The MJ cockpit now also exposes a bounded **single-glance seam flow**.

This flow compresses:

- staged-only status,
- explicit commit acknowledgement,
- and post-commit reread posture

into a very small operator summary.

It does **not** replace the detailed rows, and it does **not** imply runtime success.


## v234 follow-up targeting

A bounded detail-opening guidance layer now points the operator toward the first useful cockpit block to inspect after the single-glance seam summary.


## v235 — why-this-first restraint inside cockpit follow-up

The cockpit follow-up seam now carries a bounded `whyThisFirst` layer.

This layer is deliberately smaller than the detail-opening block itself:

- it explains **why this section first**,
- it keeps reason text short,
- it avoids copying the detailed block content,
- and it remains cockpit-only.

The branch therefore distinguishes:

- single-glance seam compression,
- first section targeting,
- and restrained reason text for that first opening.

---

## Cockpit follow-up stability hints

The MJ cockpit now also carries a bounded **follow-up stability** layer.

This layer does not add a new workflow.
It only annotates the already selected first cockpit follow-up target with one of two small readings:

- `stable_first_target`
- `bounded_tie_break`

The practical rule is:

- keep the current first follow-up target unless current truth actually changes,
- and avoid bouncing between adjacent cockpit sections just because two bounded candidates are close.


## v237 — Cockpit stale-truth visibility

The operator cockpit now carries a bounded `staleTruth` layer.

This layer does not claim live freshness. It only shows whether the currently visible cockpit snapshot is recent, aging, stale, or missing timestamp support.


## v238 — stale-first follow-up restraint

When cockpit truth is already aging or possibly stale, the cockpit may now add a **summary-reread-first** nudge before deeper follow-up detail.

This remains bounded:

- no new cockpit panel,
- no automatic verification,
- no extra branch in the operator workflow,
- and no claim that rereading the summary is equivalent to runtime success.

The purpose is only to avoid opening deeper cockpit detail too eagerly when the visible snapshot may already have drifted.
