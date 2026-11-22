# Lot22 — Recette créative réelle (préparation uniquement)

**Statut :** non exécutée. Aucun appel payant dans les passes Lot22.  
**Prérequis techniques :**  
- chaîne déterministe + wiring parcours normal verts  
  (`test_lot22_world_prep_priority`, `test_lot22_world_prep_normal_path`)  
- artefacts **réellement utilisés par le jeu** : `state.worldPrep.acceptedWorld` /
  `acceptedScenario` produits par le DAG async (`world_context` → `scenario_plan`),
  consultés via `gm_accepted_prep_context` / `build_role_context(gm_presenter)`.

## Objectif

Évaluer la **qualité narrative** des artefacts acceptés du parcours normal
(pas seulement la chaîne déterministe isolée ni des packs non reliés).

## Périmètre proposé

| Paramètre | Valeur |
|---|---|
| Création | bootstrap staged + `preparation/tick` jusqu’à artefacts acceptés |
| Étendue monde | `medium` (cast > 8, conservation après relecture) |
| Genre | `fantasy` (contraintes genre dans le dossier accepté) |
| Politique coût | `rich` (`world_foundry` → `creative_critique` → plan/cast/opening) |
| Mode | session jetable / DB isolée — **pas** de bascule bêta |
| Lots PNJ | ≥2 lots si population > préférence deep-sim |
| Ouverture | uniquement après `world_prep_opening_blockers(state) == []` |

Hors périmètre v1 : multi-scénarios campagne longue, réparation illimitée, UI lobby complète.

## Artefacts à scorer (ceux du jeu)

1. `worldPrep.plan.steps.physical_world` … `present_state` (acceptés)
2. `worldPrep.acceptedWorld` (places, institutions, characters, categories, constraints)
3. `worldPrep.acceptedScenario` (regionPlaceIds, personalStakes→PJ, openApproaches+conséquences, optionalThreads, concretePlaces)
4. Projections MJ : `build_role_context(..., role='gm_presenter')['acceptedWorldPrep']`
5. Évolutions : `eventLog` / conséquences canoniques après un événement enregistré

## Estimation d’appels (ordre de grandeur)

| Étape DAG / artefact | Tâche provider | Appels estimés |
|---|---|---|
| world_context | `world_foundry` | 1–2 |
| world_context | `creative_critique` | 1 |
| scenario_plan | `scenario_plan` | 1–2 |
| npc_and_cast | `npc_and_cast` (+ lots) | 1–3 |
| opening_frame | `opening_frame` | 1 |
| **Nominal rich** | | **5–10** |
| **+ 2 repairs** | | **7–12** |

## Budget proposé (autorisation séparée)

| Poste | Proposition |
|---|---|
| Plafond spend | **USD 2.00** hard stop |
| Plafond appels | **12** |
| Modèle défaut | même tier Lot21 post-flex (documenter au run) |
| Critère d’arrêt | artefacts acceptés + ouverture possible **ou** budget épuisé avec `ready=false` |

## Critères d’évaluation qualité (humain)

1. Cohérence géographie ↔ institutions ↔ personnages (ids stables).
2. Enjeux personnels liés aux vrais PJ / attaches.
3. Lieux concrets ; ≥2 approches à conséquences distinctes ; intrigues facultatives.
4. Antagoniste / énigme concrète si le genre le demande.
5. Secrets limités au lecteur autorisé (self / GM).
6. Distinction de genre respectée dans le fond.
7. Après reprise / invalidation de choix : artefacts encore cohérents avec le parcours normal.

## Procédure d’exécution (future)

1. Isoler `DB_PATH` ; lever pause inference uniquement pour la fenêtre autorisée.
2. Bootstrap staged + politique `rich` ; tick jusqu’à acceptation ; journaliser `task_id` / tokens / coût.
3. Exporter `worldPrep` + `preparationArtifacts` + reçu coût.
4. Revue humaine sur les artefacts listés ci-dessus.
5. Livrer `docs/qa/LOT22_CREATIVE_RECIPE_RECEIPT.md`.
