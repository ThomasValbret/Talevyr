# JDR longitudinal character agency — v280

## Default behavior policy

```json
{
  "behaviorPolicy": {
    "gmTurnPipeline": "direct",
    "conversationResponseMode": "recipient_first",
    "gmOverlayOnManualContinue": true,
    "companionAgencyMode": "independent_character",
    "companionDiversityGuard": true,
    "backgroundActorEffects": "turn_owned_only",
    "gmBranchPolicy": "follow_player_branch",
    "gmFailurePolicy": "commit_consequence"
  }
}
```

## Companion agency

`independent_character` means that an AI PC is prompted from its own biography, temperament, private objective, secret and public recent trajectory. Agreement with the human is not mandatory. Refusal, hesitation and counter-proposals are legal character choices.

No critic/planner call is added. The invariant is one companion-generation call per actual AI turn.

Use `supportive_legacy` to restore the old softer companion framing for controlled comparisons.

## Public choice trajectory

`actorBehaviorRuntime` stores only public action history needed to reduce loops:

- last choice;
- up to four recent choices;
- action kind;
- round/turn;
- public text/fingerprint.

Do not place hidden objectives or secrets in this runtime. Those remain actor-private and are appended only to that actor's provider context.

## Background actor effects

`turn_owned_only` is the default. An AI PC/NPC that already has a turn should not also apply an implicit support/pressure effect after another actor's resolution.

`ambient_legacy` restores `_companion_support_turn` and `_npc_pressure_turn` for legacy/A-B use.

## GM branch and consequence policy

`follow_player_branch` tells the direct GM presenter that prepared material is optional affordance, not a required route.

`commit_consequence` tells it that an already resolved mechanical outcome is canonical and must not be narratively reset in the same response.

Legacy values:

```text
scenario_guided_legacy
soft_failure_legacy
```

## Private information

Character-private fields now survive actor normalization. Player projections therefore also scrub narrative copies of **other actors'** private objectives/secrets if they appear inside derived memory/context summaries.

The viewer's own private character state remains available. Public actor/seat IDs are never treated as secret text.

## Regression probes

Call economy:

```bash
python qa/jdr_behavior_economy_probe.py
```

Longitudinal structural behavior:

```bash
python qa/jdr_longitudinal_behavior_probe.py
```

The latter uses a scripted provider. It is a wiring/regression proof, not a claim about real-model personality quality.
