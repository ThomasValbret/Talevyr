# JDR — GM session pause bookmark handoff, current-handle takeover, and no-residue rule

## Goal

v197 made old mid-scene pause bookmarks behave better by keeping them special only briefly:

- still valid as a direct resume anchor,
- then absorbed into ordinary restart,
- or flattened when stronger macro logic takes over.

The next missing distinction is smaller and cleaner:

**once the old bookmark has already been absorbed, when should the runtime still mention that transition explicitly, and when should it speak only in terms of the current handle?**

The point of v198 is not to create a second restart layer.
It is to avoid a small visible residue:

- “old bookmark” wording continuing after it has already done its job,
- double wording where both the old bookmark and the current handle stay visible,
- or a handoff that lingers past one transition beat.

## What this pass does not do

v198 does **not**:

- redefine restart logic,
- redefine bookmark validity,
- reopen carryover,
- reopen table-stop authority,
- or create a new long-lived memory status.

It only adds a **small post-absorption handoff discipline**.

## Where v198 sits in the chain

The relevant macro chain is now:

**session closure → session restart → carryover gate / decay → table-stop authority → pause-resume bookmark → bookmark validity**

and then, only if the bookmark was already absorbed:

**bookmark handoff → current-handle takeover → no old-bookmark residue**

This order matters.
The runtime should not decide the handoff before it already knows whether:

- there even was a pause bookmark,
- the bookmark is still special,
- the bookmark has been absorbed,
- or stronger macro logic already replaced that whole picture.

## The new surface: `gmPrepRuntime.sessionPauseBookmarkHandoff`

This is the v198 core surface.
It answers one narrow question:

- *After bookmark absorption, are we still in the one-beat transition toward the current handle, or is the current handle now the only thing that should remain visible?*

Current bounded fields include:

- `sessionPauseBookmarkHandoffState`
- `sessionPauseBookmarkHandoffReason`
- `sessionPauseBookmarkHandoffDirective`
- `currentHandleHint`
- `handoffBookmarkToCurrentHandle`
- `currentHandleOnly`
- `clearOldBookmarkMention`
- `doNotMentionOldBookmarkAgain`
- `handoffMustStayBrief`

The point is not the field count.
The point is to make the **terminal handoff after absorption** inspectable and bounded.

## Bounded states

### `none`

No special post-absorption handoff is needed.
Either:

- there never was a meaningful absorbed bookmark,
- the bookmark is still handled by the earlier validity layer,
- or the handoff has already been fully consumed.

### `handoff_to_current_handle`

This is the one transition beat.
The old bookmark has already been absorbed, but the runtime still allows one explicit bridge toward the current handle.

Important:

- the bridge names **only the current handle**,
- not the old bookmark plus the current handle as equal statuses.

### `current_handle_only`

The transition beat is over.
From now on, the visible contract should keep only the current handle.

The old bookmark is no longer a live wording surface.

### `fresh_scene_reset`

A real scene break clears the whole picture.
There is no reason to keep any pause-bookmark handoff language alive.

## Main design rule

v198 keeps one strict invariant:

**after absorption, the old bookmark may justify at most one handoff beat, then only the current handle remains.**

So it refuses:

- bookmark residue,
- bookmark/current-handle double wording,
- and lingering transition language.

## How the system decides

## 1. Reuse the previous macro state first

v198 reuses:

- `sessionPauseResumeBookmark`
- `sessionPauseBookmarkValidity`
- `sessionRestartContract`
- recent regie memory

It does **not** create a second tracker.

## 2. Confirm whether absorption has already happened

If the bookmark is still directly valid as the resume anchor, v198 does nothing.
That still belongs to v196–v197.

v198 becomes relevant only once:

- the bookmark is already absorbed,
- or the immediately previous beat already carried that absorption.

## 3. Check whether there is still one current handle to take over

The runtime then asks whether there is still one usable current handle:

- usually from `resumeHandleHint`,
- otherwise from the bookmark handle itself if it is the same surviving playable axis.

No handle, no special handoff.

## 4. Allow one transition beat only

If absorption is fresh and the current handle is clear, the runtime may produce:

- `handoff_to_current_handle`

which means:

- name only the current handle now,
- drop old bookmark wording,
- and do not keep this as a lingering transition.

## 5. Drop all old bookmark wording after that

If that transition beat already happened, the runtime moves to:

- `current_handle_only`

meaning:

- continue with the live handle only,
- do not mention the old bookmark again.

## Rich mode versus simple mode

### Rich mode

The runtime may distinguish more clearly:

- fresh absorption,
- previous transition beat,
- and complete handoff consumption.

### Simple mode

Under weaker budget, the rule stays honest and small:

- if the bookmark is still the resume point, use that,
- else if the current handle is now the live axis, keep only that,
- do not keep both visible.

This is enough.

## Policy-level consequences

`gmPrepRuntime.interventionPolicy` now carries handoff-oriented fields such as:

- `sessionPauseBookmarkHandoffState`
- `currentHandleHint`
- `handoffBookmarkToCurrentHandle`
- `currentHandleOnly`
- `clearOldBookmarkMention`
- `doNotMentionOldBookmarkAgain`
- `handoffMustStayBrief`

Operationally this means:

- a just-absorbed bookmark can authorize one explicit bridge to the current handle,
- but the bridge itself already forbids old bookmark wording to linger.

## Contract-level consequences

`gmPrepRuntime.mjOutputContract` now reflects the same distinction.

That allows table-facing constraints such as:

- after absorption, name only the current handle once,
- then keep only the current handle visible,
- do not mention the old bookmark again,
- do not let the post-absorption handoff linger.

## Small extra corrections made in the same corridor

Two small corrections were made while wiring v198:

1. a duplicated bookmark-validity clause in the MJ contract builder was removed,
2. the new handoff surface was surfaced explicitly in digests and contract payloads so it does not remain a hidden ghost layer.

These are local cleanups, not a rebalance of earlier passes.

## Reading rule

This guide should be read together with:

- `docs/jdr_gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure_guide.md`
- `docs/jdr_gm_session_pause_bookmark_validity_absorption_and_flattening_rule_guide.md`
- `docs/jdr_gm_session_restart_minimal_resume_and_light_recap_contract_guide.md`
- `docs/jdr_gm_session_stop_authority_table_pause_and_in_state_save_guide.md`

because v198 is not a new restart system.
It is only a **small terminal handoff discipline after bookmark absorption**.
