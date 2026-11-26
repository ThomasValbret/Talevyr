# Lot36 — Plan technique : milieu gouverné par les faits

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Aucun appel payant. Aucun déploiement.**

## Défaut démontré (avant correction)

À graine `3610`, mêmes ids/noms :

1. `_milieu_kind(genre, era)` classait `cyberpunk` et `near_future`/`far_future` comme `space`.
2. `build_milieu_sketch` collectait tags/histoire mais tirait implantation, subsistance, échanges, contrôle et passé dans **deux banques fixes** (`space` / `terrestrial`).
3. Un quartier terrestre respirable musical et un habitat orbital recevaient les **mêmes** activités, contrôles et métiers.

Chaîne concernée :

`enrich_world_from_provider_foundry` → `attach_playable_region_to_world` → `build_inhabited_region` → `build_milieu_sketch`.

## Correction

Nouveau module `branch_demo/milieu_sketch.py` (`milieu_sketch_v2`) :

| Dimension | Source |
|---|---|
| Genre / époque | métadonnées narratives (`constraints`) — **ne forcent pas** le vide/sas |
| Environnement physique | faits de lieu (environment, tags, résumé, activités) + indices studio surchargeables |
| Organisation sociale | institutions / dépendances / `requiresResourceController` ; foyer/artistique/coutume possibles sans guichet |

Compléments procéduraux : banques par environnement physique, uniquement pour dimensions manquantes, sans contredire faits acceptés.

Versions stampées : `inhabited_region_v2` + `milieu_sketch_v2`. Un artefact `ready` d’une version antérieure n’est **pas** régénéré silencieusement à la ré-attache.

Fonderie : `fold_foundry_milieu_facts` écrit dans les mêmes `places` / `milieuFacts` (pas de seconde source de vérité).

## Consommateurs

- Métiers, foyers, intérêts, observations, `dependsOn`, pratiques ordinaires (`build_inhabited_region`)
- Projection MJ/PNJ : `inhabited_region_for_prompt` + lignes `Milieu:` / `Ordinary practice:` dans `role_context`
- Scénario / ouverture : via `attach_playable_region_to_world` inchangé structurellement

## Recettes A–D

Voir `tests/test_lot36_milieu_from_facts.py` et `qa/runtime/v282/lot36_*.json`.
