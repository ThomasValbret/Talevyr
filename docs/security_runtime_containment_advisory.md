# LSA-2026-001 — Pre-auth authored-code execution in the in-app runner

## Status

- Affected package: `jdr_v272_native_tkinter_launcher_restore.tar.gz`
- Source SHA-256: `b07cd434cd2764c506df7d6c8b6e11a7ced5f3ee84115c0015ca93dacbaeca3c`
- Severity: critical when reachable by an untrusted client
- Classification: CWE-94, CWE-306, CWE-346
- Contextual CVSS v3.1: 9.8 (`AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H`)

This is evidence of a product vulnerability, not evidence that the archive was modified by an attacker or that exploitation occurred.

## Verified chain

1. `/api/ws/run/{session_id}` accepted a WebSocket without authentication, ownership, or Origin validation.
2. The client supplied a `GraphPayload` containing a `python_function` tool.
3. `_extract_and_load_graph()` compiled and extracted generated Python, then imported `tools.py`.
4. The template executed the complete authored module source with `exec(...)` during import.
5. A top-level side effect ran before the graph needed to be valid or the tool called.

The affected direct launcher and Docker command bound to `0.0.0.0`. Normal manager scripts used loopback, reducing direct network exposure but not preventing hostile browser origins from targeting localhost.

## Safe proof

Before repair, a non-networked proof wrote only a fixed `/tmp` marker:

```text
proof_exists True
proof_text authored code executed during tools import
later_graph_result ValueError: Function must have a docstring if description not provided.
```

After repair:

```text
authorization_result unsandboxed_custom_code_disabled
proof_exists False
```

Execution therefore preceded the later graph error.

## Root causes

- AST parsing checked syntax and found a function name but did not contain module behavior.
- Client-authored shell arming was treated as authority to affect the server host.
- WebSocket Origin was unchecked; HTTP CORS does not protect WebSockets.
- public-bind launch modes coexisted with a host-code runner and no real authentication.

## Excision and viable replacement

Dynamic `exec` and its namespace machinery were removed. `core/compiler.py` now normalizes custom Python before generation:

- exactly one top-level function;
- no top-level executable statements;
- no decorators;
- literal defaults only;
- restricted non-executable annotations;
- top-level imports moved into the function body;
- function renamed to the validated tool identifier;
- docstring inserted when absent;
- normalized function rendered directly in generated Python.

The function body remains powerful when intentionally called. In-app execution is therefore independently blocked unless the backend operator sets `LANGSUITE_ALLOW_UNSANDBOXED_CUSTOM_CODE=1`. Shell/filesystem mutation requires `LANGSUITE_ALLOW_HOST_MUTATION=1`. Graph data cannot grant either permission. Compile/export remains available.

The authorization check runs in preflight and again immediately before compile/import. WebSockets accept loopback origins or exact origins configured through `LANGSUITE_ALLOWED_ORIGINS`; origin-less clients must be loopback. Direct execution defaults to `127.0.0.1`, wildcard CORS is removed, and reload is off by default.

## Regression proof

Dedicated tests verify import-before-execution blocking, compiler rejection of side effects/decorators/executable defaults/multiple functions, absence of generated `exec`, lazy import placement, separation of graph arming from server authority, hostile-Origin rejection, loopback usability, local-first bind, and removal of wildcard CORS.

Focused result after excision: `48 passed, 1 skipped, 1 warning`.

## Residual deployment boundary

This remains a local/internal prototype. Operator-enabled custom Python or `python_repl` still runs without OS sandboxing. Origin validation is not authentication. Project/session/artifact APIs lack user/tenant/RBAC enforcement. Do not publish the Docker/backend to an untrusted network until real authentication, per-resource authorization, secure sessions/CSRF controls, audit logs, throttling, and isolated runtime workers exist.

## Forensic interpretation

The archive scan found no public raw IP, tunnel endpoint, native executable, symlink/hardlink/device, reverse-shell marker, encoded PowerShell, miner, or suspicious downloader. Literal IPs were only `127.0.0.1` and `0.0.0.0`; one benign fixture contained `def x(): return 1`.

The archive did include 308 `.pyc` files, pytest cache, generated static output, and a 235 MB malformed SQLite database despite ignore rules. That is serious packaging/data-integrity debt, but does not establish malicious provenance.

