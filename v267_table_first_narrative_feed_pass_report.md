# v267 — Table-first narrative feed and collapsed live lobby

## Trigger

The user reported being redirected into a strange salon with too many visible details as player/MJ, while the LLM-generated JDR text was produced but not shown in the right place.

## Implemented

- Added backend `tableNarrative` frame:
  - `table_narrative_feed_v1`
  - exposed in `/view` and `/sync`
  - keeps MJ / PNJ / PJ IA / player text
  - removes runtime-like NPC propagation noise from the player-facing feed
- Added `/table` section:
  - **Récit de table**
  - rendered before turn-loop/regie/dice/transcript controls
- Fixed spectator/host live refresh:
  - `/table` no longer requires a `seatId` to fetch `/view` and `/sync`
  - seatless visitors can read the table; they still cannot make declarations until they claim a seat/actor
- Collapsed live-play clutter:
  - primary join panel hidden by default during `in_play`
  - lobby/state panel hidden by default during `in_play`
  - both remain accessible through existing header buttons
- Filtered transcript entries so regie-style NPC telemetry does not drown the fiction.
- Added CSS to make the narrative feed central and visually dominant.

## Validation

```text
py_compile OK
node --check play.js OK
node --check table.js OK
node --check memory-studio.js OK
bash -n launch/install/stop OK
tests v245 → v267 targeted: 59 passed
```

## Limitation

This pass improves display/routing of narrative text. It does not yet implement live token streaming inside turn-time conversation; it renders the completed provider/MJ/PNJ text after each backend update.
