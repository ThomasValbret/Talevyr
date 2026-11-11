# JDR runtime fault containment, role fallback ladders, output validation, and no-hard-stop play continuity guide

## Goal

This pass makes the runtime survive ordinary LLM failure without pretending that all failures are equal or fully recoverable.

The guiding rule is now explicit:

- LLMs provide richness,
- runtime/backend provide survival.

So when a covered role fails, the branch may lose richness, but it should still keep the table moving with a playable next state.

## Covered roles in this pass

The bounded fallback ladders now cover the most continuity-relevant generated roles:

- `gm_presenter`
- `narrator`
- `npc_director`
- `companion_director`

`rules_arbiter` also receives a lighter containment path because it sits directly upstream of `gm_presenter`.

## What changed

### 1. Output is no longer trusted raw

Provider output is now normalized and validated before it is allowed to drive table-facing text.

The runtime now rejects or repairs obvious unusable states such as:

- empty / near-empty output,
- fenced JSON or structure dumps,
- prompt echo,
- hidden-prep leakage,
- wrong-role shape,
- overly long noisy fallback text.

### 2. Role ladders are bounded and inspectable

The pass does not add unlimited retries.

For covered roles, the ladder is now small and explicit:

1. normal attempt,
2. repair / normalize if possible,
3. one bounded retry on the same slot with a tighter prompt,
4. fallback to another configured slot if one exists,
5. fallback to a simplified deterministic output.

The final step depends on the role:

- `gm_presenter` → minimum continuity output,
- `narrator` → narrator frame may be dropped,
- `npc_director` / `companion_director` → deterministic actor line.

### 3. One role no longer poisons the whole turn automatically

`rules_arbiter` and `narrator` can now fail locally without forcing the whole GM turn to abort.

That means:

- rules notes can be omitted,
- narrator framing can be omitted,
- the GM presenter can still try to produce the table-facing text,
- and if that still fails, the runtime can still emit a minimum continuity output.

### 4. The runtime now preserves a last playable continuity anchor

Before rich GM output is attempted, the runtime stores a compact continuity anchor built from the current turn state:

- world / scenario,
- actor,
- action,
- objective,
- danger,
- outcome,
- guidance.

This anchor is intentionally small.
It is not a new save/load system.
It only exists so fallback text can continue the same playable situation instead of crashing into silence.

### 5. Minimum continuity output is now a first-class fallback

When `gm_presenter` cannot produce usable text through any covered ladder stage, the runtime can now still emit a bounded continuity output that states:

- what just happened,
- what pressure remains active,
- what objective remains in play,
- and what the table does next.

This text is deliberately flatter than nominal GM output.
It is a continuity tool, not a disguised success state.

### 6. Degradation is now signaled in hidden/regie surfaces

The session state now keeps a bounded `runtimeFaultContainment` register.

It stores:

- recent per-role recovery/degradation events,
- the last playable continuity anchor,
- the last playable table output,
- and the last recovery/degradation marker.

This signal is intended for regie/debug truth, not for polluting the normal table surface.

## Important truth boundary

This pass does **not** do the following:

- no claim that every provider error is recoverable,
- no infinite retry,
- no self-healing orchestration framework,
- no dynamic benchmark-based slot optimizer,
- no promise that degraded output matches nominal quality,
- no fake provider parity.

## Why this matters

Before this pass, a fragile provider answer could still leak directly into the table-facing path or collapse the turn into a single hard fallback.

After this pass, the covered roles are more explicitly treated as:

- useful when they work,
- containable when they fail,
- and replaceable by smaller truthful outputs when continuity matters more than richness.
