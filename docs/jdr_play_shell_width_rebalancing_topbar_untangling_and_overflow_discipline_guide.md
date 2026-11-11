# JDR play shell width rebalancing, topbar untangling, and overflow discipline guide

## Goal

The pre-launch shell was functionally correct, but several visual weaknesses were now obvious in real use:

- the **pre-launch shell** still reserved a second column even when only the setup panel was visible,
- the top-right navigation cluster became cramped on wide-but-not-huge screens,
- advanced authoring rows could still overflow horizontally,
- and the live table right rail was readable but too dense, especially when actor cards printed raw stat JSON.

This pass keeps the product truthful and bounded.
It does not redesign the JDR shell from scratch.

## What changed

### 1. Pre-launch layout no longer wastes a phantom right column

`#main-grid` now defaults to a single-column layout.

That means:

- before launch, the campaign/setup shell no longer sits in a narrow left strip with a large dead zone on the right,
- the setup surface can use a wider bounded width,
- and the second column appears only when live play explicitly reopens setup beside the table.

## 2. Live setup side-by-side is still supported, but only when it is actually needed

During live play, reopening setup still produces a real two-column split.

The split is now more deliberate:

- setup gets a wider bounded rail,
- play keeps the flexible main column,
- and the shell does not pretend to be permanently dual-column when it is not.

## 3. Top-right navigation cluster is no longer an accidental wrap pile

The top-right navigation links now use an explicit grid instead of relying on opportunistic wrapping.

That makes the cluster:

- more legible,
- less prone to overlapping line breaks,
- and more stable across English/French label length changes.

## 4. Play header is structurally untangled

The live play header now uses a more explicit placement discipline:

- scene/session identity stays on the left,
- content pills stay together,
- shell toggle buttons stay together,
- and the right side no longer competes as one loose flex row.

## 5. Overflow discipline in advanced setup rows is stricter

The pass adds width and flex constraints so large controls stop leaking past their panel:

- inputs/selects/textareas now clamp to the panel width,
- compact action rows treat long selects as flex items instead of fixed-width intrusions,
- and long action buttons can wrap text instead of forcing horizontal spill.

This especially matters for:

- character roster asset loading rows,
- provider/runtime workshop controls,
- and other advanced prep surfaces with mixed select/button content.

## 6. Right rail actor cards are more readable

The pass does not redesign the actor rail into a different product.

It only makes the existing cards less noisy:

- raw stats JSON is replaced by compact stat pills,
- empty sections are no longer printed as decorative noise,
- vitals are grouped into a short summary line,
- and remaining details are shown as labelled rows.

So the right rail actor cards stay inspectable, but the table no longer has to read mini debug dumps for every actor.

## What this pass does not do

This pass does **not**:

- redesign the visual identity,
- invent a new responsive shell system,
- rewrite the table page as a card dashboard,
- or add power-aware launch presets yet.

It is a layout discipline pass, not a new frontend product direction.

## Why this matters

Once the install/launch path is healthy and the shell genuinely runs, the next visible failures are often not crashes anymore.
They are **truthful but awkward layouts** that still reveal the internal technical history of the product.

This pass reduces that awkwardness without faking simplicity or deleting useful controls.
