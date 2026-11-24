# v207 — installer npm network retry and manager failure diagnostics pass report

## Summary

This pass debugs a real installer failure mode visible in the Linux manager log:

- frontend dependency restore failing on transient npm registry/network errors such as `ECONNRESET`
- the manager showing the raw failure but not yet adding a clear repo-local diagnostic hint

The pass stays bounded:

- no packaging rewrite
- no fake offline installer story
- no change to launch/runtime semantics
- no opportunistic UI redesign of the manager

It adds real retry behavior for frontend dependency restore and a clearer manager-side failure hint when the same transient network signatures still defeat the install.

## What changed

### 1. Linux installer now retries transient npm dependency failures

`qa/linux/Install-LangSuite.sh` now adds a bounded retry corridor for frontend dependency restore:

- `install_frontend_dependencies_with_retry`
- transient network signature detection
- npm fetch retry flags
- `npm cache verify` between attempts
- final actionable hint if retries are exhausted

The installer still keeps honest behavior:

- non-network failures are **not** retried blindly
- it still fails hard if the frontend restore remains broken
- it does not pretend to support a full offline install

### 2. Windows installer receives the same bounded hardening

`qa/windows/Install-LangSuite.ps1` now mirrors the same logic:

- `Invoke-NpmDependencyInstallWithRetry`
- transient npm network signature detection
- bounded retry count
- `npm cache verify`
- final actionable hint on repeated network failure

This keeps cross-platform QA parity instead of fixing Linux only.

### 3. Manager now surfaces a clearer hint in the activity log

`qa/launcher_core.py` now detects the same transient npm network failure signatures in captured script output.

If an install still exits non-zero with that signature, the manager appends a clear hint explaining that:

- the installer already retried automatically,
- the remaining likely issue is npm registry/proxy/network reachability,
- and a hard reset with clean npm cache may help if local cache state is corrupted.

So the manager no longer only dumps the raw npm failure.

### 4. QA README notes updated

`qa/linux/README.md` and `qa/windows/README.md` now state that the installers retry transient npm registry/network failures during frontend dependency restore before surfacing a hard failure.

## Files changed

- `qa/linux/Install-LangSuite.sh`
- `qa/windows/Install-LangSuite.ps1`
- `qa/launcher_core.py`
- `qa/linux/README.md`
- `qa/windows/README.md`
- `tests/test_v207_installer_npm_retry_and_manager_network_hint.py`
- `docs/jdr_installer_npm_network_retry_and_manager_failure_diagnostics_guide.md`
- `docs/jdr_lab_notebook.md`
- `v207_installer_npm_network_retry_and_manager_failure_diagnostics_pass_report.md`

## Validation

### Shell / Python syntax

Passed:

- `bash -n qa/linux/Install-LangSuite.sh`
- `python -m py_compile qa/launcher_core.py`

### Targeted installer/network diagnostics tests

Passed:

- `pytest -q tests/test_v207_installer_npm_retry_and_manager_network_hint.py`

Result:

- `3 passed`

### Cross-platform launcher / installer regression block

Passed:

- `pytest -q tests/test_v95_cross_platform_launcher.py tests/test_v128_server_instance_and_installer.py`

Result:

- `11 passed`

## Honest note

The screenshot points to a real failure class, but it is still primarily a network/registry path problem rather than an application logic bug.

So this pass does **not** claim to “solve npm networking” in general.

What it does solve is the local repo-side weakness:

- installs were too brittle against transient fetch failures,
- and the manager log was too implicit once those failures happened.

After v207 the installer is more resilient, and when it still fails, it fails more legibly.
