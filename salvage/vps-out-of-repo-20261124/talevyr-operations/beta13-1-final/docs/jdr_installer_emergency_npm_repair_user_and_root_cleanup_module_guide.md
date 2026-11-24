# JDR — installer emergency npm repair user/root cleanup module guide

## Goal

v207 made the installer less brittle against **transient npm network failures**.

The remaining operational weakness was different:

- sometimes the local frontend/npm state itself becomes suspicious,
- and the ordinary installer is not the right place to pile on more destructive cleanup behavior,
- yet the repo still needs a single truthful “emergency repair” entrypoint.

v208 adds that entrypoint.

## What the new module is for

The emergency npm repair module is for cases such as:

- broken or stale `node_modules`
- corrupted or misleading npm cache state
- repeated frontend restore failures after a hard reset
- a situation where a stronger cleanup + reinstall path is needed without manually chaining many commands every time

## What it does

## Linux

Script:

- `qa/linux/EmergencyNpmRepair-LangSuite.sh`

Baseline behavior:

- stop obvious LangSuite processes
- remove project-local frontend state
- clean npm cache
- reinstall frontend dependencies with retry
- rebuild the frontend unless skipped

Optional stronger behavior:

- `--wipe-user-npm-state`
  - removes user `~/.npm` cache/log state (`_cacache`, `_logs`, update-notifier marker)
- `--reinstall-system-node-npm`
  - **Linux only**
  - **root only**
  - apt-based reinstall of `nodejs` and `npm`

### User-scope command

```bash
./qa/linux/EmergencyNpmRepair-LangSuite.sh --wipe-user-npm-state
```

This is the normal-user emergency path.
It stays inside the repo + user npm state.

### Root-scope command

```bash
sudo ./qa/linux/EmergencyNpmRepair-LangSuite.sh --wipe-user-npm-state --reinstall-system-node-npm
```

This is the stronger Linux emergency path.
It is explicitly limited to apt-based environments and only runs when the operator is truly root.

## Windows

Script:

- `qa/windows/EmergencyNpmRepair-LangSuite.ps1`

Baseline behavior:

- stop obvious LangSuite processes
- remove project-local frontend state
- clean npm cache
- optionally wipe user `~/.npm` cache/log state
- reinstall frontend dependencies with retry
- rebuild the frontend unless skipped

### Windows command

```powershell
.\qa\windows\EmergencyNpmRepair-LangSuite.ps1 -WipeUserNpmState
```

## What this module does not claim

This module does **not** claim to be:

- a generic cross-distro Node installer
- a complete system package recovery framework
- a guaranteed no-network recovery path
- a broader DevOps/provisioning layer

It is a repo-local emergency tool with an honest Linux root-only extension for apt-based environments.

## Manager integration

The manager now exposes:

- an **Emergency npm repair** action
- a toggle for wiping user `~/.npm` state
- on Linux, a toggle for attempting a root-only apt reinstall of system `nodejs/npm`

So the same flow exists both:

- as scripts
- and in the local manager UI

## Design rule

The design rule of v208 is simple:

**keep routine install behavior narrow, and move stronger cleanup into an explicit emergency path.**

That avoids quietly making the regular installer more destructive while still giving the operator a real repair option when needed.
