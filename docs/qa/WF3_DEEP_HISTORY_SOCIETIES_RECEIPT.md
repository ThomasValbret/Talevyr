# WF3 — Reçu : histoire ensemencée + sociétés composables

**Branche :** `feature/wf3-deep-history-societies` (base WF2)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Livré

- 3ᵉ régime `kinship_household` + axes composables (décision, accès, travail, parenté, sanction, légitimation)
- Histoire monde `seed_baseline_society_history` : 2–4 événements datés, traces matérielles, interprétations divergentes ; journal campagne isolé
- `record_unplanned_initiative` → `apply_initiative_institutional_effect` : réécriture pratique/accès si position OK, refus sinon
- Bancs A/B/C/E (`build_wf3_bench`) ; producteurs : compose_extra seulement si réseau géo prêt
- Tests `tests/test_wf3_deep_history_societies.py`

## Qualification

```text
pytest tests/test_wf3_deep_history_societies.py \
       tests/test_lot39_causal_societies.py \
       tests/test_wf1_worldforge_foundation.py \
       tests/test_wf2_playable_geography.py -q
# 34 passed
```

## Impact joueur

Un aîné de maisonnée qui convoque le conseil **modifie** statut de pratique + modificateur d’accès ; un membre périphérique est **refusé** (initiative loguée, pas d’effet).

## Commit

| Réf. | SHA |
|---|---|
| Code WF3 | `8e2131fab2a4dda3d8bf561dafb36fa990f047f6` |

