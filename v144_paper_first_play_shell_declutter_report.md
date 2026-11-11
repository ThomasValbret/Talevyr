# v144 — paper-first play shell declutter report

## Goal

Reduce the default live play surface so it behaves more like a paper-table shell and less like a lab cockpit.

The trigger for this pass was concrete UI overload:
- campaign setup staying visible during play,
- too many controls exposed at once in the composer,
- sidebar blocks mixing scene info, runtime state, debug, lobby, regie, and storage,
- optional or advanced controls appearing as if they were the normal play path.

## What changed

### 1. Live play now defaults to a paper-first shell

When a session is active:
- the setup panel is hidden by default,
- the main grid collapses to a single main play column,
- the player can reopen setup explicitly with a toggle.

New play-shell toggles:
- `Show setup`
- `Show table details`
- `Show regie`

This keeps the normal table surface small while preserving access to advanced surfaces.

### 2. The composer now puts free declaration first

The action composer no longer shows every control at the same visual level.

Visible by default:
- speaker
- free text declaration box
- mode hints
- dictation controls
- submit / AI turn / reload

Folded behind `Optional play aids`:
- structured aid / action tag
- mechanical target
- addressed-to selector
- quick roll shortcut

This keeps the main path aligned with tabletop play rather than menu-first play.

### 3. Sidebar blocks are now gated more aggressively

Context blocks now hide when not useful:
- initiative is hidden in `free` scene flow
- clocks hide when there is no meaningful active clock pressure
- objective / danger / scene tags hide when absent
- last resolution hides until something meaningful has actually resolved

Secondary table details are still available, but hidden by default behind the `Show table details` toggle:
- cast
- table sync
- lobby / pre-play
- scene sketch
- save slots
- last resolution

Regie/debug surfaces are hidden by default behind the `Show regie` toggle:
- GM assist
- GM regie
- live NPC regie
- seat-private view inspector
- hidden engine debug

### 4. Regie is no longer auto-loaded into the normal play path

Before this pass, the shell refreshed GM regie every time `renderSession()` ran.

Now:
- regie is only loaded when the regie toggle is opened,
- GM assist is only refreshed when regie is visible and the GM mode actually makes it relevant.

This keeps paper play lighter and avoids presenting hidden control planes as if they were always part of the active table loop.

### 5. Language/hint cleanup

When no runtime action catalog is available, the hint now says:

> Free declaration is primary here. Structured aids stay secondary and can remain folded.

instead of exposing a lab-facing “missing catalog” message as a primary player-facing signal.

## Files changed

- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.css`
- `branch_demo_static/play-assets/play.js`
- `branch_demo/generation_manifest.py`
- `docs/jdr_paper_first_play_shell_guide.md`
- `tests/test_v144_paper_first_play_shell.py`

## What is now real

This pass really changes the default visual contract of `/play`:
- setup is no longer always present once the table is live,
- free declaration is the dominant input surface,
- structured aids are folded,
- secondary and regie panels are hidden by default,
- some noisy runtime/debug surfaces are no longer auto-promoted into the live table path.

## What remains intentionally partial

This pass does **not** yet:
- split the app into fully separate routes for setup / play / regie,
- remove old advanced surfaces from the codebase,
- redesign the player portal (`/table`) to match the same declutter doctrine,
- perform a full UX simplification across every studio page.

It is a bounded play-shell declutter pass, not a full product UX rewrite.

## Validation executed

Executed:
- `python -m py_compile branch_demo/engine.py branch_demo/router.py branch_demo/generation_manifest.py`
- `node --check branch_demo_static/play-assets/play.js`
- `pytest -q tests/test_v141_social_opposed_resolution.py tests/test_v142_lightweight_social_posture.py tests/test_v143_social_margin_translation.py tests/test_v144_paper_first_play_shell.py`
- `pytest -q tests/test_v133_runtime_turn_flow.py tests/test_v134_runtime_action_legality.py tests/test_v135_roll_requests_and_secret_gm_rolls.py tests/test_v136_tabletop_intent_arbitration.py tests/test_v137_intent_roll_binding_and_scene_modes.py tests/test_v138_speech_intent_boundary.py tests/test_v139_expression_routing.py tests/test_v140_social_attempt_gating.py tests/test_v141_social_opposed_resolution.py tests/test_v142_lightweight_social_posture.py tests/test_v143_social_margin_translation.py tests/test_v144_paper_first_play_shell.py`

Results:
- targeted subset: **13 passed**
- broader runtime/JDR subset: **45 passed**
- **1 warning non-blocking** (`python_multipart`)
