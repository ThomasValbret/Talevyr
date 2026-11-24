# JDR MJ cockpit staged-repair preview truth, warning-delta preview, and no-fake-outcome-guarantee discipline guide

## Goal

This pass tightens the MJ cockpit write-back seam.

The branch already supported:

- bounded cockpit warnings,
- bounded staged repair actions,
- and explicit write-back discipline.

What was still missing was a truthful way to answer:

- "What is this staged repair supposed to improve?"
- and "What would likely get better or worse if I stage this routing repair?"

without pretending to guarantee the runtime outcome.

## What changed

### 1. The cockpit now exposes a bounded staged-repair preview

Each staged routing repair can now carry a preview built from the **current cockpit truth only**.

This preview stays deliberately narrow:

- it compares bounded warning sets before and after the staged patch,
- it shows likely resolved warning codes,
- it shows likely introduced warning codes,
- and it summarizes the expected warning-count movement.

It does **not** claim that the runtime will certainly behave that way after apply.

### 2. Preview discipline is explicit

The cockpit now exposes a dedicated `repairPreviewDiscipline` with the following truth boundary:

- warning-delta preview only,
- current-truth only,
- runtime apply not implied,
- no outcome guarantee.

This matters because a staged routing repair can change:

- concentration,
- fallback thinness,
- table-facing fragility,
- or manual-routing fragility

at the level of the current operator snapshot,

but the branch still refuses to pretend that such a preview is the same thing as a successful runtime correction.

### 3. `/play` shows the preview only in cockpit surfaces

The play shell now adds bounded preview panels for:

- the setup-side AI director workshop,
- and the live MJ/regie cockpit.

These panels are still operator-facing only.
They do not leak into the ordinary table/player surfaces.

### 4. The preview is computed both backend-side and frontend-side where needed

- backend-side, `operatorCockpit` now carries `repairPreviewDiscipline` and `repairPreviews`,
- frontend-side, the setup/workshop can still compute the same bounded preview locally for not-yet-launched staged routing.

This keeps the setup workshop useful without inventing a new runtime channel.

## What this pass does not do

This pass does **not**:

- auto-apply the repair,
- guarantee that the predicted warning delta will become reality,
- create live metrics,
- benchmark providers,
- or expose cockpit preview language on the table surface.

It is a bounded operator preview pass, not a runtime promise layer.

## Why this matters

Before this pass, the cockpit could say:

- "here is a fragile mapping"
- and "here is one staged repair"

but not yet:

- "this staged repair likely reduces these warnings"
- or "this repair may trade one warning for another"

Now the operator can reason one step further without the branch faking certainty.
