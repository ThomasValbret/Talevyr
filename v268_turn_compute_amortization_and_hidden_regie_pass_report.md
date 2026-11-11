# Pass v268 — Turn compute amortization and hidden regie

## Summary

Implemented a pacing layer for live tabletop play: heavy generation may be accepted before play, while in-play computation is amortized across turns in small slices. NPC propagation/rumor/credibility systems remain active, but are hidden from the main narrative feed by default and exposed through a collapsed regie ledger.

## Implemented

- Added `turn_compute_pacing_policy_v1`.
- Added `turn_compute_amortization_v1` runtime state.
- Added `hidden_regie_ledger_v1` for backstage NPC events.
- Added queued backstage jobs after:
  - roleplay utterances;
  - action resolutions;
  - manual conversation continuations.
- Added server ticks for turn computation on session reads and immediate post-action slices.
- Added occasional visible MJ pulses to interleave table output with backstage work.
- Exposed turn computation and hidden regie in `turnLoop`.
- Added setup controls for:
  - pre-game accepted preparation minutes;
  - target visible wait per turn;
  - turn compute slice duration.
- Kept `tableNarrative` clean from `npc_*` technical/regie events.
- Updated table regie drawer to show hidden regie counts and compute status.

## Validation

```text
py_compile OK
node --check play.js OK
node --check table.js OK
node --check memory-studio.js OK
tests v260-v268 focused: 12 passed
tests v245-v268 targeted: 61 passed
```

## Limitations

- No true distributed queue yet.
- No token-level live streaming during turns yet.
- The server tick is still driven by HTTP activity / table refresh, not an always-on process supervisor.
- Visible pulses are deterministic pacing cues, not telemetry of exact provider/GPU work.

## Next logical pass

Branch actual turn-time streaming / incremental MJ output while preserving the new amortized computation contract.
