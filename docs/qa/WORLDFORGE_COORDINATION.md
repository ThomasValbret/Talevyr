# WorldForge — note de coordination

**Branche courante :** `feature/wf1-worldforge-foundation`  
**Base :** `main` @ `acbd35d` (PR #41–#44 déjà fusionnées)  
**Aucun merge auto / déploiement / appel payant.**

## Jalons

| Vague | Statut | Branche / PR |
|---|---|---|
| WF1 infra + CI + producers + anti-fantasy | PR #45 | `feature/wf1-worldforge-foundation` |
| WF2 géographie réseau | en cours | `feature/wf2-playable-geography` |
| WF3 histoire + sociétés + initiative→effet | pending | — |
| WF4 PNJ + offscreen causal | pending | — |
| WF5 dossier MJ | pending | — |
| WF6 amorces + bancs qual | pending | — |

## Décisions WF1

1. Genre omis → `unspecified` (pas fantasy/medieval/iron silencieux).
2. Producteurs sélectionnés par faits physiques structurés (`world_producers.py`), branchés dans `attach_playable_region_to_world`.
3. `causal_geography` / `causal_societies` désormais sur le parcours prep réel (plus seulement les tests).
4. CI : `.github/workflows/worldforge-pytest.yml`.

## Matrice capacités (extrait)

| Domaine | Niveau après WF1 |
|---|---|
| Géographie causale | tested-sim + **câblée prep** |
| Sociétés | tested-sim + **câblée prep** |
| Registre producteurs | structure fonctionnelle |
| Params + provenance | structure fonctionnelle |
| CI | structure (workflow ajouté) |
| Histoire profonde | esquisse (WF3) |
| Dossier MJ riche | esquisse (WF5) |

## Prochaine commande utile

```bash
git checkout feature/wf1-worldforge-foundation
pytest tests/test_wf1_worldforge_foundation.py tests/test_lot38_causal_geography.py tests/test_lot39_causal_societies.py -q
```
