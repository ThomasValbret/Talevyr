# Lot22 — Raccord parcours normal (après PR #41)

**Référence :** PR #41 @ `dba7f8e`. Aucun appel payant. Aucun déploiement.

## Ce qui est raccordé

| Zone | Changement |
|---|---|
| **creative_critique** | Appel wrapper avec `budget=`, `state=`, `task_id='creative_critique'` ; réservation rôle `creative_critique` |
| **Étapes requises** | Sans fournisseur / sans budget / échec ⇒ `incomplete` + `effectApplied=false` ; `not_required` préservé |
| **foundry → critique** | Preuve via `_call_chat_provider_with_budget` + réponses simulées |
| **Contrat ↔ DAG** | `materialize_world_artifacts_for_session` / `materialize_scenario_artifact_for_session` dans `world_context` / `scenario_plan` (pas de 2ᵉ orchestre) |
| **Validation** | IDs stables même noms longs ; artefacts provisoires vs acceptés ; enjeux liés aux PJ ; approches à conséquences distinctes ; genre ; ouverture bloquée si incomplet |
| **Persistance / reprise** | `state.worldPrep` + invalidation `campaign_frame` ; reprise sans régénérer l’accepté |
| **Projections** | Contexte MJ depuis documents acceptés ; secrets filtrés par viewer/rôle (pas par seul `character_id`) |

## Preuves

```text
pytest tests/test_lot22_world_prep_priority.py tests/test_lot22_world_prep_normal_path.py -v
# 11 passed
```

Couvre notamment : population > 8 après création/relecture ; ouverture bloquée puis autorisée ; reprise nouvel interpréteur ; invalidation sur choix ; lieux/ids stables ; secrets par lecteur ; foundry→critique simulé.

## Recette créative

Actualisée : `docs/qa/LOT22_CREATIVE_RECIPE_PREP.md` — évalue les artefacts **acceptés** du parcours normal (`worldPrep.accepted*`), pas seulement la chaîne déterministe isolée.
