# JDR — GM front-indexed seed portfolio, shown/latent payoff rotation, and regime-specific scene contracts

## Goal

Strengthen the hidden MJ/regie layer without inflating the visible output.

This pass adds:
- a seed portfolio indexed by **active front + scene type**,
- a rotation discipline that treats **shown** payoffs differently from **latent** seeds,
- and stricter **scene-regime contracts** for inquiry, conflict, social pressure, and survival.

## Runtime surfaces

### `gmPrepRuntime.frontScenePortfolioIndex`
Backstage index keyed like `sceneType::frontSlug`.

### `gmPrepRuntime.payoffRotation`
Compact state for the currently selected primary seed:
- `primaryPayoffState`
- `primaryPayoffReason`
- `preferLatentNow`
- `avoidShownNow`

### `gmPrepRuntime.currentSceneTypeContract`
The regime contract selected for the current scene.

## Why shown and latent rotate differently

A shown payoff has already become visible at the table. It should cool down faster.
A latent payoff is still held in reserve. It can stay available longer without feeling repetitive.

## Regime-specific contracts

### Inquiry
Keep partial truth, access cost, and the next question.
Avoid full reveal and omniscient summary.

### Conflict
Keep pressure, position, and the next grip.
Avoid overlong tactical commentary and total front resolution.

### Social pressure
Keep social relay, relational cost, and the next contact.
Avoid instant consensus and faceless rumor summary.

### Survival
Keep scarcity, material cost, and the next maintenance move.
Avoid sudden abundance and free relief.

## Prompt kit additions

`promptDossier.gmSystemPromptKit` now includes:
- `sceneTypeContracts`
- `payoffRotationPolicy`

## Extra MJ cue

This pass adds `question_lock`.
The visible MJ output should end with **one pointed question**, not a branching menu.
