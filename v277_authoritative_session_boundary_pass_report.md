# Graphwrite-RPG v277 — Authoritative Session Command Boundary & Representative Solo Gate

## Objective

v277 implements the next pass prescribed by the Graphwrite-RPG audit: make the main play corridor authoritative and idempotent before adding new narrative capabilities.

The pass is deliberately additive. It does **not** rewrite `branch_demo/engine.py`; existing game logic stays behind a new session authority boundary.

## Delivered

### 1. Authoritative session command boundary

New module: `branch_demo/session_authority.py`.

The protected command envelope is represented over HTTP by:

- `X-Table-Capability`: opaque session capability;
- `X-Command-Id`: stable idempotency key;
- `X-Expected-Revision`: optimistic concurrency revision.

Protected v277 mutations:

- submit action;
- submit reaction;
- resolve/request rolls;
- arbitrate intent;
- clarification skip vote;
- skip turn;
- advance AI;
- continue conversation;
- save session.

A command acquires a short durable session lease, runs existing engine logic, then commits one new revision. A stale revision returns an explicit conflict instead of silently overwriting another client.

### 2. Additive SQLite authority ledger

`db/database.py` now adds to `sessions`:

- `revision`;
- `active_command_id`;
- `active_command_started_at`.

And creates:

- `session_commands`;
- `session_events`;
- `provider_effects`;
- `session_capabilities`.

The migration remains additive for existing SQLite databases.

### 3. Idempotence and failure containment

`session_commands` stores the pre-command workspace snapshot and the completed result.

- completed duplicate `commandId` returns the cached semantic result and does not reapply the game mutation;
- stale revisions fail with HTTP 409;
- a provider/handler failure restores the pre-command workspace state;
- the same failed command may be retried at the unchanged revision;
- `provider_effects` records attempts and terminal status for effect-bearing commands;
- abandoned command leases are recoverable after the lease timeout.

This is intentionally a minimal durable-effect ledger, not full event sourcing and not a Temporal-style workflow dependency.

### 4. Session capabilities and least-authority actor binding

- Bootstrap issues an **operator capability**.
- Lobby join issues a **player capability** bound to the joined seat and actor.
- Manager-code authorization can mint a new operator capability.
- Tokens are returned once and stored server-side only as SHA-256 token hashes.
- Player capabilities cannot claim another `actorId` or `seatId` in protected commands.
- Canonical session reads require operator authority.
- Player views require an authorized player/operator capability.

The old direct-route behavior exists only with the explicit local compatibility environment flag:

```text
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=1
```

It is disabled by default and is used only to keep historical regression tests executable while the remaining legacy routes are migrated incrementally.

### 5. Public/player secrecy tightened

The public lobby projection no longer exposes:

- `joinCode`;
- `managerCode`;
- code-bearing table/player URLs.

The player projection remains redacted and now sits behind capability validation.

The table frontend:

- stores its opaque player capability locally;
- automatically sends capability, command id and expected revision;
- removes `joinCode` / `code` from the browser URL immediately after successful join.

The host frontend similarly stores and reuses its operator capability and can re-authorize with the manager code when necessary.

### 6. Representative v277 gate

New test suite:

`tests/test_v277_authoritative_session_boundary.py`

It verifies, with compatibility mode disabled:

1. public lobby redaction;
2. canonical-read denial without operator capability;
3. player-view authorization;
4. actor spoofing rejection;
5. idempotent duplicate command;
6. stale-revision conflict;
7. concurrent commands: one commit, one explicit conflict, no silent overwrite;
8. injected provider failure -> rollback;
9. retry of the same `commandId` -> one committed effect;
10. 1 human + Bram + Sable + AI GM;
11. real v276 clarification loop;
12. behaviorally distinct Bram/Sable scripted provider outputs;
13. normal progression to at least round 5;
14. significant requested roll and resolution;
15. no private AI objectives in the human projection;
16. save to a new session;
17. resume from a fresh `TestClient` with persisted authority.

The long test uses a legitimate `sceneStats.clockTarget=12` profile so the scene does not resolve at the historical default clock of four before the fifth round. No runtime state is manually forced to reach round five.

### 7. Release gate split by maturity truth

`qa/run_jdr_release_gate.sh` now separates:

- historical v245–v276 contracts under the explicit trusted-local compatibility flag;
- v277 authoritative tests in a fresh process with compatibility disabled;
- the real uvicorn HTTP smoke, also with secure/default behavior.

This avoids making secure v277 behavior dependent on legacy test assumptions.

### 8. Product identity aligned

The new project name is reflected in the current product metadata:

- package: `graphwrite-rpg`;
- version: `0.2.77`;
- FastAPI title: `Graphwrite-RPG`;
- README: Graphwrite-RPG as primary product, legacy graph workbench secondary;
- host/player page titles and branding updated while retaining the historical Table Vivante name as lineage text.
- canonical `GraphwriteRPGLauncher.*` aliases added; legacy `LangSuiteLauncher.*` wrappers remain for compatibility.

`play.html` now correctly declares `lang="fr"`.

## Deliberate non-goals

As prescribed by the audit, v277 does not add:

- vector memory;
- a new rules family;
- voice/TTS;
- hosted identity/IAM;
- public Internet deployment claims;
- a new GM prompting strategy;
- swarm/multi-agent expansion;
- a full rewrite of `engine.py`;
- a complete SessionKernel extraction.

## Known limits after v277

v277 establishes the boundary for the main command corridor, not every historical mutation in the repository. Lobby/preparation and several older workbench/runtime routes still require later migration before any claim of hardened hosted multiplayer.

The provider effect ledger is deliberately minimal: it records durable intent/status and prevents double application through the command boundary, but it does not yet provide asynchronous resumable network calls after process death. That belongs to the next durability stage.

The compatibility flag is a migration aid. It must never be enabled for an untrusted LAN/Internet deployment.

## Acceptance evidence

Expected direct v277 gate:

```text
5 passed
```

Expected release gate structure:

```text
historical JDR contracts: trusted-local compatibility only
v277 authority suite: compatibility disabled
real uvicorn JDR smoke: compatibility disabled
```

See `docs/jdr_authoritative_session_boundary_guide.md` for the runtime contract and `CHANGELOG_v277_AUTHORITATIVE_SESSION_BOUNDARY.md` for the change list.

## Final validation actually executed

Final gate execution returned status `0` with:

```text
103 passed in 17.03s
5 passed in 8.15s
HTTP smoke:
  status: ok
  turns: 5
  sceneStatus: resolved
  progress: 4
  clockTarget: 4
```

Additional targeted compatibility/identity checks executed after the rename:

```text
v244 + v275 + v276: 12 passed
launcher v272 + cross-platform v95: 7 passed
```

The v277 representative test itself reaches round >= 5 with one human, Bram, Sable and the AI GM before performing the explicit roll/save/resume checks.

## File-level delta from the received v276 archive

Added:

```text
CHANGELOG_v277_AUTHORITATIVE_SESSION_BOUNDARY.md
GraphwriteRPGLauncher.bat
GraphwriteRPGLauncher.py
GraphwriteRPGLauncher.pyw
GraphwriteRPGLauncher.sh
branch_demo/session_authority.py
docs/jdr_authoritative_session_boundary_guide.md
tests/test_v277_authoritative_session_boundary.py
v277_authoritative_session_boundary_pass_report.md
```

Modified:

```text
branch_demo/engine.py
branch_demo/router.py
branch_demo_static/play-assets/play.js
branch_demo_static/play-assets/table.js
branch_demo_static/play.html
branch_demo_static/table.html
db/database.py
docs/jdr_lab_notebook.md
main.py
pyproject.toml
qa/browser_launcher.py
qa/jdr_game_loop_smoke_client.py
qa/launcher_core.py
qa/run_jdr_release_gate.sh
readme.md
```

No source file from v276 was removed.
