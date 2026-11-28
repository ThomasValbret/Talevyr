# Lot39bis — Réception : sociétés causales (six invariants)

**Branche :** `feature/lot39-causal-societies` (PR #44)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Dépendances (avant commit 39bis)

| Réf. | SHA observé |
|---|---|
| PR #41 | `121e309f25e5e9697ba2944a22e4631dfe130f07` |
| PR #42 | `1f328a8d4d1ee4bd45de86edfcbaa11dceea7398` |
| PR #43 | `78feb07160bc3cfd49012bad19ca0db93c7a070c` |
| PR #44 pré-39bis | `4f91e99bfb6bb5287d1bc6b29b3bbe4072129d33` |
| Code lot39 testé | `fe47ad2141ae89604cc31a517455734b477b519c` |

## Invariants

| # | Invariant | Preuve |
|---|---|---|
| 1 | Causes `verified` / `unverified` / `disputed` — champ rempli ≠ vérifié | `resolve_cause_status` ; `lot39bis_invariants.json` |
| 2 | Témoin direct seulement si présent ou source fiable | `present_ids=[]` → `rejectedWitnessClaims`, pas de mémoire directe |
| 3 | Rumeurs via canaux explicites (provenance, date, déformation, incertitude) | `transmit_rumour` / `rumourTransmissions` |
| 4 | Plusieurs souvenirs / personnage (pas d’écrasement) | deux événements → `inhabitant_memories` ≥ 2 |
| 5 | Connaissances consommées MJ/PNJ + filtrées par droits lecteur | `society_knowledge_prompt_frame` + `project_society_knowledge_for_reader` |
| 6 | Journal historique survit remplacement de pratique / départ | `replace_community_practice` / `mark_character_departure` |

## Contre-épreuves

- témoin absent
- fausse cause (non vérifiée)
- rumeur contradictoire (deux canaux)
- deux événements successifs
- reprise JSON
- seconde campagne isolée

## Qualification

```text
pytest tests/test_lot39_causal_societies.py \
       tests/test_lot38_causal_geography.py \
       tests/test_lot37_hierarchical_world.py \
       tests/test_integration_41_seal_resume.py -q
```

## Fichiers

| Artefact | Chemin |
|---|---|
| Module | `branch_demo/causal_societies.py` |
| Tests | `tests/test_lot39_causal_societies.py` |
| Preuve | `qa/runtime/v282/lot39bis_invariants.json` |
| Pytest | `qa/runtime/v282/lot39bis_pytest.txt` |

## Commit

| Réf. | SHA |
|---|---|
| Code 39bis | `c10ad658a27ab05b4a671d0a853c7ec1aa8a91eb` |
| Tête PR #44 | `41b2de949083131bca4f0e1d06cba59d7160518e` |

