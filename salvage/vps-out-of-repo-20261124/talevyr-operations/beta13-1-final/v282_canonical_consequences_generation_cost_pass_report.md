# Graphwrite-RPG v282 — Canonical Consequences & Generation Cost Control

## Executive result

v282 builds directly on the v281 canonical timeline instead of adding another memory subsystem. It makes seven campaign-significant consequence families typed, versioned and visibility-aware, and it adds an explicit generation-cost policy that can be selected before launch or changed during play.

The central behavioral constraint is preserved: **canonical consequence tracking does not require a new LLM stage.** Deterministic state changes write directly. When a semantic consequence is only available from the AI GM's narration, Balanced/Rich may request a bounded structured proposal inside the same already-required GM call. Shared proposals can commit automatically only after exact textual grounding and structural validation; private/ungrounded rows remain pending.

## Implemented consequence families

1. commitments / promises;
2. possession and item transfer;
3. injuries and healing;
4. discovered clues;
5. relationships and conflicts;
6. NPC life/presence/attitude status;
7. location accessibility and physical transformations.

Each consequence maps to a stable canonical fact key and an append-only event. Updates preserve prior fact versions through the v281 supersession model.

## Deterministic integration

The existing runtime now synchronizes important known consequences without generation:

- harm/healing/conditions -> injury/health consequence;
- inventory/equipment mutation -> actor-scoped possession snapshot;
- structured social resolution -> relationship stance/trust/conflict shift.

Explicit structured commits cover the remaining cases without requiring model inference.

## Same-call semantic capture

The first implementation attempt exposed an important fault: the generic role normalizer saw a JSON `"text"` field inside the auxiliary proposal block and extracted it as though it were the GM's public answer. v282 fixes the boundary rather than weakening the validator: the auxiliary block is separated **before** role normalization/validation.

The final Balanced/Rich path is:

```text
existing GM call
  -> public prose
  -> optional bounded <canonical_consequences> block
  -> strip auxiliary block before output normalization
  -> validate public prose normally
  -> validate proposal shape/visibility/evidence separately
  -> exact-grounded shared proposal may commit
  -> private/ungrounded proposal remains pending
```

No second extraction call is created.

## Grounding rule

Automatic same-call commit is deliberately conservative. The proposal must include an `evidence` phrase that occurs exactly, after case/whitespace normalization, in either:

- the public GM prose just produced; or
- the current player's action **only for `commitment`**, where the accepted utterance itself may establish the promise. Physical/world-state families require public GM evidence (or deterministic runtime state).

Only shared consequences may auto-commit. This prevents the model from silently injecting private facts in metadata. Private/scoped proposals remain pending for explicit authoritative resolution.

## Generation cost profiles

### Economy

- no provider-based pre-game enrichment;
- one allowed live call per turn;
- one provider attempt per role;
- low output ceilings;
- deterministic consequence capture only.

### Balanced

- three pre-game enrichment tasks/calls maximum;
- bounded live ceilings compatible with the explicit legacy/fallback paths;
- two provider attempts per role;
- moderate output caps;
- max one same-call semantic consequence proposal;
- exact-grounded shared proposal may auto-commit.

### Rich

- more pre-game generation and output allowance;
- larger live ceilings/retry allowance;
- max three same-call semantic proposals;
- no additional hidden agents/extractors.

### Custom

`preGame`, `live` and `canonicalization` may be tuned independently through the authoritative API.

## Honesty of cost accounting

The runtime does **not** report fake monetary savings. It exposes only what it can control and observe reliably:

- generation call allowance records;
- requested output-token ceilings;
- current-turn/current-round budget consumption;
- retry ceilings;
- selected consequence-enrichment mode.

It explicitly marks actual provider billing and exact prompt-token usage as unknown. Durable effect replay can also make engine attempt accounting differ from the number of external network generations.

## Runtime policy switching

A named profile change during play loads the new named preset from a clean base. This fixed a bug found during development where `balanced -> economy` could retain expanded Balanced values through dictionary merging. Already-consumed usage is deliberately not reset, so changing a profile cannot erase the budget history.

## Privacy

Inventory snapshots are actor-scoped by default. Private clue consequences remain absent from actors who did not observe them. Raw consequence ledgers/proposal state remain outside the player projection; player reads use the v281 belief projection.

## UI

The setup screen now exposes the cost profile before launch. GM regie exposes the same profile switch during play and shows call/token-ceiling usage plus the active canonicalization policy. UI copy states that the numbers are not a provider invoice.

## QA findings and final validation

### v282 tests

`14 passed` covering:

- all seven consequence families;
- version/supersession history;
- actor-private clue/inventory visibility;
- deterministic health/inventory/social synchronization;
- distinct Economy/Balanced/Rich presets;
- clean named-profile switching with preserved usage;
- custom split pre-game/live policy;
- authoritative cost update and consequence commit;
- launch/live UI controls;
- auxiliary block separation from GM public prose;
- grounded shared same-call canonical commit;
- private/ungrounded proposal remaining pending.
- attempted physical action text cannot by itself ground a location/world-state change.

### Regression blocks

- historical/security/privacy block: **103 passed**;
- v277-v282 selected block: **48 passed**;
- v279 behavioral-economy probe: green;
- v280 longitudinal-agency probe: green;
- v281 temporal-memory probe: green;
- v282 consequence/cost probe: green.

The v282 probe reports:

```text
allSevenFamiliesPresent              true
privateClueHiddenFromBram            true
commitmentNowFulfilled               true
possessionTransferVersioned          true
injuryNowHealed                      true
npcNowDeparted                       true
archiveNowAccessible                 true
economySecondDenied                  true
richTwoCallsAllowedNextTurn          true
sameCallGmProviderCalls              1
sameCallProposalCommitted            true
sameCallProposalCanonical            true
sameCallProposalHiddenFromPublic     true
providerCallsAddedByCanonicalization 0
actualBillingClaimedKnown            false
promptTokensClaimedMeasured          false
```

### Real HTTP smoke

A real uvicorn smoke against Graphwrite-RPG `0.2.82` completed successfully:

```text
status       ok
turns        5
sceneStatus  resolved
progress     4
clockTarget  4
save         ok
API          Graphwrite-RPG 0.2.82
```

## What v282 deliberately does not claim

- It does not infer every fact in arbitrary prose.
- It does not automatically treat speech as truth.
- It does not use an LLM memory/extraction call after every turn.
- It does not know real monetary provider cost.
- It does not claim exact token billing.
- It does not auto-commit private model proposals.
- It does not replace v281 canonical truth with RAG/vector memory.

## Architectural consequence

The campaign can now accumulate an auditable personal history: promises can be fulfilled/broken, possessions can move, injuries can heal, clues can remain private, relationships can deteriorate, NPCs can leave/die/change attitude and places can become inaccessible or transformed. These changes feed the existing role-scoped temporal beliefs, so future character behavior can change because of what actually happened rather than because a prompt merely repeats a static persona.

## Delta against the delivered v281 archive

Hash comparison against `graphwrite-rpg_v281_canonical_timeline_temporal_beliefs.tar.gz`, excluding test caches/bytecode:

```text
7 files added
9 files modified
0 files removed
```

The pass is therefore additive/incremental rather than a rewrite.

## Release-gate wrapper note

The monolithic `qa/run_jdr_release_gate.sh` was also attempted under a bounded 105-second harness. Its real HTTP smoke completed and the 103 historical block completed green; the outer harness then timed out while entering the later fresh pytest processes, reproducing the late-wrapper behavior seen in prior passes. The later gates were therefore run in fresh processes and completed as a 48/48 v277-v282 block, with all v279-v282 probes green. This is reported as a harness/runtime-duration limitation rather than represented as a single completed monolithic gate.
