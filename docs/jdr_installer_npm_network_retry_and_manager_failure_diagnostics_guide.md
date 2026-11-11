# JDR — installer npm network retry and manager failure diagnostics guide

## Goal

A real Linux-manager screenshot exposed a concrete failure mode:

- backend dependencies installed successfully,
- frontend dependency restore hit npm registry/network errors (`ECONNRESET`),
- and the manager activity log showed the raw failure but not enough local guidance.

This pass does not invent a fake offline installer.
It hardens the existing local installer-manager layer against **transient** npm fetch failures and makes repeated failure more legible in the manager log.

## What v207 does

## 1. Retry only the right failure class

The installers now distinguish between:

- **transient npm network failures**
- and ordinary install failures such as lockfile mismatch, package errors, or other deterministic breakage.

Only the transient network class is retried.

That keeps the behavior honest:

- network blips get another chance,
- structural package problems still fail fast.

## 2. Bound the retry corridor

The retry logic is intentionally small:

- bounded number of attempts
- npm fetch retry flags
- `npm cache verify` between attempts
- short sleep/backoff

This is not a generic installer framework.
It is only enough hardening to stop obvious transient npm fetch failures from killing an otherwise healthy install immediately.

## 3. Keep the frontend dependency restore truthful

The pass does **not** replace `npm ci` with a looser silent fallback when a lockfile exists.

Instead it keeps the same basic truth:

- lockfile present → deterministic dependency restore path
- no lockfile → install path

The improvement is resilience around that path, not a silent change of dependency policy.

## 4. Surface a clearer manager hint

The Tkinter manager now recognizes the same transient npm-network signatures in captured log output.

If the install still fails after retry, the activity log adds a repo-local hint:

- retries were already attempted,
- remaining likely causes are registry/proxy/network reachability,
- and a hard reset with clean npm cache may help when local npm cache state is bad.

That means the manager no longer leaves the user with only raw npm stderr.

## Surfaces changed

### Linux

`qa/linux/Install-LangSuite.sh` now includes:

- `is_npm_transient_network_error`
- `run_npm_dependency_install`
- `install_frontend_dependencies_with_retry`

### Windows

`qa/windows/Install-LangSuite.ps1` now includes:

- `Test-NpmTransientNetworkFailure`
- `Invoke-NpmDependencyInstallWithRetry`

### Manager

`qa/launcher_core.py` now includes:

- `looks_like_transient_npm_network_failure`
- post-failure hint injection in the manager worker log path

## What this pass does not do

This pass does **not**:

- guarantee install success without internet,
- replace npm registry/proxy troubleshooting,
- package frontend dependencies locally,
- add a full dependency mirror strategy,
- or redesign the manager UI.

## Why this matters

Before v207, a temporary npm fetch hiccup could look too similar to a hard installer break.

After v207:

- transient failures get retried automatically,
- repeated failure is still surfaced honestly,
- and the manager tells the user what class of problem likely remains.

So the installer-manager layer becomes more operational without pretending to be broader than it is.


## Follow-up after v207

v207 handles the **transient fetch** case better.

A later bounded follow-up adds a separate **Emergency npm repair** module for cases where the local npm/project state itself needs stronger cleanup.

That follow-up is intentionally separate so the ordinary installer remains narrow while emergency repair can still be explicit.
