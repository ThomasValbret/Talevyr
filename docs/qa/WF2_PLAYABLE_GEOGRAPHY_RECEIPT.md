# WF2 — Reçu : géographie jouable étendue

**Branche :** `feature/wf2-playable-geography` (base WF1)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Livré

- Réseau multi-lieux `causalGeographyNetwork` (routes, `durationHours`, praticabilité)
- Fondations d’établissement `settlementFoundations` / `whyHere` (resource, crossing, life_support) — pas de taverne/palais obligatoires
- Événement baseline géo avec trace matérielle (`baselineHistoricalEvents`)
- Bancs `fantasy_non_feudal` et `habitat_artificial` (`build_wf2_bench`)
- Producteurs : réseau auto si ≥3 lieux
- Tests `tests/test_wf2_playable_geography.py`

## Qualification

```text
pytest tests/test_wf2_playable_geography.py \
       tests/test_wf1_worldforge_foundation.py \
       tests/test_lot38_causal_geography.py -q
# 22 passed
```

## Impact joueur

Une contrainte `waterLevel=high` bloque le franchissement malgré une infra existante ; la passer à `low` réactive accès et activité — différence d’action intelligible.

## Commit

| Réf. | SHA |
|---|---|
| Code WF2 | `da05b01e6548933e2b5944bc5d0c5089f1290b64` |

