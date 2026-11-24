# JDR v261 — Spontaneous MJ reply after message submit

## Purpose

This pass tightens the live conversation loop introduced in v260.

The runtime rule is now explicit:

> When a player or AI player submits an in-scene message/intervention, the message submit event itself drives the MJ response.

The player should not have to press a second “continue conversation” button just to receive the MJ reaction to a roleplay line. The manual continuation button remains useful when the table wants to let the scene breathe or ask the MJ/PNJ layer to continue without a fresh player message.

## Runtime contract

Each message submit can now produce a `lastMessageSubmitReaction` frame:

```json
{
  "version": "message_submit_reaction_v1",
  "trigger": "message_submit | ai_message_submit | npc_message_submit",
  "autoTriggered": true,
  "sourceActorId": "...",
  "sourceActorType": "human | ai | npc",
  "sourceText": "...",
  "route": "gm_then_responder | gm_scene_reaction | event_consequence | roll_gated_mj_arbitration",
  "gmResponded": true,
  "gmText": "...",
  "responderActorId": "...",
  "responderText": "...",
  "contentSignals": {
    "version": "message_content_signals_v1",
    "hasQuestion": true,
    "directAddress": true,
    "quotedSpeech": true,
    "socialPressure": false,
    "concreteAction": false,
    "route": "gm_then_responder"
  }
}
```

The frame is exposed in:

- `state.lastMessageSubmitReaction`;
- `lastResolution.spontaneousReply`;
- `/api/play/sessions/{session_id}/view`;
- `/api/play/sessions/{session_id}/sync`.

## Routing semantics

The runtime distinguishes four main paths:

1. **Roleplay speech to a PNJ/PJ IA**
   - route: `gm_then_responder`
   - MJ reacts, then the relevant PNJ/PJ IA may answer.
   - No action/reaction budget is spent.

2. **Roleplay speech to the scene/table**
   - route: `gm_scene_reaction`
   - MJ reframes the scene or names a visible pressure/hook.
   - No action/reaction budget is spent.

3. **Mechanical intervention/action**
   - route: `event_consequence`
   - The standard action resolution path remains authoritative.
   - The MJ response is represented as the spontaneous reply to that submitted intervention.

4. **Social/information attempt requiring arbitration**
   - route: `roll_gated_mj_arbitration`
   - MJ answers by suspending the direct PNJ answer and requesting/holding the required resolution.
   - This prevents fake PNJ disclosure before the roll/arbitration settles.

## Frontend effect

The table card now labels automatic responses as:

```text
Réponse automatique après message
```

This makes it clear that the answer came from the message send event, not from the separate manual continuation control.

## Deliberate limits

- This is still not live token streaming during turns.
- The manual “Faire répondre MJ/PNJ” button remains for scene continuation without new player input.
- Social/information attempts may still pause on a roll request instead of yielding a PNJ answer immediately.
