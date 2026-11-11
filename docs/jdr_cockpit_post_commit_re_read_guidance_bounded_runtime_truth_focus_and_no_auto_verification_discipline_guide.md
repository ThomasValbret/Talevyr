# JDR cockpit post-commit re-read guidance, bounded runtime truth focus, and no-auto-verification discipline guide

## Goal

After an explicit cockpit commit, the operator should know what to re-read first in the current runtime truth.
This pass adds bounded guidance for that reread.

It does **not** auto-verify runtime health, and it does **not** claim that commit implies success.

## What changed

### 1. New bounded post-commit reread truth

The operator cockpit now exposes `postCommitRereadDiscipline` and `postCommitRereadRows`.

The guidance stays deliberately small:

- re-read the current operator snapshot first,
- then re-read the affected role rows,
- then, if useful, re-read runtime reachability or model truth for the touched slots.

### 2. Current runtime truth remains authoritative

The new guidance does not synthesize a success verdict.
It points the operator back to the already-existing runtime truth layers.

### 3. No auto-verification

This pass explicitly blocks any misleading interpretation such as:

- “the system has verified that the commit worked”,
- “runtime health is now good”,
- or “this commit succeeded live”.

The discipline remains: **manual reread only**.

## What this pass does not do

- no automatic runtime verification,
- no success badge,
- no health guarantee,
- no table-facing leak,
- no monitoring console.
