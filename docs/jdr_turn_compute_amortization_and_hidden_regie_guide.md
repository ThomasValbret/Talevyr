# JDR v268 — Turn compute amortization and hidden regie

## Intent

The table should not feel like a form waiting for a monolithic LLM response. Heavy generation can happen before play, potentially for a long time if the players agree. Once the game is live, computation should be distributed in small slices between visible table outputs.

This pass also clarifies that NPC propagation, rumor movement, and credibility updates were not removed from the game. They remain active backstage systems; they are simply hidden from the main player-facing narrative feed by default.

## New runtime surfaces

### `turnComputation`

Stored on session state:

```text
state.turnComputation.version = turn_compute_amortization_v1
```

It contains:

- queued backstage jobs;
- completed slices;
- visible narrative pulses;
- a pacing policy;
- an event log.

The runtime is exposed through:

- `turnLoop.turnComputation`;
- `/view`;
- `/sync`.

### `hiddenRegie`

A compact ledger is built from runtime history and current NPC frames:

```text
hidden_regie_ledger_v1
```

It tracks NPC events such as:

- relation propagation;
- rumor spread;
- witness credibility;
- rumor contamination;
- dynamic credibility pressure.

These entries remain available inside the collapsed technical regie, but are not shown in the central `Récit de table` unless converted into actual fiction by the MJ.

## Pacing contract

The new policy separates two regimes.

### Before play

```text
preGameGeneration.mode = long_preparation_allowed
```

Meaning: long generation is legitimate before the game starts if the table accepts it. Running local models for a long time is not treated as a failure by itself.

### During play

```text
liveTurnComputation.mode = amortized_between_table_outputs
```

Meaning: the runtime queues small backstage jobs after player speech/actions and advances them in short slices on table refreshes or immediate post-action ticks.

Backstage jobs include:

- NPC shadow propagation;
- credibility reweighting;
- memory warmup for the next turn;
- next beat seed preparation.

A visible MJ pulse can be emitted occasionally so players see the world breathe while hidden computation proceeds.

## UI changes

The setup screen now exposes:

- accepted preparation time before game;
- target visible wait per turn;
- live computation slice duration.

The live table keeps the central narrative clean, while the collapsed **Afficher la régie technique** block shows:

- queued/completed turn-compute slices;
- accepted pre-game preparation budget;
- hidden NPC regie counts.

## Non-goals

This is not yet a distributed job queue, token-level turn streaming, or GPU telemetry. It is the runtime contract needed before those can be safely wired.
