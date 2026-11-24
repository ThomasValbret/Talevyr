# Graphwrite-RPG v277 — authoritative session boundary guide

## Contract

A normal mutable play request must carry three independent pieces of authority/state:

```text
X-Table-Capability: <opaque token>
X-Command-Id: <stable unique command id>
X-Expected-Revision: <integer revision last observed by client>
```

A payload `actorId` is data, not authority. The capability binds a player to the seat/actor they actually joined.

## Capability lifecycle

### Host/operator

`POST /api/play/bootstrap` returns `operatorCapability` together with the new session.

An operator token has wildcard table scope. If it is lost, an authorized host can exchange the manager code at:

```text
POST /api/play/sessions/{session_id}/authorize-manager
```

### Player

A successful lobby join returns `playerCapability`, bound to the joined seat and actor.

The browser player surface stores the token in local storage per session and strips join credentials from the URL after joining.

### Storage

Raw opaque tokens are not stored in `session_capabilities`; only SHA-256 token hashes are persisted. Revocation is represented by the `revoked` field.

## Optimistic concurrency

Every protected command names the revision it was prepared against.

```text
client sees revision 17
→ sends command A expectedRevision=17
→ A commits revision 18
→ stale command B expectedRevision=17
→ HTTP 409, no overwrite
```

This is intentional. A visible conflict is safer than the previous last-writer-wins JSON overwrite.

## Idempotency

`X-Command-Id` identifies one logical command. If a client times out after the server committed and resends the same completed command id, Graphwrite-RPG returns the stored semantic result with:

```json
{"authority": {"duplicate": true}}
```

The game mutation is not reapplied.

Failed commands keep their command identity and attempt count. They may be retried at the same unchanged revision.

## Command lease and provider calls

v277 does not keep an SQLite write transaction open across an LLM/network call.

Instead:

1. `BEGIN IMMEDIATE` validates capability/revision and records a durable running command;
2. the session gets an `active_command_id` lease;
3. existing engine/provider code runs outside the SQLite transaction;
4. commit validates that the lease and revision are still owned;
5. revision increments once and a `session_event` is appended.

If the handler/provider raises, v277 restores the pre-command workspace snapshot and marks the command/effect failed.

If a process dies while holding the lease, a later command can recover an expired lease and restore the recorded pre-command snapshot. The default lease is 180 seconds.

## Protected corridor in v277

- action;
- reaction;
- roll request/resolve;
- intent arbitration;
- clarification skip vote;
- skip turn;
- AI advance;
- conversation continuation;
- save.

This list is intentionally narrower than the whole historical repository. It is the first strangler boundary around the main table runtime.

## Read authority

- canonical session state: operator only;
- player projection: player capability for that seat/actor, or operator;
- public lobby projection: public but redacted.

The public lobby does not return join/manager codes.

## Compatibility escape hatch

Historical tests can opt into the old local behavior with:

```bash
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=1
```

Do not set this flag on an untrusted LAN or Internet-facing server. The default is disabled.

## Diagnostics

Operator capability can read:

```text
GET /api/play/sessions/{session_id}/authority/diagnostics
```

The bundle exposes command/effect/event status without returning raw capability tokens.

## QA

Run only the new boundary suite:

```bash
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 python -m pytest -q \
  tests/test_v277_authoritative_session_boundary.py
```

Run the complete supported JDR gate:

```bash
PYTHON_BIN=python bash qa/run_jdr_release_gate.sh
```

The release script intentionally runs historical contracts and v277 authority contracts in separate processes so a passing legacy test cannot weaken the v277 boundary.
