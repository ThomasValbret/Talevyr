# v208 — emergency npm repair user/root cleanup module pass report

## Summary

This pass adds a **real emergency npm repair module** for the repo-local installer-manager layer.

The trigger was practical:

- transient npm fetch failures were already handled better in v207,
- but there was still no single bounded tool to perform a stronger frontend/npm cleanup and restore path when the local npm state itself had become suspect,
- especially with an honest distinction between what can be done as a normal user and what can only be done when running as root.

So v208 adds a small emergency-repair corridor rather than bloating the regular installer.

## What changed

### 1. New Linux emergency repair script

Added:

- `qa/linux/EmergencyNpmRepair-LangSuite.sh`

This script now supports a bounded repo-local emergency flow:

- stop obvious LangSuite processes,
- remove project-local frontend state (`node_modules`, `dist`, `tsconfig.tsbuildinfo`),
- clean npm cache,
- optionally wipe user `~/.npm` cache/log state,
- reinstall frontend dependencies with the same bounded retry corridor,
- rebuild the frontend unless explicitly skipped.

It also distinguishes two scopes honestly:

- **user scope**: project cleanup + npm cache/user-state cleanup + frontend restore
- **root scope (Linux only)**: optional apt-based `nodejs` / `npm` reinstall with `--reinstall-system-node-npm`

This keeps the script useful in normal-user mode while still exposing a real “last mile” system repair path when the operator truly runs as root.

### 2. New Windows emergency repair script

Added:

- `qa/windows/EmergencyNpmRepair-LangSuite.ps1`

Windows gets the same repo-local emergency repair corridor for:

- project-local frontend cleanup,
- npm cache cleanup,
- optional user `~/.npm` state cleanup,
- frontend dependency restore with retry,
- optional rebuild.

This pass does **not** claim a Windows-wide package-manager reinstall story. It stays honest and local.

### 3. Manager integration

`qa/launcher_core.py` now includes:

- `NpmRepairOptions`
- `build_npm_repair_flags(...)`
- persistent manager prefs for emergency npm repair options
- a new manager action button: **Emergency npm repair**

The manager also exposes two relevant toggles:

- wipe user `~/.npm` cache/log state during npm repair
- attempt system node/npm reinstall when run as root (Linux / apt-based only)

### 4. README updates

The platform QA READMEs now document the emergency repair path and include explicit commands.

## Files changed

- `qa/linux/EmergencyNpmRepair-LangSuite.sh`
- `qa/windows/EmergencyNpmRepair-LangSuite.ps1`
- `qa/launcher_core.py`
- `qa/linux/README.md`
- `qa/windows/README.md`
- `tests/test_v208_emergency_npm_repair_module.py`
- `docs/jdr_installer_npm_network_retry_and_manager_failure_diagnostics_guide.md`
- `docs/jdr_installer_emergency_npm_repair_user_and_root_cleanup_module_guide.md`
- `docs/jdr_lab_notebook.md`
- `v208_emergency_npm_repair_user_and_root_cleanup_module_pass_report.md`

## Validation

### Shell / Python syntax

Passed:

- `bash -n qa/linux/EmergencyNpmRepair-LangSuite.sh qa/linux/Install-LangSuite.sh qa/linux/HardReset-LangSuite.sh qa/linux/Uninstall-LangSuite.sh`
- `python -m py_compile qa/launcher_core.py LangSuiteLauncher.py LangSuiteLauncher.pyw qa/LangSuiteLauncher.py qa/windows/launcher_shell.py`

### Targeted emergency-repair tests

Passed:

- `pytest -q tests/test_v208_emergency_npm_repair_module.py`

Result:

- `3 passed`

### Launcher / installer regression block

Passed:

- `pytest -q tests/test_v208_emergency_npm_repair_module.py tests/test_v207_installer_npm_retry_and_manager_network_hint.py tests/test_v95_cross_platform_launcher.py tests/test_v114_jdr_launcher_integration.py tests/test_v128_server_instance_and_installer.py`

Result:

- `18 passed`

## Honest note

This pass adds a real emergency tool, but it still does **not** pretend to own all npm/system package states everywhere.

What it honestly covers is:

- repo-local frontend cleanup,
- user npm cache/state cleanup,
- bounded frontend restore with retry,
- optional root-only apt reinstall on Linux.

So the result is a stronger emergency path for this repo, not a generic cross-distro Node installer framework.
