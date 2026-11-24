# Graphwrite-RPG v288 — Ten-Turn Playtest Adaptation

## Executive result

v288 was driven by a twelve-turn table run rather than by another static feature list. The baseline exposed four problems that were individually plausible in unit tests but damaging in play:

1. `Move` declared `roll:false` yet still rolled a d20.
2. AI players had a structured action catalogue in runtime state, but their generation prompt did not expose it, so natural French actions could collapse back to `freeform`.
3. the initial deterministic opening could mix a high-fantasy world with an unrelated default scenario/cast and untranslated English seed prose;
4. under the Economy generation profile, the pre-action AI decision could be charged to the previous completed turn, causing the narrative-floor reservation to deny the next player-AI call.

All four are corrected.

## Baseline play observation

The first play run stalled in round 1. Movement rolled despite being declared automatic; Sable's French search wording was treated as `freeform`; Bram's mechanically explicit protective action entered semantic clarification; and the opening mixed fantasy with unrelated scenario framing. This run was retained as diagnosis rather than treated as a release result.

## Final twelve-turn run

The corrected run uses:

- Graphwrite Adventure;
- Sunfall Realms explicitly selected;
- scenario/cast omitted intentionally to exercise defaults;
- one human, Bram, Sable and one low-density NPC;
- Economy generation policy;
- one narrative-first GM beat after each resolved turn;
- a scripted provider so the run is deterministic and reproducible.

Final metrics:

```
turnCount                    12
finalRound                   4
participation                3 / 3 / 3 / 3
stalls                       0
aiFreeformMisclassifications 0
AI distinct player actions   6
no-roll actions that rolled  0
structured actor calls       9
GM calls                     12
clarity calls                0
scene progress               7
scene threat                 3
```

The selected content is now coherent by default:

```
world    sunfall_realms_high_fantasy
rules    graphwrite_adventure
cast     sunfall_adventuring_band
scenario vault_under_sapphire_way
```

## Opening changes

The local French fallback removes obviously English authored seeds instead of producing bilingual table prose, and hides placeholder fronts such as `Unshaped pressure / hold leverage`. Balanced/Rich preparation can still use the existing one-call provider opening for specificity. v288 fixes its integration: a successful provider opening replaces the already-visible bootstrap history event and refreshes the location baseline rather than leaving the player-facing history stale.

## Participation changes

Structured AI actors now see the actions that their current sheet/runtime actually permits, including action/movement/reaction costs, formula/no-roll information and target policy. Their `ACTION/TARGET/TEXT` contract separates mechanical grounding from table prose without an extra call.

Nonsemantic structured actions are treated as already mechanically clear. Semantic actions retain clarification capability.

The generation-budget fix is also a participation fix: companion/NPC decision calls made immediately before `submit_action` are charged to the upcoming turn so the Economy profile can fund both that decision and the reserved GM narration.

## Epistemic status

This is a structural playtest with a scripted provider. It demonstrates that twelve turns can flow without the previously observed stalls and classification errors. It does not establish real-model narrative quality, fun, encounter balance or one-hour campaign quality.

## Validation

- v288 dedicated: 9 passed;
- v287 + v288 focused: 22 passed;
- v277→v288 modern block: 125 passed;
- supported historical/security/privacy block: 103 passed;
- v287 rule probe: ok;
- v288 twelve-turn probe: ok.

## Final release validation

After versioning to `0.2.88`:

- supported historical/security/privacy block: **103 passed**;
- modern v277→v288 block: **125 passed**;
- v288 dedicated: **9 passed**;
- accumulated probes v279→v288: all completed successfully when run in their supported fresh processes (the long combined probe wrapper exceeded the external harness lifetime after v286, so the remaining v287/v288 probes were rerun separately and passed);
- HTTP smoke: **status ok**, 5 turns, scene resolved, progress 4/4, save successful;
- OpenAPI identity: `Graphwrite-RPG 0.2.88`;
- Python compile and main play/table JavaScript syntax checks: green.

Exact v287→v288 source delta after cleaning runtime/test artifacts:

```
5 files added
7 files modified
0 files removed
```
