# Lot38bis — Réception : géographie causale (six invariants)

**Branche :** `feature/lot38-causal-geography` (PR #43)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**  
**PR #43 reste distincte des développements lot39.**

## Dépendances et SHA (avant commit 38bis)

| Réf. | SHA observé |
|---|---|
| PR #41 tête | `121e309f25e5e9697ba2944a22e4631dfe130f07` (OPEN) |
| PR #42 tête | `1f328a8d4d1ee4bd45de86edfcbaa11dceea7398` (OPEN) |
| Code lot38 testé (pré-38bis) | `5b8eb42f6d4e1660efa473730582e7c76e004ede` |
| Tête PR #43 avant 38bis | `f4c7cbdfa628289605230f4178005dabbf9bb375` |

## Commit

| Réf. | SHA |
|---|---|
| Code 38bis | `33c6d145e61c80202e79e4fda6ede7a00ad2988e` |
| Tête PR #43 (reçus) | `7185629df5ffe9892cad024434dd1c3dfda82cd5` |


## Invariants vérifiés

| # | Invariant | Preuve |
|---|---|---|
| 1 | Faits physiques structurés et acceptés > descriptions / noms / lexique | `select_mechanism_ids` ignore « Gué » / « sas » / « Autrefois rivière » sans faits ; `lot38bis_invariants.json` → `lexicalTrapMechanisms: []` |
| 2 | Échelle d’existence : besoin ≠ proposée ≠ existante ≠ praticable | Rivière structurée → `infrastructureNeeds` + infra `proposed` + `practicable: false` (`infrastructure_proposed_not_existing`) |
| 3 | Intention joueur : négation / question / hypothèse / citation ≠ franchissement | `classify_crossing_utterance` — cinq cas dans la preuve JSON |
| 4 | `crossed` ⇒ déplacement acteur (`currentLocation` / `currentLocationId`) ou refus cohérent | `attempt_causal_crossing` + `_move_actor_to_place` ; test `test_crossed_moves_actor` |
| 5 | Journal durable vs cache consultable | `historicalJournal` jamais tronqué ; `consequencesCache` borné à 40 |
| 6 | Idempotence `commandId` | Même `commandId` → un seul événement journal + un seul déplacement |

## Fichiers

| Artefact | Chemin |
|---|---|
| Module | `branch_demo/causal_geography.py` |
| Empreinte (existence + needs) | `branch_demo/world_campaign_layers.py` |
| Tests | `tests/test_lot38_causal_geography.py` |
| Preuve invariants | `qa/runtime/v282/lot38bis_invariants.json` |
| Pytest | `qa/runtime/v282/lot38bis_pytest.txt` |
| Reçu lot38 (historique) | `docs/qa/LOT38_CAUSAL_GEOGRAPHY_RECEIPT.md` |

## Qualification

```text
pytest tests/test_lot38_causal_geography.py \
       tests/test_lot37_hierarchical_world.py \
       tests/test_integration_41_seal_resume.py \
       tests/test_lot36_milieu_from_facts.py \
       tests/test_lot35_practice_resource_circuit.py -q
# 37 passed
```

## Limites (inchangées)

- Une paire de lieux par document `causalGeography`.
- Pas de moteur géophysique général.
- Franchissement branché sur déclaration joueur affirmative uniquement.

## Critère de réussite 38bis

Les six invariants tiennent sous tests et preuve ciblée ; le journal historique n’est pas perdu par troncature ; la PR #43 n’absorbe pas le lot39.
