# Lot21 — Cohérence acquisition / `state_changes` (après aventure archives)

**Mission gratuite.** Aucun nouvel appel fournisseur. Aucune bascule bêta.

## Cause établie

À partir de la réponse fournisseur **capturée** dans `provider_effects` de la QA
`/tmp/talevyr-lot21-adventure-u211sul7` (commande `SubmitIntent`
`d475fb5177444c5b9baf7d2c5e9ee4cd`, effet `intent_pipeline:provider:001:sync`) :

```text
Les feuillets de la copie partielle sont rangés contre vous ; …
<gm_ruling>{"mode":"accept",…}</gm_ruling>
<state_changes>[]</state_changes>
```

Ce n’est **pas** une reconstruction : le champ `result_json.text` contient ce
bloc entier. Les `textPreview` versionnés seuls n’auraient pas permis de
distinguer « bloc absent » vs « liste vide ».

Enchaînement :

1. Déclaration joueur `Je prends les notes…` → `requested_change == possession`
   (déjà vrai avant l’extension du classificateur `emporte`/copie).
2. Contrat MJ : instruction `STATE MUTATION CONTRACT` + `Requested change: possession`.
3. Extraction : `split_changes` → `rows == []` (confirmation **explicite vide**, pas absente).
4. Validation : `apply_changes` acceptait `[]` comme refus / sans effet **même**
   lorsque la prose affirmait la prise (« rangés contre vous »).
5. Publication : le récit de réussite était rendu au joueur **sans** ligne
   `acquire` ni possession ledger.
6. Contournement historique du runner : clue via capacité **opérateur** après coup
   (`adv-land-clue-notes`) — hors chemin d’action joueur.

Incertitude restante : aucune sur ce turn (capture brute disponible). Les tours
antérieurs de la même scène n’ont pas tous une capture `result_json` aussi
complète ; on ne leur attribue pas ce diagnostic par défaut.

## Modification

Dans `branch_demo/state_changes.py` :

- Si `requested_change == possession`, liste `state_changes` vide, prose qui
  affirme une acquisition au joueur, et l’acteur **ne** détient pas déjà l’objet
  déclaré → `ValueError` (réparation bornée existante / sinon résultat non
  confirmé, sans publier l’acquis).
- Refus réel (`vous ne pouvez pas …`) + `[]` reste autorisé.
- Validations acteur / objet / détenteur / outcome / évidence inchangées.
- Pas de fallback opérateur automatisé.

### Portée (correctifs après `d3d1677`)

Deux faux négatifs permettaient encore « prose d’acquisition + `[]` accepté » :

1. **Objet déjà détenu trop large** — un contenant/outil en inventaire (ex. `sac`
   mentionné dans « range dans mon sac ») satisfaisait
   `_actor_already_holds_declared_item` alors que l’objet pris (ex. notes) était
   absent. Correction : retirer les compléments de contenant/instrument
   (`dans|avec mon/ma/…`, `in|with my/…`) avant le rapprochement inventaire ;
   seuls les jetons de l’objet pris/rangé comptent.
2. **Refus global** — un refus sur un autre objet (ex. registre) faisait
   retourner `False` pour toute la réponse, même si une autre clause affirmait
   une prise. Correction : détection **par clause** ; un refus n’annule pas une
   clause d’acquisition distincte.

Aucune exception nominative (`sac` / `notes` / `registre`). Aucune mutation
fabriquée depuis la seule prose.

## Preuve (action joueur, sans opérateur)

`tests/test_lot21_possession_grant_consistency.py` :

- capture land → rejet hors ligne ;
- refus réel → aucun objet ;
- narration + `[]` → pas de réussite silencieuse ;
- **contenant déjà détenu** → ne dispense pas de confirmer l’acquisition ;
- **même objet réellement détenu** → rappel/rangement + `[]` accepté ;
- **refus partiel + prise d’un autre objet** → confirmation requise ;
- repair simulé → `acquire` une seule fois (inventaire + ledger) ;
- `POST …/action` joueur + provider simulé → possession une fois ; rejeu
  `commandId` sans double ; relecture session → même détenteur.

Lot12 conservés : refus sans effet, confirmation manquante puis commit unique,
atomicité (hors test transfer sans `currentLocation` déjà fragile sur la branche).

## Clarifications de cadrage (PR / aventure)

- Pilotes de la scène archives : **agents** à répliques scriptées, pas des humains.
- Neutralisation du bruit PNJ : limitée aux runners QA, sujet distinct du runtime normal.
- Conséquence clue de la recette historique : ajoutée par **opérateur** après narration
  (contournement documenté, conservé comme trace).
- Correctif présent : possession via chemin MJ + `state_changes` validés.

## SHA / tests

Branche `qa/lot21-canon-choice-resume-recipe` — SHA du commit de cette mission
(rapporté dans le compte rendu / description PR #40).
