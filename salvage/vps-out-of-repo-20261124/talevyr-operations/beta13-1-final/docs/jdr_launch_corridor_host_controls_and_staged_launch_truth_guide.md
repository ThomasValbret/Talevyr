# v246 — Launch corridor host controls and staged-launch truth

This pass completes the host-side launch corridor that follows the v245 AI launch blocks.

## Product truth

The creation surface is still not a cockpit. Once the table is created, setup remains locked and the host sees a compact waiting-room corridor:

```text
provider validated → create enabled → generation locked → waiting room → votes/chat → character build or first scene
```

The corridor is intentionally bounded:

- it shows the current phase;
- it shows player joins/readiness;
- it summarizes active vote categories;
- it lets the host advance to world vote, rules vote, character creation, ready check, or first scene;
- it does not claim production-grade lobby infrastructure;
- it does not expose hidden LLM telemetry.

## Staged launch truth

The `Lobby avant scène` checkbox is now respected by the frontend bootstrap payload.

- checked: create session into the waiting room;
- unchecked: open directly into `in_play` and hand off to `/player` without pretending the waiting room is active.

## Backend contract

`_lobby_summary()` now includes `launchCorridor`, a compact summary with:

- phase and phase label;
- progress percent;
- expected/joined/waiting/ready seats;
- active vote categories;
- delegated character vote categories;
- vote counts;
- validated AI slot count;
- fallback role count;
- embedding declaration flag.

This is a truthful host-facing summary, not a monitoring console.
