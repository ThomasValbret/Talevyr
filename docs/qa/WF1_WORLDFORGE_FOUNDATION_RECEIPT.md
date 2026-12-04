# WF1 — Reçu : fondation WorldForge

**Branche :** `feature/wf1-worldforge-foundation`  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Livré

- [`branch_demo/world_producers.py`](../../branch_demo/world_producers.py) — catalogue + sélection factuelle + `apply_world_producers`
- [`branch_demo/generation_params.py`](../../branch_demo/generation_params.py) — params + provenance
- Câblage dans `attach_playable_region_to_world` (hierarchy / causal geo / societies)
- Anti-défaut fantasy : plan, studio, launch intent, router default vide, templates playable
- CI : `.github/workflows/worldforge-pytest.yml`
- Tests : `tests/test_wf1_worldforge_foundation.py`
- Coordination : `docs/qa/WORLDFORGE_COORDINATION.md`

## Qualification

```text
pytest tests/test_wf1_worldforge_foundation.py \
       tests/test_lot38_causal_geography.py \
       tests/test_lot39_causal_societies.py \
       tests/test_lot37_hierarchical_world.py \
       tests/test_integration_41_seal_resume.py -q
# 9 + 32 passed
```

## Limites

- Une paire géo par document (inchangé lot38).
- Sociétés toujours 2 régimes démo jusqu’à WF3.
- Stages prep 2–5 restent un split studio ; producteurs spécialisés s’ajoutent après playable attach.

## Commit

| Réf. | SHA |
|---|---|
| Code WF1 | `d82bd866079a87616d2b3e0db0f9b60c09404660` |

