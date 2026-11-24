# JDR — GM multi-front scene-window continuity, payoff-echo damping, and soft output calibration

## Goal

Keep backstage GM prep useful when several fronts remain active across the same scene window, while avoiding two familiar failures:
- replaying a payoff the table already clearly perceived as if it were new again,
- over-contracting the GM output until it becomes stiff or lifeless.

The v174 layer therefore adds three bounded surfaces:
- `gmPrepRuntime.sceneWindowContinuity`
- `gmPrepRuntime.payoffEchoDamping`
- `gmPrepRuntime.tableInfoStatus`

## Design rule

The GM should not have to recompute multi-front continuity from scratch every beat.
The memory layer should carry:
- which front is dominant now,
- which support fronts remain backstage,
- which payoffs were already truly perceived by the table,
- and how tightly the visible output should be compressed.

This is a **memory-first economy layer**, not a new heavy planner.

## Core additions

### 1. Multi-front scene-window continuity

`sceneWindowContinuity` keeps a compact view of the active scene window:
- dominant front
- support fronts
- carry mode
- recent window keys
- continuity summary

The visible GM output should usually expose only the dominant front.
Support fronts remain backstage unless they change immediate player agency.

### 2. Payoff-echo damping

`payoffEchoDamping` guards against a common waste pattern:
- a payoff was already perceived,
- but a later seed tries to re-enter as if still latent,
- which bloats the GM prep and weakens the dramatic rhythm.

The runtime now records when a seed is damped because it overlaps with a recently perceived payoff.
That payoff may still return as continuity, but not as fake novelty.

### 3. Soft output calibration

`tableInfoStatus` plus `pipeline.tableOutput.outputCalibration` let the GM output stay adaptive:
- tighter when the table is overloaded or information-poor,
- softer when the table is informed and the scene can breathe,
- but never fully rigid.

The point is not to lock every output into the same mold.
The point is to prevent overload while preserving living scene texture.

## Prompt-kit additions

`gmSystemPromptKit` now includes:
- `multiFrontWindowRules`
- `payoffEchoDampingRules`
- `outputCalibrationRules`

These rules tell the hidden prep layer to:
- reuse scene-window memory before inventing new structure,
- damp false payoff returns,
- and calibrate visible output by overload plus actual table information status.

## MJ-facing cue

A new cue card is exposed:
- `clarity_pulse`

Its role is simple:
keep one dominant pressure, one visible consequence, and one playable handle,
while leaving support fronts backstage.

## What this layer is not

It is not:
- a full dramatic simulator of all fronts at once,
- a hard output formatter,
- or a guarantee that every remembered payoff must vanish from the foreground.

It is a compact guardrail so continuity stays rich without becoming noisy.
