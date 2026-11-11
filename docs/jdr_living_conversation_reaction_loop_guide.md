# JDR v260 — Living conversation reaction loop

## Intent

The table must not behave like a static form where a player submits text and the runtime only changes a turn status. A spoken line should let the game answer: through the GM, a PNJ/PJ IA line, or a small visible consequence/hook.

This pass adds a bounded conversation loop for non-mechanical play speech.

## Runtime contract

A non-mechanical declaration can now produce a `conversationLoop` beat:

- player line is recorded as before;
- GM reaction is appended immediately;
- if a suitable NPC or AI companion is addressed or useful, that actor can also answer;
- no action/reaction budget is spent;
- the current turn owner is preserved;
- the event remains visible through `/view`, `/sync`, and the table turn card.

The beat is stored as:

```text
state.conversationLoop.lastBeat
```

with:

- `gmText`;
- `responderActorId` / `responderActorName`;
- `responderText`;
- `doesNotSpendTurnBudget`;
- `keepsTurnOwner`;
- `trigger`.

## Provider behavior

If role providers are available, the GM reaction and NPC/PJ IA line use the existing role fault-containment path:

- `gm_presenter` for the GM response;
- `npc_director` for NPC response;
- `companion_director` for AI companion response.

If no provider is configured, the system produces a deterministic fallback line so the UI and table loop remain testable. This fallback is not meant to replace the desired provider-backed play experience; it prevents the conversation seam from being empty during local QA.

## Manual continuation

A new endpoint lets the table ask the runtime to continue the conversation without a new player action:

```http
POST /api/play/sessions/{session_id}/conversation/continue
```

Payload:

```json
{
  "actorId": "optional current actor id",
  "reason": "optional prompt to continue the scene"
}
```

The table UI exposes this as:

```text
Faire répondre MJ/PNJ
```

This is useful when a scene needs one more PNJ answer, world nudge, or GM prompt before the next player action.

## Table UI

The `/table` turn card now shows the last GM/PNJ conversational answer and includes the continuation button next to the AI/PNJ advance and skip controls.

The distinction remains:

- **Faire avancer IA/PNJ**: advances a mechanical AI/NPC turn or reaction.
- **Faire répondre MJ/PNJ**: continues the conversation without spending a turn budget.

## Limits

- This is not yet live streaming of conversation tokens.
- Social/information attempts can still be gated into a roll before the NPC gives away meaningful information.
- The deterministic fallback is a QA/degradation path, not the final narrative quality target.
