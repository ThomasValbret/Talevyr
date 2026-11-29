# WorldForge — note de coordination

**Branche courante :** `feature/wf5-gm-dossier`  
**Base :** empilée WF4 → … → `main` @ `acbd35d`  
**Aucun merge auto / déploiement / appel payant.**

## Jalons

| Vague | Statut | Branche / PR |
|---|---|---|
| WF1 infra + CI + producers + anti-fantasy | PR #45 | `feature/wf1-worldforge-foundation` |
| WF2 géographie réseau | PR #46 | `feature/wf2-playable-geography` |
| WF3 histoire + sociétés + initiative→effet | PR #47 | `feature/wf3-deep-history-societies` |
| WF4 PNJ + offscreen causal | PR #48 | `feature/wf4-inhabitants-memory` |
| WF5 dossier MJ | en cours | `feature/wf5-gm-dossier` |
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
| Histoire profonde | **ensemencée + initiative→effet (WF3)** |
| Dossier MJ riche | **vues + 5 questions persistantes (WF5)** |

## Prochaine commande utile

```bash
git checkout feature/wf1-worldforge-foundation
pytest tests/test_wf1_worldforge_foundation.py tests/test_lot38_causal_geography.py tests/test_lot39_causal_societies.py -q
```
