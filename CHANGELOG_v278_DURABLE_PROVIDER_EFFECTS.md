# Changelog — v278 Durable Provider Effects

## Added

- `branch_demo/provider_effect_runtime.py`.
- Deterministic per-command provider-effect slots for sync and streaming calls.
- Durable exact provider response / completed stream replay.
- Request and response hashes.
- Provider/model, transport and effect-index metadata.
- Attempt and replay counters.
- `running`, `completed`, `applied`, `failed`, `handled_failure`, `interrupted` lifecycle semantics.
- Process boot ownership for session-command and provider-effect leases.
- Immediate orphan recovery after process restart.
- Operator stale-work recovery route.
- Safe provider-effect summary in authority diagnostics.
- Six v278 crash/replay/redaction tests.

## Changed

- Graphwrite-RPG version: `0.2.77` → `0.2.78`.
- Engine provider calls now pass through the durable effect adapter while preserving historical monkeypatch seams.
- v277 command completion marks completed provider calls as `applied` at the committed revision.
- Stale command recovery preserves completed provider results and only interrupts provider calls still in flight.
- Release gate now keeps HTTP smoke state isolated and runs the real HTTP smoke before long pytest suites, then v277/v278 secured tests.

## Compatibility

- v277 command-level effect rows are retained at `effect_index = 0`.
- Existing v277 tests remain green.
- Historical regression contracts remain behind `GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=1` only.
- No rule, scenario, character, memory or narrative-policy format was removed.

## Truth boundary

v278 guarantees one **canonical application** of a command/effect result. It cannot guarantee one remote provider invocation if the process dies while the remote request is in flight and before a response is durably recorded.
