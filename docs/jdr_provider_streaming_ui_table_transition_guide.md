# JDR v257 — Provider streaming exposed and table transition

## Goal

v257 exposes the provider streaming mode as a real launch option and carries a compact handoff summary from the launch room to the player table.

This pass does **not** turn streaming into a reliability substitute. Provider recovery remains authoritative when a provider fails. Streaming is a transport / observability layer for long launch-preparation calls.

## Launch setup control

The creation form now contains:

```text
Streaming provider préparation
- observe
- auto
- enabled
- disabled
```

Semantics:

- `observe`: SSE/event-log surface is available, but provider calls remain synchronous unless another server path enables streaming.
- `auto`: provider tasks stream when the provider family is compatible.
- `enabled`: force streaming for the provider-backed preparation tasks.
- `disabled`: no provider stream attempt.

The selected value is sent as `providerStreamingMode` in `/api/play/bootstrap`.

## Backend corridor exposure

`launchCorridor.providerStreaming` now summarizes the stream contract:

```json
{
  "version": "provider_streaming_launch_summary_v1",
  "mode": "enabled",
  "taskCount": 3,
  "enabledTaskCount": 3,
  "enabledTasks": ["scenario_plan", "npc_and_cast", "opening_frame"],
  "eventBackend": "sse_event_log",
  "streamStatus": "idle",
  "seq": 12,
  "activeTaskId": "",
  "uiControl": "launch_setup_select_providerStreamingMode",
  "transitionTarget": "player_portal"
}
```

The three streamable provider preparation tasks remain:

- `scenario_plan`
- `npc_and_cast`
- `opening_frame`

## Launch room behavior

The waiting room now shows streaming status even before the first token when streaming is set to `auto` or `enabled`.

The stream card remains intentionally bounded:

- latest task;
- provider/model;
- recent token preview;
- recent control events;
- recovery-first guidance.

If streaming breaks before a first token, the existing sync fallback may continue. If the provider truly fails, the session remains recoverable and blocked until a better provider is wired.

## Transition to player table

When the host opens the first scene, the launch room writes a compact handoff object into browser local storage:

```text
play_table_launch_transition
```

Shape:

```json
{
  "version": "launch_room_to_table_transition_v1",
  "sessionId": "...",
  "reason": "Preparation is complete...",
  "phase": "in_play",
  "providerStreamingMode": "enabled",
  "streamSeq": 12,
  "streamStatus": "idle",
  "lastStreamEvents": []
}
```

The player portal reads this and displays a small **Transition vers la table** card. This is not a cockpit: it tells players that the table moved from preparation to play and preserves the useful streaming state without exposing raw technical machinery.

## Non-goals

- No distributed queue.
- No token-level table narration yet.
- No browser Playwright QA in this pass.
- No provider recovery removal: recovery remains the failure path.
