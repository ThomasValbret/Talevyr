# WF6 — Reçu : amorces + bancs + qualification préparée

**Branche :** `feature/wf6-hooks-qualification-prep` (base WF5)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Livré

- `generate_play_hooks_from_facts` / `attach_play_hooks` — amorces ignorables depuis faits acceptés
- Facettes enquête/romance/politique/exploration sans changer le canon
- Bancs A–E + `compare_masked_benches` / `masked_mechanical_export`
- Recette créative mise à jour (smoke WF6) ; **cases d’autorisation toujours vides**
- Matrice capacités finale dans `WORLDFORGE_COORDINATION.md`
- Tests `tests/test_wf6_hooks_qualification.py`

## Qualification

```text
pytest tests/test_wf6_hooks_qualification.py \
       tests/test_wf5_gm_dossier.py \
       tests/test_wf4_inhabitants_memory.py -q
```

## Impact joueur

Une amorce « difficulté matérielle » peut être ignorée : le modificateur d’accès / la contrainte restent ; seule l’invitation est écartée.

## Commit

| Réf. | SHA |
|---|---|
| Code WF6 | `ccfbf3812ba0debbbd39719d3200e3e595c8c4e5` |

