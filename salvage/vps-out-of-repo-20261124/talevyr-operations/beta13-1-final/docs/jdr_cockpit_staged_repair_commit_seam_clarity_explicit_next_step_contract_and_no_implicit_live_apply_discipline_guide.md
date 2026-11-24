# JDR cockpit staged-repair commit seam clarity, explicit next-step contract, and no-implicit-live-apply discipline guide

## Goal

After v226–v229, the MJ cockpit could already show:

- bounded staged repair actions,
- warning-delta previews,
- role/pressure redistribution glimpses,
- and operator effort/value hints.

What remained weaker was the **commit seam itself**.

The cockpit could tell the operator:

- what a staged repair is,
- why it might help,
- and how it ranks,

but it was still too easy to lose sight of one crucial truth:

> staging a repair is not the same thing as committing it.

This pass makes that seam more explicit without turning the product into a deployment console.

## What changed

### 1. A bounded commit-seam layer now exists in the cockpit

The cockpit now exposes a dedicated `commitSeam` truth layer.

It does not simulate runtime.
It does not perform apply.
It does not claim success.

It only clarifies:

- that the repair is still merely staged,
- that nothing live has changed yet,
- and what the next explicit operator step still is.

### 2. Each staged repair now carries an explicit next-step contract

For each staged repair, the cockpit can now show:

- current staged state,
- next-step band,
- short next-step summary,
- workshop-side explicit next step,
- live/runtime-side explicit next step.

That means the operator no longer has to infer the difference between:

- “I staged a routing patch in the workshop”,
- “I saved / launched the workshop config”,
- and “I explicitly applied runtime changes in live regie”.

### 3. The discipline stays anti-implicit

The pass adds explicit guards such as:

- `stageDoesNotCommit`
- `nothingLiveChangedYet`
- `saveOrApplyStillRequired`
- `implicitLiveApplyBlocked`
- `noCommitGuarantee`

The branch therefore remains truthful:

- no stage action silently becomes a live apply,
- no preview silently becomes a commit,
- no operator hint silently becomes a runtime mutation.

### 4. The cockpit can now phrase the next step differently by operator context

The same staged repair can now surface different explicit next-step labels depending on where it is being handled:

- **workshop / launch side**:
  - save or launch explicitly to commit
- **live regie side**:
  - apply AI runtime changes explicitly to commit

This is still the same bounded truth layer.
It is not two separate repair systems.
It is one staged repair seam, phrased clearly for the current cockpit context.

## What this pass does not do

This pass does **not**:

- auto-apply anything,
- simulate runtime success after commit,
- promise that a commit will fix the issue,
- add deployment telemetry,
- add table-facing chatter,
- or leak cockpit state into ordinary play.

## Why this matters

Once the cockpit gains staged repairs and repair previews, the most misleading failure mode is no longer “there is no repair path”.
It is:

> the operator starts to read “staged”, “previewed”, and “priority-ranked” as if that meant “already committed”.

This pass prevents that drift.

It keeps the cockpit readable while preserving a hard truth boundary:

- staged repair,
- previewed repair,
- ranked repair,
- and committed runtime change

are **not the same thing**.
