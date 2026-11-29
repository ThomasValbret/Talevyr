# WF4 — Reçu : PNJ, mémoire unifiée, offscreen causal

**Branche :** `feature/wf4-inhabitants-memory` (base WF3)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Livré

- Biographies + routines liées aux pratiques (`attach_society_member_profiles`)
- Pont agrégat → membre société (`find_society_member_for_place` dans `individualize_from_population`)
- Horloge offscreen causale : `advance_causal_offscreen` mute pratique/accès/rumeur (branchée dans `advance_offscreen_affairs`)
- Ask société → événement `temporal_memory` (`unify_society_ask_into_temporal_memory`)
- Tests `tests/test_wf4_inhabitants_memory.py`

## Qualification

```text
pytest tests/test_wf4_inhabitants_memory.py \
       tests/test_wf3_deep_history_societies.py \
       tests/test_lot39_causal_societies.py -q
# 25 passed
```

## Impact joueur

Après 3 h d’absence fictionnelle, un modificateur d’accès et un statut de pratique changent hors scène ; un périphérique en entend parler par rumeur — pas seulement un résumé MJ.

## Commit

| Réf. | SHA |
|---|---|
| Code WF4 | `b95203cb95a88960ef4804b9718605438ba2545c` |

