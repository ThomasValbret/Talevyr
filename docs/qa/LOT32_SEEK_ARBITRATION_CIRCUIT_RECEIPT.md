# Lot32 — circuit intention → destinataire → arbitrage → écriture → texte public

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Tête revue précédente :** `40f91b5`  
**Périmètre :** aucun appel payant, aucun déploiement ; fournisseur `sim-lot32` uniquement.

## Contradictions lot31 reproduites puis corrigées

| Déclaration | Avant (`40f91b5`) | Après |
|---|---|---|
| « Quel est le prochain créneau ? » | `practice_shift` (mot « créneau ») | `ask_info` — aucune pratique modifiée |
| « Je ne promets rien » | `promise` (token « promet ») | `refusal_or_abstention` — PNJ non engagé |
| Abstention + reçu | texte public d’acceptation + 2 refus en mémoire | texte « aucun engagement » + 1 refus ; le sim menteur est écrasé |

## Circuit tracé (interfaces `/api/play/*`)

1. **Déclaration** `/sessions/{id}/action`  
2. **Destinataire** = fil `populationConversations[actorId]` (pas un `lastPopulationAct` global)  
3. **Arbitrage** = décision moteur (`accept` / `condition` / `refuse` / `abstain` / réponse d’info)  
4. **Écriture durable** = `campaignContinuity.populationContinuity` (qui / envers qui / à quoi ; `executed: false`)  
5. **Texte lu** = `publicHint` moteur, même si le fournisseur simule une acceptation

Preuves : `qa/runtime/v282/lot32_player_excerpts.json`, `lot32_reuse_proof.json`, `lot32_circulation.json`.

## Responsabilités conservées

- **Monde** (`reusableWorld`) : faits de départ scellés ; fingerprint / contenu inchangés après jeu.  
- **Campagne** : overlays (promesses, refus, pratiques) propres à la table.  
- **Scénario** : situation + évolutions possibles ; abandon sans tirer d’événements.

## Multijoueur / idempotence / confidentialité

- Deux PJ → deux fils ; chaque réponse et souvenir reviennent au bon interlocuteur.  
- Même `X-Command-Id` rejoué → un seul effet ; deux commandes distinctes au même texte → deux prises de parole (`actKey`).  
- Confidence `sharedWith=private` visible seulement aux `recipients` / `towardActorId`.  
- Effet public de pratique (`concreteDifference`) lisible sans connaître l’échange privé.

## Frontière de simulation

| Autorité moteur | Fournisseur (sim) |
|---|---|
| Qui est trouvé, décision accept/condition/refus, faits durables, texte public des actes population | Couleur narrative **sous** la décision ; jamais une acceptation si le moteur a refusé |
| Practice shift seulement avec implementer + différence concrète | Ne décide pas le changement de pratique |
| Idempotence commande / fil par locuteur | — |

## Réutilisation A / B / autonome

Deux campagnes + une partie `autonomous_scenario` sur la **même** version de monde retrouvent les mêmes faits initiaux (comparaison de contenu **indépendante** de `world_content_fingerprint`). Une autre route auteur (autre seed) est distinguable. Voir `lot32_reuse_proof.json`.

## Régressions exécutées

```text
pytest tests/test_lot32_seek_arbitration_circuit.py tests/test_lot31_seek_contact_and_layers.py -q
# 16 passed
```

## SHA testé

Renseigné au push sur la PR #41.
