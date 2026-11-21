# Lot 21 — Prochain scénario court MJ (préparation, sans appel payant)

**Statut :** préparation uniquement. Aucune inférence fournisseur.  
**Contexte :** correctif d’attestation clôturé en bêta (`778d6d4…`).

## Défauts encore ouverts (dépôt)

1. **Cohérence du canon** — propositions de conséquences vs faits canoniques déjà établis ; risque de re-proposer un état déjà résolu ou de mélanger visibilités actors/shared.
2. **Conséquences des choix** — un choix joueur doit laisser une trace durable consultable (`canonical-consequences` acteur-lié + historique), sans inventer un effet non grounded.
3. **Reprise** — après pause / rechargement de branche / remplacement de native, le MJ et le joueur retrouvent le même canon et le même point de reprise sans doublon d’événement.

## Scénario court proposé (déterministe + LLM optionnel séparé)

Espace / partie **QA synthétique** dédiée (pas les parties historiques personnelles).

| Étape | Attendu sans API payante |
|---|---|
| A. État initial figé | Fixture locale ou save QA avec 1 indice privé (acteur A) + 1 engagement `offered` |
| B. Lecture joueur | `/view` + `/canonical-consequences` (sans actorId client) → seul le connu de A |
| C. Choix explicite | Action / acceptation d’engagement via chemin joueur existant (ou commit opérateur documenté) |
| D. Canon après choix | Record mis à jour ; pas de fuite vers acteur B ; historique append-only |
| E. Reprise | Save → restore (ou rechargement session) → mêmes records + revision cohérente |
| F. MJ | `/gm-regie` voit le digest opérateur ; ne réécrit pas le privé joueur sans accept |

## Hors périmètre de cette préparation

- Appels `gm_presenter` / Flex 429 / nouveau financement
- Requalification des two attempts `uncertain` historiques
- Modification des sept parties de production

## Critère de réussite futur

Une recette exécutée montre A→E sur le vrai pipeline bêta ; la partie F cognitive payante reste une admission distincte.
