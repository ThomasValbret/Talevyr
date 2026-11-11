# JDR paper-first play shell guide

## Goal

This pass reduces the default play surface so the table looks like a paper-first JDR shell instead of a lab console.

The normal live loop remains:

- free declaration or spoken line
- MJ/runtime arbitration
- optional roll request
- visible player roll on the table
- resolution
- narration

## What changed

### 1. Setup is no longer always shown during live play

When a session is active, the campaign studio is hidden by default.
It can still be reopened explicitly through the play-shell toggle.

### 2. Optional play aids are folded

The composer now keeps only the primary speaker selector and the free text box visible by default.

Structured aid, mechanical target, addressed-to selector, and quick-roll shortcuts remain available, but inside a folded `Optional play aids` panel.

This keeps the free declaration path visually primary.

### 3. Table details and regie are separated from normal play

The shell now distinguishes three layers:

- paper-first play surface
- optional table details
- optional regie / debug surfaces

Normal play keeps transcript, declaration, and dice tray visible.
Cast lists, lobby tools, sync inspection, save slots, sketches, GM regie, NPC regie, and debug remain accessible, but are hidden by default.

### 4. Context gating is stricter

The play shell now hides blocks when they are not useful:

- initiative is hidden in free scenes
- clocks are hidden when no active clock pressure is present
- objective / danger / tags are hidden when absent
- last resolution is hidden until something meaningful has been resolved

## Design rule

The play shell should only show:

- what is active now,
- what is genuinely usable now,
- and what supports paper-like play rather than menu-driven play.

## What remains intentionally available

This pass does **not** remove advanced controls from the product.
It only moves them behind explicit toggles so the normal table surface stays readable.


## Width and overflow discipline

The shell no longer keeps a phantom second column before launch.

That means:

- pre-launch setup now uses a single bounded main column,
- the live split setup/table layout appears only when setup is explicitly reopened during play,
- the top-right navigation cluster is arranged deliberately instead of wrapping opportunistically,
- and advanced prep rows now clamp long controls instead of letting them leak horizontally.

## Right rail actor readability

The live table still exposes cast inspection, but actor cards are no longer forced to print raw stats JSON.

The shell now prefers:

- compact vitals,
- labelled detail rows only when data is present,
- and bounded stat pills for quick reading at the table.


## AI director slot readiness summary

The prep workshop and the live regie now expose a small slot-readiness summary.

This summary helps separate:

- slots that are active now,
- standby slots,
- cold or probably-cold slots,
- and slots blocked by missing configuration.

The prep-side version stays intentionally bounded.
It can reason about routing and warm-intent, but it does not pretend to know server-side credential truth before runtime.

## AI director slot reachability distinction

The shell now also separates a small **launch-only reachability truth** from a small **runtime single-probe truth**.

This matters because a slot can be:

- configured but not yet probed,
- credential-ready but intentionally unprobed,
- reachable by one bounded runtime probe,
- or unreachable right now.

The shell still refuses to become a monitoring console.
So these summaries stay intentionally short:

- no continuous polling,
- no fake health dashboard,
- no latency promises,
- and no claim that a reachable endpoint is automatically warm or good.

## Generic waiting truth without model leakage

The live `/play` surface may now show a small waiting banner when a bounded generation/update takes long enough to matter.

This banner is intentionally generic.
It may say things like:

- `Le MJ prépare la suite…`
- `Le monde résout le jet…`
- `Actualisation de la scène…`

It must **not** name:

- the hidden LLM,
- the provider,
- or the model identifier.

The goal is to reflect that the table is waiting, without breaking the paper-first surface into a telemetry console.


## Turn wait-state truth

The play shell now distinguishes three bounded waiting situations:

- a **grace window** that stays invisible,
- a **perceptible/sustained wait** that may show a small in-fiction waiting banner,
- and a **soft stall watch** when the delay becomes long enough to deserve a gentler truth signal.

This still avoids:

- model names,
- provider names,
- progress bars,
- ETAs,
- and fake loading telemetry.

The shell should acknowledge waiting without rigidifying the table.

## Long-wait continuity nudges stay bounded

When a generation delay becomes long enough to be noticeable, the shell may now acknowledge two extra truths:

- the current turn still belongs to the same owner,
- and after a longer wait, at most one **very light continuity nudge** may become justifiable.

But the play surface still refuses to become technical or rigid.

That means:

- no fake turn advance,
- no hidden progression bar,
- no claim that the model has already finished,
- and no administrative language taking over the fiction.

The normal table-facing surface therefore stays light:

- first, silence for very short waits,
- then a minimal wait cue,
- and only later a slightly stronger hint that continuity is still being held without pretending the turn has moved on.

## Micro-nudges stay brief and non-repetitive

When a long wait makes a very light continuity nudge justifiable, the shell now prefers:

- one very short diegetic line,
- no technical explanation,
- and no repetition loop.

If the same micro-nudge would repeat too soon, the shell falls back to the ordinary wait surface instead of re-announcing the same phrase.


## Scene-aware micro-nudge cooldown

The play shell now keeps a very small local history of recent micro-nudges per scene.

This is not surfaced as a console.
Its only purpose is to avoid a wait surface that would pulse too often with tiny repeated lines.

So after long waits:

- a first bounded micro-nudge may still appear,
- a slightly different cause may later justify one varied line,
- but repeated same-scene nudges are now suppressed if they would become rhythmic.

## Shared wait texture across play and table

The branch now keeps `/play` and `/table` on one shared wait-texture policy.

This means:

- both surfaces draw from the same bounded line bank,
- both surfaces prefer one active hint owner at a time,
- and the shell avoids piling up multiple wait explanations at once.

The result stays paper-first:

- the table can still feel that the game is waiting,
- but without the two surfaces developing different little “voices” for the same delay.

## Shared wait-texture reset
The play shell now also honors a shared wait-texture reset rule. A scene that truly breaks does not keep speaking with the previous scene's wait voice. A lighter continuity boundary can dissolve the old wait voice without forcing a large reset.


## MJ cockpit readability without table spillover

The operator-facing `/play` shell now carries a bounded **cockpit distribution snapshot** for the AI director workshop and GM regie.

This snapshot is there to help the operator read:

- role concentration,
- slot pressure,
- bounded fallback posture,
- and fragile mappings.

It is intentionally kept on the operator side.
It must not turn the ordinary table surface into an AI console.



## MJ cockpit write-back seam

The paper-first play surface still stays separate from operator routing controls.

Cockpit repair actions are available only on MJ/operator surfaces and remain staged until the operator explicitly applies runtime changes.

So the branch can support bounded routing correction without leaking cockpit chatter into ordinary play.

## Cockpit repair preview stays out of the table

The branch now allows the MJ/operator cockpit to preview staged routing repairs and their likely warning deltas.

This remains a cockpit-only surface.
The ordinary table surface does not expose:

- staged repair previews,
- warning-delta previews,
- or cockpit write-back reasoning.

This keeps the play surface paper-first even as the operator cockpit becomes more explicit.


## Cockpit-only repair previews

Role-distribution and pressure-redistribution previews for staged AI routing repairs remain operator-facing only in the MJ cockpit. They do not appear on the ordinary table surface.

## Single-glance seam flow stays cockpit-only

The `/play` shell may now show a compact staged/commit/reread seam flow for the MJ/operator cockpit.

This is still cockpit-only and does not appear on `/table`.
