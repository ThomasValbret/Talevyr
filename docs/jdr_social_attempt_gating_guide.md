# JDR runtime guide — social attempt gating

## Purpose

Some player lines are not simple NPC prompts.
They are **attempts** that the MJ should mediate before the world commits to an answer.

Typical cases:

- questioning a prisoner for a secret,
- persuading a guard,
- bargaining for leverage,
- intimidating a witness,
- trying to extract information that is hidden, resisted, or risky.

## Design rule

The pipeline should be:

`player expression -> arbitration -> possible roll request -> resolution -> NPC/world answer`

not:

`player expression -> immediate NPC answer`

## What this pass adds

The runtime now detects a bounded subset of social or information-seeking attempts in:

- `declared_intent`
- and some `roleplay_utterance` lines

When detected, the arbitration decision can expose:

- `status = requires_resolution`
- `mediationKind = social_attempt` or `social_information_attempt`
- `npcResponsePolicy = await_arbitration`
- a suggested bounded roll

## Table philosophy

This does **not** make speech private.
The whole table still hears the line by default.

What changes is only this:

- the target does not automatically answer as though the attempt already succeeded,
- the MJ/runtime gets a chance to arbitrate first.

## Current limits

This pass is intentionally conservative.
It does not claim to solve the whole social layer.

Still partial:

- nuanced deception trees,
- credibility by prior fiction,
- faction reputation,
- coercion fallout,
- partial truths and false confessions,
- full social stance modeling.


A successful NPC reply should therefore happen only **after** arbitration, not before the target answers as if the attempt had already worked.
