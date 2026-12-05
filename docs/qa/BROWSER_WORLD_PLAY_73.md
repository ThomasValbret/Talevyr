# Lot 73 — browser qualification, world to playable campaign

The new hosted-CI journey starts with an empty isolated native library and
synthetic users. Chromium uses the real portal via local HTTPS, with the
production private Unix-domain bridge, native engine and contribution worker.
Only host provisioning is simulated (isolated account and queued-space setup);
no browser request rewriting, no preconstructed world/session, no direct
game-state writes. Generation is procedural with a human GM and inference
paused. The hosted runner is disposable, not the public beta.

Required stages: generate preview, persist exact preview, prepare workshop by
public ticks, review and publish accepted world, choose that version in a new
campaign, configure custom rules, invite second player, confirm sheets, launch,
verify world fingerprint and actual prompt builders on persisted state, submit
two players' dialogue and private question, free dice, save, play again, restore,
and resume with both accounts. Negative checks cover player/organizer separation,
cross-seat writes, private receipts, workshop access, premature launch and old
branch reads. The free die is intentionally not claimed as a resolved check.

Proof: CI artifact talevyr-lot73-browser-receipt contains incremental masked
assertions. A failure remains a failed gate. No production data, secrets, model
calls or deployment; LLM semantic quality, paid-model adjudication, actual
production TLS/network, Docker replacement and independent human play are not
qualified by this run.

## Integration corrections detected during journey review

- Imported pack era and extent are no longer replaced by default genre
  metadata when building scenario intent. A conflicting explicit era on a
  sealed published world is rejected; exact historical dates are preserved.
- The workshop receives the procedural preview's actual naming seed, including
  automatically generated seeds; a new preview resets the workshop idempotency
  key. The browser test checks the actual native workshop seed.

First browser run (47548732211): real services, exact preview and accepted/published world succeeded (8 places, 16 inhabitants). The next step stopped on duplicate active/hidden form names in the test locator; the same duplicate-name pattern was a real draft-restoration bug (RadioNodeList instead of the active input). Both corrected; the receipt now explicitly mutates and reloads the opening and character provision fields.

CI 47548993339: world creation/publication, draft restoration, actual party creation, second-account invitation and sheet confirmation succeeded. Opening correctly rejected 409 because changes to the confirmed sheets invalidated dependent preparation. The journey now explicitly proves this invalidation, rejects premature opening, recomputes through public ticks and checks that the sealed world's fingerprint and selected mechanics remain unchanged. The launch refusal explains the required user action. No gate bypassed.

CI 47549616556: cumulative regression job green. Chromium reached actual live play with both confirmed characters; same published world fingerprint, selected activities, accepted scenario and custom records skill; four actual prompt builders inspected (8 places, 7 causal threads in scenario request), cross-seat/GM/restore denials and two processed roleplay contributions. Private question was not submitted because the test placed its marker after the terminal question mark; existing UI correctly requires a terminal question mark and preserves the draft. The new recipe first explicitly tests refusal and unchanged private draft, then submits a syntactically valid question with the marker inside it. No validation relaxed. Dice and restoration remain unqualified until observed.

CI 47550693658: all cumulative regressions passed; browser completed private question refusal/acceptance and real free dice, then the job hit its 18-minute timeout before the save receipt. The exact blocking operation was not logged. The blocking JavaScript alert on save is replaced by an accessible nonmodal status and an in-flight button guard, preserving the existing retry key and actual save request. The browser receipt now logs the start and HTTP receipt of each UI operation, checkpoint state read and persisted save listing separately; no timeout increase or mocked save. The medium world profile has four regions/factions/seeds and yielded eight canonical places; its 16 individualized characters are not the total population. The receipt distinguishes individualized characters from estimated population. Geographic density is a separate unresolved product limitation (hierarchical geography and selective retrieval, not merely more names); no world-generation algorithm or historical seal is changed in this repair.

CI 47554091709: cumulative regressions green. The real browser reached the save endpoint, which returned HTTP 200 in about two seconds; the next checkpoint never logged and the job timed out. The driver was trying to decode a response body that the application had discarded. That is the leading explanation, not a proven server deadlock. The save UI now consumes and validates the real receipt (id and slot), retains the retry identifier if decoding/validation fails, and only then marks success. The test verifies the UI's decoded receipt, a newly persisted matching listing, and exactly one new save. It no longer calls CDP response.json() on that particular request. All subsequent restore and game assertions remain. Added diagnostic traceback watchdog and 8-minute process deadline (no timeout inflation). Measured medium world: 8 canonical places, 5 inhabited places, 16 individualized characters, estimated population 175.

CI 47571395762: cumulative regressions green; browser save HTTP 200, UI decoded receipt, exactly one matching durable save verified. Next failure was a hidden Story tab on desktop. CSS intentionally shows the story column continuously on desktop and only displays the Story navigation button below 801 px. The recipe now asserts simultaneous desktop story/dice visibility and exercises the actual mobile dice/story switch at 390 px, without forced clicks or CSS overrides. Post-save and resumed contributions use explicit in-fiction speech with unique textual assertions, rather than out-of-character table talk, to prove history rollback and subsequent gameplay. Restoration still requires a successful run.
