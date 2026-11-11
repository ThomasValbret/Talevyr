# JDR shared wait-texture policy, cross-surface nudge coherence, and no-dueling-wait-surfaces discipline guide

## Goal

This pass gives `/play` and `/table` one shared wait-texture policy.

The branch already knew:

- when a wait becomes perceptible,
- when a long wait may justify a bounded continuity nudge,
- how to keep that nudge short,
- and how to stop it from becoming rhythmic.

What was still missing was a truthful way to keep both surfaces from developing slightly different wait “voices”.

## What changed

### 1. Shared wait-texture policy

The branch now exposes a bounded `waitTexturePolicy` layer.

It defines:

- one shared hint-priority order,
- one shared line bank,
- one shared rule that prefers a **single active hint owner**,
- and one explicit rule against dueling wait surfaces.

### 2. Hint ownership is now explicit

The policy can resolve the current visible hint layer into one of three modes:

- `wait_surface_only`
- `continuity_watch_only`
- `micro_nudge_overlay`

This means the shell does not keep stacking:

- the base wait hint,
- plus a continuity warning,
- plus a micro-nudge,

when only one of them should currently carry the texture.

### 3. `/play` and `/table` now read from the same line bank

The micro-nudge line bank is no longer hard-coded independently in each surface.

Both surfaces now read the same shared policy catalog, so a given cause key and seed resolve to the same family of lines.

That does not force identical rendering chrome.
It only keeps the **wait texture** coherent.

### 4. The branch still stays light

This pass does **not** introduce:

- shared realtime cross-tab coordination,
- websocket ownership negotiation,
- global UX locking,
- or a monitoring console.

It stays a policy pass, not a synchronization subsystem.

## Design rule

When the branch is waiting, the table should perceive:

- one coherent texture,
- one active hint owner,
- and no accidental layering war between surfaces.

## Truth boundary

This pass improves coherence.
It does **not** claim that two simultaneously open clients now negotiate who speaks.

The branch only guarantees that they now follow the same bounded policy and draw from the same texture source.
