# v209 — play shell width rebalancing, topbar untangling, and overflow discipline pass report

## Summary

This pass fixes the most obvious UI weaknesses visible in the running JDR shell once install/launch had already become healthy:

- the pre-launch setup shell wasting a phantom right column,
- the cramped top-right navigation cluster,
- horizontal overflow in some advanced setup rows,
- and overly dense right-rail actor cards in live play.

The pass stays bounded.
It does not redesign the product or the visual language.

## What changed

### 1. Pre-launch shell width is now honest

`#main-grid` now defaults to a one-column layout.

Before launch, the setup shell no longer reserves a second empty column.
During live play, the two-column split is still available when setup is explicitly reopened.

### 2. Topbar/navigation layout is more stable

The hero action cluster now uses an explicit grid.
The live play header also uses a more deliberate grid placement so identity, pills, and shell toggles stop competing in one loose flex row.

### 3. Overflow discipline improved

The pass adds width/flex constraints for mixed control rows:

- selects and inputs clamp to panel width,
- compact action rows can wrap more safely,
- and advanced setup controls stop leaking as easily beyond their parent panel.

### 4. Actor cards are less debug-like

The cast rail now renders:

- compact vitals,
- optional labelled detail rows only when useful,
- and stat pills instead of raw JSON blobs.

That keeps the rail inspectable while reducing visual noise.

## Files changed

- `branch_demo_static/play-assets/play.css`
- `branch_demo_static/play-assets/play.js`
- `tests/test_v209_play_shell_layout_discipline.py`
- `docs/jdr_play_shell_width_rebalancing_topbar_untangling_and_overflow_discipline_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_lab_notebook.md`
- `v209_play_shell_width_rebalancing_topbar_untangling_and_overflow_discipline_pass_report.md`

## Validation

### Frontend shell JS syntax

Passed:

- `node --check branch_demo_static/play-assets/play.js`

### Targeted shell/layout test

Passed:

- `pytest -q tests/test_v209_play_shell_layout_discipline.py`

### Existing JDR shell / route / table seam tests

Attempted:

- `pytest -q tests/test_v103_jdr_demo_branch.py tests/test_v144_paper_first_play_shell.py tests/test_v153_physical_resolution_and_play_table_handoff.py tests/test_v209_play_shell_layout_discipline.py`

Result:

- sandbox became unstable after starting the broader mixed block (`..F......` observed before process loss), so this report keeps only the targeted v209 validation as fully confirmed.

## Honest note

This pass improves layout truth and reduces obvious visual waste, but it does not solve every UI issue.

The next real weakness is no longer the shell width itself.
It is the amount of **capability and cost signaling** missing from the launch surface, especially around provider/model class and acceptable preparation/runtime budgets.
