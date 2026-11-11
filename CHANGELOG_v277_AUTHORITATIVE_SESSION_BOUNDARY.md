# Graphwrite-RPG v277

## Authoritative Session Command Boundary & Representative Solo Gate

### Added

- `branch_demo/session_authority.py`.
- SQLite `sessions.revision` and active-command lease fields.
- `session_commands`, `session_events`, `provider_effects`, `session_capabilities`.
- Opaque player/operator session capabilities.
- Manager-code -> operator-capability authorization endpoint.
- Revision/idempotency headers for protected play mutations.
- Operator authority diagnostics endpoint.
- v277 secure representative test suite.
- round-5 `1 human + 2 AI PCs + AI GM` release corridor.

### Changed

- Main play mutations now pass through the authoritative command service.
- Canonical session reads and player views now enforce session authority by default.
- Lobby projection redacts join/manager credentials and code-bearing URLs.
- Player/host frontends persist opaque capabilities and revisions.
- Player join removes join codes from the browser URL after successful authorization.
- Historical test compatibility is explicit via `GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=1`; default remains secure.
- JDR release gate separates legacy contracts from v277 authority contracts.
- Product metadata renamed to Graphwrite-RPG `0.2.77`.
- Added canonical `GraphwriteRPGLauncher.*` aliases while retaining legacy launcher compatibility.
- `play.html` language metadata changed to French.

### Fixed

- Silent lost-update class for commands routed through the v277 boundary.
- Duplicate command reapplication for completed authoritative commands.
- Player actor spoofing on protected play mutations.
- Public lobby credential leakage.
- Unauthenticated canonical session reads in normal/default mode.
- Provider failure leaving a partially mutated workspace for v277 commands.

### Intentionally deferred

- complete migration of every legacy mutation;
- asynchronous crash-resumable provider execution;
- SessionKernel extraction;
- provider capability manifest;
- single-pass clarification refactor;
- long-campaign canonical fact/memory model;
- hosted multiplayer hardening.
