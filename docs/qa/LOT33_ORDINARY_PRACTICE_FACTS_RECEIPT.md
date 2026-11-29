# Lot33 — Pratiques ordinaires du lieu jusqu’à la table

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Tête revue précédente :** `ce4fc42`  
**Aucun appel payant. Aucun déploiement.**

## Question MJ (par lieu)

Pour chaque lieu généré, le briefing porte :

| Question | Champ |
|---|---|
| Qu’y a-t-il ici ? | `mjBriefing.whatIsHere` (usage, présence, magnitude) |
| Qui peut savoir quoi ? | `mjBriefing.whoCanKnowWhat` (+ `ordinaryPractices.knownBy`) |
| Qu’est-ce qui a changé, quand et pourquoi ? | `mjBriefing.whatChanged` / `practice.whatChanged` |

## Trois régimes, un moteur

`ordinaryPractices` dérivées des lieux / foyers / institutions déjà générés :

- `hierarchical_institution` — décideur lié à l’institution ; témoins en `initiative_only`
- `family` — accord du foyer
- `informal_community` — `needs_accord` (réunir les voisins)

Une demande de changement distingue **veut** / **peut promettre** / **peut réaliser**. Sans autorité : accompagner, réunir, négocier avec un proche.

## Cause commune « heure » / « linge »

Les deux sont `ask_info` : consultation du savoir accessible sur une pratique ordinaire, jamais une réécriture durable.

## Variantes de réception

Même point de départ :

1. **Témoin** — sait, ne décide pas → initiative, aucun `practiceShift`
2. **Décideur** — `can_decide` → première différence concrète (`concreteDifference` / effet public lisible par un tiers)

Deux sièges : confidence privée visible seulement au destinataire.

## Trois opérations + versionnement

- Monde réutilisable : faits initiaux + pratiques + routes (durée auteur incluse dans le fingerprint)
- Scénario : personnes / enjeux de l’aventure
- Campagne : rencontres, confidences, actes

Deux mondes de même graine dont seule la durée d’une route auteur diffère → `worldVersionId` distincts.

## Preuves

- `qa/runtime/v282/lot33_player_excerpts.json` — déclarations, réponses brutes, faits monde
- `qa/runtime/v282/lot33_world_facts.json` — pratique + briefing
- `qa/runtime/v282/lot33_circulation.json`

## Frontière de simulation

| Moteur | Fournisseur (sim) |
|---|---|
| Cible, savoir accessible, capacité veut/promet/réalise, écriture durable, texte public des actes population | Voix / reformulation sous la décision |
| Versionnement (routes auteur, pratiques) | — |

## Régressions

```text
pytest tests/test_lot33_ordinary_practice_facts.py \
       tests/test_lot32_seek_arbitration_circuit.py \
       tests/test_lot31_seek_contact_and_layers.py -q
# 23 passed
```

## SHA testé

`f7330c24634ddcd65911feb4c05e5b8a9d6f233e` (poussé sur PR #41).
