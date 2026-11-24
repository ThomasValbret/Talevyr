# Graphwrite-RPG v278 — durable provider effects and crash replay

## Purpose

v277 made session **commands** authoritative. v278 makes the model calls performed inside those commands durable enough to survive the crash windows that matter to a tabletop session.

The objective is not to claim impossible network-level exactly-once execution. The objective is:

> a provider response that Graphwrite-RPG has durably received is never regenerated merely because the process died before the command commit, and no provider retry can create two canonical narrations/actions for the same command.

## Runtime contract

Every authoritative command opens a `provider_effect_command_scope`.

Provider calls made through the game engine then receive deterministic slots:

```text
<effect-group>:provider:001:sync
<effect-group>:provider:002:stream
...
```

The slot is stable across retries of the same `commandId` as long as the handler follows the same provider-call path.

For each actual call, `provider_effects` records at least:

```text
session_id
command_id
effect_kind
effect_index
transport
status
attempt_count
replay_count
provider
model
request_hash
request_json   # hashes/lengths only; no prompt bodies
result_json    # exact local replay material
response_hash
lease_owner
started_at
completed_at
applied_at
applied_revision
error_type / error_text
```

The broad v277 command-level effect row remains at `effect_index = 0` for compatibility and aggregate command diagnostics. Actual provider calls use `effect_index > 0`.

## State machine

Normal successful call:

```text
running
  ↓ provider response persisted
completed
  ↓ session command commits revision N
applied @ revision N
```

Provider error that aborts the command:

```text
running → failed
```

The same command can be retried. If the request hash is unchanged, a failed slot can run another attempt.

Provider error deliberately handled by the engine, followed by another provider effect (for example stream handshake failure → synchronous fallback):

```text
failed → handled_failure
```

On crash/retry, `handled_failure` is replayed as a failure instead of silently re-contacting the provider. The next completed fallback effect can then be replayed exactly.

Process death while an effect is still `running`:

```text
running → interrupted → running(new attempt)
```

This is the one window where a second network invocation can be necessary because the local process cannot know whether the remote model completed a response that was never persisted.

## Exactly-once truth

v278 guarantees **exactly-once canonical application**, not exactly-once remote execution.

| Crash point | Retry behaviour | Extra provider call possible? | Canonical double commit possible? |
|---|---|---:|---:|
| Before provider request | run normally | no duplicate | no |
| While request is in flight | mark interrupted and reissue | **yes** | no |
| Response received and persisted | replay durable response | no | no |
| Stream completed and persisted | replay exact event list | no | no |
| Provider output applied to transient engine state but command not committed | restore pre-command snapshot, replay effect | no if effect completed | no |
| Command already completed | v277 command cache returns duplicate result | no | no |

Without provider-side idempotency keys or a transactional provider protocol, the in-flight window cannot honestly be reduced to exactly one remote invocation. v278 does not claim otherwise.

## Request identity and deterministic replay

The durable request hash covers:

- provider;
- model;
- full system prompt;
- full user prompt;
- temperature;
- base URL;
- API-key environment variable name;
- timeout;
- token budget.

Prompt bodies are **not persisted in diagnostics metadata**. Only SHA-256 hashes and character lengths are stored in `request_json`.

If a retry reaches the same effect slot with a different request hash, Graphwrite-RPG raises `ProviderEffectConflict` rather than replaying an old answer against new input.

The caller must use a new command ID when the semantic command/request has genuinely changed.

## Streaming

Streaming remains live. Tokens/events are yielded to the engine as they arrive and are collected in parallel.

When the stream completes, the exact event sequence is persisted before the engine continues to the final command commit.

Consequences:

- a completed stream can be replayed after crash without opening another model stream;
- partial tokens seen by a UI before a process crash are not considered canonical;
- v277 snapshot recovery restores the pre-command workspace state before replay;
- a stream that dies before completion is `failed`/`interrupted` and may be retried according to the normal engine fallback policy.

## Process ownership and restart recovery

v278 adds a boot/process owner to session command leases and provider-effect leases.

A command left active by a **different process boot ID** is immediately recognized as orphaned on restart. It does not need to wait for the normal age-based lease timeout.

The operator recovery service / route is:

```text
POST /api/play/sessions/{session_id}/authority/recover-stale
X-Table-Capability: <operator capability>
```

It only performs stale/orphan recovery. It does not forcibly steal a current live command owned by the same process.

## Recovery effects

Recovering an orphaned command:

1. restores `session_commands.before_workspace_state`;
2. clears the active session lease;
3. marks the command-level effect abandoned until the command is retried;
4. marks still-running provider calls `interrupted`;
5. leaves already `completed` provider responses intact and replayable.

This is the key v278 invariant: **recovery never throws away a provider response that is already durable.**

## Diagnostics and privacy

`GET /api/play/sessions/{session_id}/authority/diagnostics` remains operator-only and now reports safe provider-effect metadata:

- effect index / transport;
- status;
- attempt and replay counts;
- provider/model;
- request/response hashes;
- timestamps;
- applied revision;
- bounded error text/type.

It does **not** return `result_json` or prompt bodies.

The exact provider result is retained locally in SQLite because replay after crash requires it. It is part of the local campaign/runtime data boundary and must therefore be protected like the session DB itself.

## QA contract

`tests/test_v278_durable_provider_effects.py` verifies:

1. completed sync response + simulated process death → exact replay, one raw provider call;
2. process death while provider is in flight → interrupted effect, one reissue, one canonical event;
3. request hash change → replay refused;
4. completed stream + crash → exact stream event replay;
5. diagnostics redact prompt/result bodies;
6. handled stream failure + successful sync fallback → both failure and fallback replayed without new provider calls.

The existing v277 authoritative tests remain separate and mandatory.

## Deliberate non-goals

v278 does not add:

- a distributed job queue;
- Temporal/Celery/Redis;
- hosted provider billing reconciliation;
- provider-native idempotency support where the provider does not expose it;
- background autonomous agent execution;
- a rewrite of `engine.py`;
- long-term memory changes;
- clarification redesign.

The next architectural extraction can now build on provider effects that have explicit identity, lifecycle and crash semantics instead of treating every model call as an ephemeral function call.
