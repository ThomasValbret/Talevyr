# JDR behavioral economy and pacing — v279

## Default policy

Graphwrite-RPG v279 separates behavioral choices from engine invariants.

```json
{
  "behaviorPolicy": {
    "gmTurnPipeline": "direct",
    "conversationResponseMode": "recipient_first",
    "gmOverlayOnManualContinue": true
  },
  "clarificationPolicy": {
    "enabled": true,
    "mode": "hybrid_single_pass"
  }
}
```

### `gmTurnPipeline`

- `direct` (default): deterministic runtime resolution → one composite GM generation.
- `layered_legacy`: rules-arbiter generation → narrator generation → GM presenter generation.

The legacy pipeline remains useful for controlled experiments; it is no longer required by the normal game loop.

### `conversationResponseMode`

- `recipient_first` (default): an explicitly addressed AI PC/NPC answers directly. Ambient speech without an explicit target gets a GM scene reaction only.
- `gm_then_responder_legacy`: historical GM reaction followed by a character response.

`gmOverlayOnManualContinue=true` preserves the broader GM overlay on explicit manual recovery/continue operations.

### `clarificationPolicy.mode`

- `hybrid_single_pass` (default): conservative local triage; one semantic JSON check only for context-dependent references.
- `deterministic_only`: never call a model for clarification; uncertain contextual references request a repeat.
- `legacy_two_stage`: historical clarity judge followed by recipient-context rewrite.

## Why the new default is safer

The single semantic clarification prompt only gets speaker/shared-visible information. Recipient private objectives and biographies do not participate in interpreting what the speaker meant. They are still available later to the character agent when choosing its own response.

A model output from the semantic gate is treated as an **interpretation**, not as canonical game state. If structured parsing fails, the runtime asks for clarification rather than inventing an intent.

## Conversation routing

`recipient_first` only activates for an explicit `addressedToActorId` or `targetActorId`. The runtime does not infer an arbitrary recipient merely because an AI character exists in the scene.

Character replies are constrained to:

- the character's own knowledge/context;
- a short in-character utterance;
- no new canonical world facts;
- no rules adjudication;
- no narration of guaranteed outcomes.

Natural questions are allowed.

## Prompt economy probe

Run:

```bash
python qa/jdr_behavior_economy_probe.py
```

The probe uses deterministic fake provider responses and reports call counts and prompt sizes for direct vs legacy paths. It is also asserted by the JDR release gate.

The important invariant is structural: under the current default a clear explicitly addressed conversation and a normal GM resolution each require **one provider call**.

## What is not automated yet

AI-turn progression remains an explicit command/recovery surface. Do not auto-click/auto-submit `advance-ai` independently from every browser client: multiple clients can hold that capability and would race. A future server-side automation owner/lease should be introduced before making AI progression fully automatic.

## Compatibility

Existing saved sessions without `behaviorPolicy` normalize to the v279 default. Historical behavior can be restored per session by setting the legacy values above. This makes A/B comparison possible without reviving legacy behavior globally.
