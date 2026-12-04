# WF5 — Reçu : dossier MJ vivant

**Branche :** `feature/wf5-gm-dossier` (base WF4)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Livré

- `gm_world_view` / `gm_region_view` / `gm_scene_view` (secrets filtrés hors rôle MJ)
- `gm_mandate_answers` : 5 questions du mandat depuis faits persistants
- Branche dans `role_context` (`gmLivingDossier`) + frame qui **consomme** régimes/mécanismes
- Tests `tests/test_wf5_gm_dossier.py`

## Qualification

```text
pytest tests/test_wf5_gm_dossier.py \
       tests/test_wf4_inhabitants_memory.py \
       tests/test_wf3_deep_history_societies.py \
       tests/test_lot39_causal_societies.py -q
# 29 passed
```

## Impact MJ

Le prompt GM affiche HERE/NOW, WHO KNOWS, CHANGED, WHY, WITHOUT PCS à partir du journal/overlay — pas d’invention LLM.

## Commit

| Réf. | SHA |
|---|---|
| Code WF5 | `335fa438a60c8d9dabf71d6fe0f6375a15e169f7` |

