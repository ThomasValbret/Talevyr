# Lot38 — Reçu : première géographie causale jouable

**Branche :** `feature/lot38-causal-geography`  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Dépendances et SHA

| Réf. | SHA observé |
|---|---|
| PR #41 tête | `121e309f25e5e9697ba2944a22e4631dfe130f07` (OPEN) |
| PR #42 tête | `1f328a8d4d1ee4bd45de86edfcbaa11dceea7398` (OPEN) |
| Code invariants lot37 testé | `67f295a03419665bfd524e3b5495b53dc3cd1481` |
| Base de branche lot38 | `1f328a8` |
| Code lot38 / SHA exécuté | `5b8eb42f6d4e1660efa473730582e7c76e004ede` |
| Candidat / tête PR lot38 | `db31c06cba4924e419141d94024d27bd8181fc27` |

Écart documenté/réel résolu : la tête PR #42 est bien `1f328a8` ; le code des invariants reste `67f295a`.

## Tranche livrée

Chaîne interrogable :

`milieu → contrainte/ressource → infrastructure (justifiée par barrière) → accès → activité → action joueur → conséquence campagne`

Mécanismes sélectionnés par **faits physiques acceptés** (pas `if genre == …`) :
- `pressure_barrier` (habitats / vide / différentiel)
- `hydrological_crossing` (niveau d’eau / rive)

Même contrats lieux / contraintes / accès / conséquences pour les deux.

## Fichiers

| Artefact | Chemin |
|---|---|
| Module | `branch_demo/causal_geography.py` |
| Hook action | `inhabited_region.apply_player_population_act` (franchissement causal) |
| Empreinte | `world_content_fingerprint` inclut `causalGeography` baseline |
| Tests | `tests/test_lot38_causal_geography.py` |
| Trace causale | `qa/runtime/v282/lot38_causal_dependency_trace.json` |
| Pytest brut | `qa/runtime/v282/lot38_pytest.txt` |
| Cadrage | `docs/qa/LOT38_FUNCTIONAL_GEOGRAPHY_FRAME.md` |

## Qualification (recette)

1. Deux lieux + faits physiques explicites  
2. Infrastructure + accès dérivés d’une barrière réelle (pas de confort inventé)  
3. Une contrainte changée (ids/graines stables) en overlay campagne  
4. Accès/activité différents + explication (`explain_causal_chain`)  
5. Action joueur (`Je franchis le sas` / `le gué`)  
6. Sérialisation JSON → reprise  
7. Conséquence historique conservée même après re-blocage  
8. Campagne B sans héritage des overrides/conséquences A  
9. Diversité mécanique à noms masqués (pression ≠ hydrologie, mêmes kinds d’arêtes)

## Résultats

```text
pytest tests/test_lot38_causal_geography.py \
       tests/test_lot37_hierarchical_world.py \
       tests/test_integration_41_seal_resume.py \
       tests/test_lot36_milieu_from_facts.py -q
# 32 passed

pytest tests/test_lot35_practice_resource_circuit.py -q
# (voir lot38_pytest.txt)
```

## Limites

- Une seule paire de lieux par document `causalGeography` dans cette tranche.
- Pas de moteur climatique / hydrologique / astronomique général.
- Le franchissement est branché sur la déclaration joueur via le seam population ; d’autres verbes d’exploration restent hors périmètre.

## Critère de réussite

Une contrainte physique produit une différence d’action intelligible ; la conséquence est enregistrée en overlay campagne et reste cohérente après reprise ; la base réutilisable est inchangée.

## Amendement 38bis

Réception corrective : `docs/qa/LOT38BIS_CAUSAL_GEOGRAPHY_RECEIPT.md`  
SHA 38bis : `33c6d145e61c80202e79e4fda6ede7a00ad2988e`

