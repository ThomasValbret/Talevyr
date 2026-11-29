# Lot39 — Reçu : sociétés causales et histoire locale

**Branche :** `feature/lot39-causal-societies`  
**Base validée :** tête PR #43 (38bis)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Dépendances et SHA (au moment de l’ouverture)

| Réf. | SHA observé |
|---|---|
| PR #41 tête | `121e309f25e5e9697ba2944a22e4631dfe130f07` |
| PR #42 tête | `1f328a8d4d1ee4bd45de86edfcbaa11dceea7398` |
| PR #43 tête (38bis) | `78feb07160bc3cfd49012bad19ca0db93c7a070c` |
| Code 38bis | `33c6d145e61c80202e79e4fda6ede7a00ad2988e` |

Les SHA du commit lot39 et de la tête PR sont consignés en section « Commit » après push.

## Tranche livrée

Deux collectivités sur le **même environnement fonctionnel** (passage hydrologique partagé via `causalGeography`), organisations distinctes :

- `collective_stewardship` — assemblée / tours / accord oral
- `contractual_exchange` — contrats / teneur de termes

Différences structurelles (pas seulement noms) : `allocationRule`, `institutionForm`, `responsibilityKind`, verbes d’affordance, canal de connaissance.

Événement local à cause vérifiable → effets sur activité + pratique + connaissances inégales de deux habitants → initiative hors scénario → sauvegarde / reprise → isolation campagne B.

## Fichiers

| Artefact | Chemin |
|---|---|
| Module | `branch_demo/causal_societies.py` |
| Hook population | `inhabited_region.apply_player_population_act` (ask + initiative) |
| Empreinte | `world_content_fingerprint` → `causalSocieties` |
| Schéma | `docs/qa/LOT39_CAUSAL_SOCIETIES_SCHEMA.md` |
| Tests | `tests/test_lot39_causal_societies.py` |
| Exemple collectivités | `qa/runtime/v282/lot39_communities_example.json` |
| Trace causale | `qa/runtime/v282/lot39_causal_dependency_trace.json` |
| Pytest | `qa/runtime/v282/lot39_pytest.txt` |

## Qualification (recette simulée)

1. Génération sans scénario imposé (`build_societies_bench` / `simulated_local_v1`)
2. Différences structurelles (`societies_differ_structurally`)
3. Événement `ford_scour` / `player_damaged_ford_marker` avec cause `verifiable`
4. Date, cause, effets, témoins dans `historicalJournal`
5–6. Interrogation steward vs périphérique → `full_witness` ≠ `partial_rumour`
7. Initiative non prescrite (`scenarioPrescribed: false`)
8. JSON serialize / resume conserve journal + connaissances
9. Campagne B : journal / knowledge vides ; empreinte baseline inchangée

```text
pytest tests/test_lot39_causal_societies.py \
       tests/test_lot38_causal_geography.py \
       tests/test_lot37_hierarchical_world.py \
       tests/test_integration_41_seal_resume.py -q
# 26 passed
```

## Limites

- Deux régimes exemplaires (collectif / contractuel), pas une taxonomie universelle.
- Qualité créative réelle hors périmètre (fournisseur simulé uniquement).
- Pas de quotas de population ni templates narratifs obligatoires.
- PR #43 (38bis) reste distincte ; aucune fusion automatique.

## Critère de réussite

Les organisations sociales découlent de l’environnement partagé et de l’histoire locale ; leurs différences modifient pratiques, responsabilités, connaissances et initiatives joueur de façon vérifiable.

## Amendement 39bis

Réception corrective : `docs/qa/LOT39BIS_CAUSAL_SOCIETIES_RECEIPT.md`  
Recette créative (sans appel) : `docs/qa/LOT39_CREATIVE_QUALIFICATION_RECIPE.md`  
Plan d’intégration : `docs/qa/INTEGRATION_41_44_PLAN.md`

## Commit

| Réf. | SHA |
|---|---|
| Code lot39 | `fe47ad2141ae89604cc31a517455734b477b519c` |
| Reçus SHA | `a610ab2` / `0a21d8e83779d4550569224b103fc56085f676cd` |
| Tête PR lot39 | `04aaf46d5595811971ccbdf41dd839d28146e0ea` |
