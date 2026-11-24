# v267 — Table-first narrative feed guide

## Purpose

After the transition to `/table`, the player-facing surface must show the role-playing text first. Runtime, lobby and regie details remain available, but they should not be the first thing a player sees once the scene is live.

This pass fixes three connected issues:

1. `/table` now refreshes live scene data even when the visitor has not claimed a seat yet.
2. MJ / PNJ / PJ IA / player narrative text is exposed as a dedicated `tableNarrative` frame.
3. In live play, lobby and state panels are collapsed by default so the JDR text dominates.

## Backend contract

`/api/play/sessions/{session_id}/view` and `/sync` now include:

```json
{
  "tableNarrative": {
    "version": "table_narrative_feed_v1",
    "status": "ready",
    "feed": [
      {"label": "MJ", "speaker": "MJ", "text": "..."}
    ],
    "hiddenRuntimeByDesign": true
  }
}
```

The feed deliberately excludes runtime/regie noise such as NPC propagation telemetry. Actual PNJ speech is still kept.

## Frontend contract

`/table` now contains a central `Récit de table` section. It renders `tableNarrative.feed` before turn-loop details, dice, transcript and declarations.

Live refresh no longer requires a `seatId`; a host or spectator arriving from `/play` can still see the scene text.

## UX doctrine

- The table is not a launch salon once the game is live.
- The JDR text is primary.
- Joining a seat remains available through the header button.
- Salon/régie details remain available through a collapsed button.
- Technical/runtime entries are not deleted; they are de-emphasized and kept away from the main fiction feed.
