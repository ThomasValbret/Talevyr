# Lot38 — Reçu : première géographie causale jouable

**Branche :** `feature/lot38-causal-geography` (PR #43)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Dépendances et SHA (revérifiés 2026-11-29)

| Réf. | SHA observé |
|---|---|
| PR #41 tête | `121e309f25e5e9697ba2944a22e4631dfe130f07` (OPEN) |
| PR #42 tête | `1f328a8d4d1ee4bd45de86edfcbaa11dceea7398` (OPEN) |
| Code invariants lot37 testé | `67f295a03419665bfd524e3b5495b53dc3cd1481` (ancêtre de #43) |
| Base de branche lot38 | `1f328a8` |
| Code lot38 initial | `5b8eb42f6d4e1660efa473730582e7c76e004ede` |
| Code 38bis | `33c6d145e61c80202e79e4fda6ede7a00ad2988e` |
| Tête PR #43 | `78feb07160bc3cfd49012bad19ca0db93c7a070c` |

Écart documenté/réel résolu : tête #42 = `1f328a8` ; invariants = `67f295a` ; tête #43 = `78feb07` (inclut 38bis).

## Tranche livrée

Chaîne interrogable :

`milieu → contrainte/ressource → infrastructure (need/proposed/existing/practicable) → accès → activité → action joueur → conséquence campagne`

Mécanismes sélectionnés par **faits physiques structurés acceptés** (pas `if genre == …`, pas lexique de noms/summaries) :
- `pressure_barrier` (habitats / vide / différentiel)
- `hydrological_crossing` (niveau d’eau / hydrologie structurée)

Même contrats lieux / contraintes / accès / conséquences pour les deux.  
Une rivière structurée sans infra existante produit un **besoin** / proposition, pas un gué praticable inventé.

## Fichiers

| Artefact | Chemin |
|---|---|
| Module | `branch_demo/causal_geography.py` |
| Hook action | `inhabited_region.apply_player_population_act` (franchissement causal) |
| Empreinte | `world_content_fingerprint` inclut `causalGeography` baseline |
| Tests | `tests/test_lot38_causal_geography.py` |
| Trace causale | `qa/runtime/v282/lot38_causal_dependency_trace.json` |
| Pytest | `qa/runtime/v282/lot38_reverify_pytest.txt` |
| Cadrage | `docs/qa/LOT38_FUNCTIONAL_GEOGRAPHY_FRAME.md` |
| Réception 38bis | `docs/qa/LOT38BIS_CAUSAL_GEOGRAPHY_RECEIPT.md` |

## Qualification (recette) — OK

1. Deux lieux + faits physiques explicites  
2. Infrastructure + accès dérivés d’une barrière réelle (pas de confort inventé)  
3. Une contrainte changée (ids/graines stables) en overlay campagne  
4. Accès/activité différents + explication (`explain_causal_chain`)  
5. Action joueur affirmative seulement (`Je franchis…`) ; négation/question/hypothèse/citation refusées  
6. Sérialisation JSON → reprise ; `crossed` déplace l’acteur  
7. Journal historique durable (jamais tronqué) ; cache consultable borné  
8. Campagne B sans héritage des overrides/conséquences A  
9. Diversité mécanique à noms masqués (pression ≠ hydrologie)  
10. Idempotence `commandId`

```text
pytest tests/test_lot38_causal_geography.py \
       tests/test_lot37_hierarchical_world.py \
       tests/test_integration_41_seal_resume.py \
       tests/test_lot36_milieu_from_facts.py \
       tests/test_lot35_practice_resource_circuit.py -q
# 37 passed (revérifié 2026-11-29)
```

## Limites

- Une seule paire de lieux par document `causalGeography` dans cette tranche.
- Pas de moteur climatique / hydrologique / astronomique général.
- Franchissement branché sur déclaration joueur affirmative via le seam population.

## Critère de réussite

Une contrainte physique produit une différence d’action intelligible ; la conséquence est enregistrée en overlay campagne et reste cohérente après reprise ; la base réutilisable est inchangée.
