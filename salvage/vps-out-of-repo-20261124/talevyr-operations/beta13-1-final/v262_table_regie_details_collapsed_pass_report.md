# v262 — Table régie details collapsed by default

## Summary

This pass removes atmosphere-breaking runtime labels from the default player table. The latest MJ/PNJ/PJ IA reaction remains visible as narrative content, while technical details are moved behind a collapsed control.

## Changes

### Player table

- Replaced the inline `Réponse automatique après message` style line with a narrative block.
- Default visible reply now uses:
  - `MJ` as speaker;
  - optional responder name;
  - actual narrative text only.
- Added a collapsed section:
  - `Afficher la régie technique`.

### Technical details

The collapsed section includes:

- expected next step;
- blocking state;
- turn-loop hint;
- last MJ/PNJ response route;
- trigger source;
- auto marker when applicable.

### Copy

The turn-loop helper text was softened to keep the table-facing language closer to play and less like an internal conductor/debugger.

## Validation

```text
py_compile OK
node --check play.js OK
node --check table.js OK
node --check memory-studio.js OK
v259-v262: 10 passed
v245-v262 targeted current corridor: 42 passed
```

## Known note

The older v243/v244 assertions still encode pre-v258 expectations about `/player` handoff and an older table title. They are not used as current truth for this pass because v258 deliberately moved the live handoff toward `/table`.
