# v262 — Table ambiance first: régie technique collapsed

## Goal

The player table should not surface runtime labels such as automatic-reply routing in the main play atmosphere. Those labels are useful for debugging and QA, but they damage the feeling of a live tabletop scene when shown inline.

## Rule

- The table keeps the narrative reply visible.
- The technical interpretation of that reply is collapsed by default.
- Players can open it only when they want to inspect the régie/runtime layer.

## Visible by default

The turn card now shows the latest reply as scene content:

- `MJ` line;
- optional PNJ/PJ IA responder line;
- current hand / round / viewer status;
- turn order.

It no longer displays labels such as `Réponse automatique après message` in the default view.

## Hidden by default

The following information is now placed in a collapsed `Afficher la régie technique` section:

- expected next step;
- blocking state;
- internal turn hint;
- last MJ/PNJ response trigger and route;
- auto marker when relevant.

## Files touched

- `branch_demo_static/table.html`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v262_table_regie_details_collapsed.py`

## Validation

- JavaScript syntax check for `table.js`.
- v259-v262 table/conversation tests.
- v245-v262 targeted current corridor tests.
