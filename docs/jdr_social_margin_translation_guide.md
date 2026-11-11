# JDR runtime guide — social margin translation

This pass adds a **lightweight social margin translation** layer on top of the existing social opposed resolution kernel.

The purpose is not to simulate every NPC deeply.
It is to give the GM stack a small, usable fiction output after a social opposition resolves.

## Why this layer exists

An opposed social result should not stop at:

- success
- mixed success
- failure

The GM still needs to know what kind of answer the world can now produce.

Examples:

- partial reveal
- guarded reveal
- plausible buy-in
- skeptical pushback
- resentful compliance
- defiance or alert
- narrow concession
- counter-pressure

## What is now exposed

Successful or failed social resolutions may now include:

- `lastResolution.socialResolution.narrativeTranslation`
- `lastResolution.resolutionOutcome.socialNarrative`

The translation currently keeps a small bounded schema:

- `responseShape`
- `informationYield`
- `complianceLevel`
- `resistanceMode`
- `counterPressure`
- `gmHandle`
- `worldResponseConstraint`
- `promptCue`

## Design goal

This is **not** full NPC simulation.

It only answers a practical table question:

> now that the social opposition resolved, what kind of response should the GM or NPC produce?

## Typical examples

### Information extraction

A mixed result may suggest:

- `responseShape = partial_reveal`
- `informationYield = partial`
- `counterPressure = demand_price` or `withhold_or_blur`

So the world can yield one useful fact without collapsing fully.

### Deception

A mixed result may suggest:

- `responseShape = provisional_buy_in`
- `counterPressure = skeptical_follow_up`

So the lie lands temporarily, but the target pushes for proof.

### Intimidation

A success may suggest:

- `responseShape = fearful_compliance`

While a mixed result may instead become:

- `responseShape = resentful_compliance`

So the target yields now, but the emotional cost stays visible.

## Why it stays lightweight

The translation depends mainly on:

- the opposed band / margin,
- the attempt subtype,
- the lightweight social posture already present.

It does **not** require:

- deep per-NPC planning,
- rich psychological simulation,
- large memory updates for every figurant.

## Core invariant

The rules still decide **whether** the attempt lands.

This layer only helps decide **how the world should answer once the result is known**.
