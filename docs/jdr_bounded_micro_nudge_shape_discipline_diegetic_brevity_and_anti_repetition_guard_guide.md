# JDR bounded micro-nudge shape discipline, diegetic brevity, and anti-repetition guard guide

## Goal

This pass does **not** make continuity nudges more frequent.
It makes them **smaller, cleaner, and less repetitive** when v219 already says that one very light nudge could be justified.

The branch keeps the same doctrine:

- wait truth comes first,
- turn ownership stays explicit,
- no fake turn advance is allowed,
- and the table must not drift into a technical console.

## What changed

### 1. A new bounded micro-nudge shape layer exists

The branch now exposes a separate `microNudgeShapeTruth` layer.

This layer does not decide **whether** a continuity nudge is allowed in principle.
That remains the job of `continuityNudgeTruth`.

It only decides the **shape** of that nudge when it becomes eligible.

### 2. The branch now distinguishes four tiny shape states

- `none`
- `keep_wait_surface_only`
- `one_breath_diegetic_nudge`
- `withheld_repeat_guard`

This means:

- often, the ordinary wait surface is enough,
- sometimes, one very short diegetic line may appear,
- and when that same line would repeat too soon, the branch withholds it.

### 3. Brevity is explicit, not implied

The new layer now carries bounded shape rules such as:

- diegetic wording only,
- prefer brevity over explanation,
- short line budget,
- and anti-repetition guard.

This keeps the micro-nudge from turning into a mini status paragraph.

### 4. The shell now prefers a single short diegetic line over an explanatory repeat

When a continuity nudge is eligible, the shell may show one line such as:

- `La scène retient son souffle.`
- `Quelque chose reste en suspens.`

But it does **not** keep re-announcing that same line every tick.

If the same micro-nudge would repeat too soon, the shell simply falls back to the ordinary wait surface.

## Important truth boundary

This pass still does **not** do the following:

- no auto-advance of the turn,
- no fake proof that generation is nearly complete,
- no repeating “dramatic filler” loop,
- no LLM/provider/model naming on the normal table surface,
- no large narrative overlay pretending to hide latency.

The point is only to let the branch breathe a little better during long waits, without hardening the play surface.
