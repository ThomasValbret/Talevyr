# WorldForge — note de coordination

**Branche courante :** `feature/wf6-hooks-qualification-prep`  
**Base :** empilée WF5 → … → `main` @ `acbd35d`  
**Aucun merge auto / déploiement / appel payant.**

## Jalons

| Vague | Statut | Branche / PR |
|---|---|---|
| WF1 infra + CI + producers + anti-fantasy | PR #45 | `feature/wf1-worldforge-foundation` |
| WF2 géographie réseau | PR #46 | `feature/wf2-playable-geography` |
| WF3 histoire + sociétés + initiative→effet | PR #47 | `feature/wf3-deep-history-societies` |
| WF4 PNJ + offscreen causal | PR #48 | `feature/wf4-inhabitants-memory` |
| WF5 dossier MJ | PR #49 | `feature/wf5-gm-dossier` |
| WF6 amorces + bancs qual | PR (à ouvrir) | `feature/wf6-hooks-qualification-prep` |

## Décisions WF1

1. Genre omis → `unspecified` (pas fantasy/medieval/iron silencieux).
2. Producteurs sélectionnés par faits physiques structurés (`world_producers.py`), branchés dans `attach_playable_region_to_world`.
3. `causal_geography` / `causal_societies` désormais sur le parcours prep réel (plus seulement les tests).
4. CI : `.github/workflows/worldforge-pytest.yml`.

## Matrice capacités (finale WF1–WF6, simulé)

| Domaine | Niveau |
|---|---|
| Géographie causale | tested-sim + câblée prep + réseau multi-lieux (WF2) |
| Sociétés | tested-sim + 3 régimes composables + initiative→effet (WF3) |
| Histoire | ensemencée monde + journal campagne isolé (WF3) |
| PNJ / mémoire | routines + pont agrégat + temporal unify (WF4) |
| Offscreen | mutation accès/pratique/rumeur (WF4) |
| Dossier MJ | vues monde/région/scène + 5 questions (WF5) |
| Amorces | faits → hooks ignorables + facettes genre (WF6) |
| Bancs qual | A–E déterministes + export masqué (WF6) |
| CI | `.github/workflows/worldforge-pytest.yml` (lots 35–39 + WF1–6) |
| Qualif créative payante | **non lancée** — cases d’autorisation vides |

## Prochaine commande utile

```bash
pytest tests/test_wf6_hooks_qualification.py tests/test_wf5_gm_dossier.py \
       tests/test_wf4_inhabitants_memory.py tests/test_wf3_deep_history_societies.py -q
```
