# Lot21 — short adventure QA receipt (archives / registre)

Isolated QA only. Beta untouched. Envelope: **gpt-6-luna / default**, **≤ 0,10 USD**, **≤ 12** provider attempts (all roles + retries).

## Scene

- Location: Archives du Relais (fermeture imminente).
- NPC: Mira Quill (greffière) must leave with the official register.
- PCs: Kite Vale, Soren Voss — **agent** pilots (not humans), each scoped to own actor + public facts.
- Opening stakes clear; approaches open (negotiate / partial copy / other).

## Spend (estimate, not invoice)

| Segment | Sends | Estimated USD |
|---------|------:|--------------:|
| Initial play (7 interventions) | 7 | 0.00498974 |
| Continue (copy + escort + confirm) | +3 → 10 | 0.00949797 |
| Land take notes | +1 → **11** | **0.01147346** |
| Ceiling | 12 | 0.10 |

Basis: default barème on reported usage tokens (`measuredUsd` per call). Not an OpenAI invoice.

## Significant exchanges (abridged)

1. **Kite** opens: ask for one minute before closing.
2. **Mira**: yes if she keeps the register; can check an entry, no leaving the volume behind.
3. **Soren** observes; **MJ** points the annex copy desk.
4. **Kite** offers quiet exit help for limited consultation → commitment preview **rejected** (pre-seed terms clash) while fiction later accepts the deal.
5. **Soren** asks for partial copy; **Mira** allows annex desk, designated sheets only, before she leaves with the register.
6. **Kite** asks exact pages; **Mira** names Enceinte antiradiation + reappeared-object entry.
7. **Soren** performs the partial copy; **MJ** narrates notes taken; **Mira** asks to be escorted out quietly.
8. **Soren** takes the notes; durable **clue** `partial-copy-notes-antiradiation` retained (shared; both players see it).

## Choices actually made

- Kite: negotiate, offer quiet handoff, clarify terms, confirm outcome, escort.
- Soren: observe, request partial copy, support limited consult, perform copy, take notes.

## NPC initiative

Mira keeps the register, bounds access (desk + designated sheets + time), then reclaimsthe volume and requests a quiet exit escort.

## Durable consequence

- **clue** `partial-copy-notes-antiradiation` — Notes — Enceinte antiradiation (document), shared, present in ledger and actor-scoped GET for both PCs.
- Commitment `quiet-handoff` stayed `offered` (not activated); escort agreement remains narrative.

## Defects fixed in isolated env

1. **Pre-seed offered commitment** with fixed terms → later personal offer → `conversation_commitment_unconfirmed`. Fix: do not pre-seed offered commitment text in the adventure scene script.
2. **NPC meta-beat history noise** (`npc_*` pulses). Fix: noop `_append_npc_*_history` during adventure runners.
3. **`requested_change` missed** `j’emporte` / copy-note production → GM could narrate a take without mandatory `state_changes`. Fix: extend classifier in `branch_demo/state_changes.py` (verified). This turn still needed a grounded operator clue commit because GM omitted a valid acquire row.

## Artifacts

- QA root: `/tmp/talevyr-lot21-adventure-u211sul7`
- Report: `qa/runtime/lot21_adventure/adventure_report.json`
- Scripts: `qa/lot21_short_adventure_scene.py`, `qa/lot21_short_adventure_continue.py`, `qa/lot21_short_adventure_land_consequence.py`
