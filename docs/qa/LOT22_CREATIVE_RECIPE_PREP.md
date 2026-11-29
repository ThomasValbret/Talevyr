# Recette créative réelle — monde/scénario (après Lot23)

**Statut :** non exécutée. Aucun appel payant sans autorisation distincte.

## Chaîne à évaluer

Hybride **procédural + LLM**, pilotée par les choix de table :

1. Socle procédural (`world_studio` / intent / densité)
2. `world_foundry` → enrichit géographie, histoire, factions, pressions
3. `creative_critique` → révise sans inventer un scénario nommé d’avance
4. `scenario_plan` → dossier local référencant le monde + PJ
5. `npc_and_cast` → objectifs/connaissances ; sync dans `acceptedWorld`
6. Ouverture seulement si artefacts acceptés

**Artefacts scorés :** `worldPrep.acceptedWorld`, `worldPrep.acceptedScenario`, projections MJ (`acceptedWorldPrep`).

Les sorties LLM doivent être **visibles dans ces documents** (pas seulement dans `preparedScenario.provider*`).

## Périmètre d’essai

| Paramètre | Valeur |
|---|---|
| Genres contrastés | `fantasy` vs `hard_science` (même profondeur `medium`) |
| Mode | staged bootstrap + tick ; DB isolée ; pas de bêta |
| Originalité | au-delà du changement de noms : géographie/histoire/pressions/approches distinctes |
| Noms | libres, issus du modèle ; **ne pas** pré-écrire de lore nommé dans le code |

## Budget proposé

| Poste | Proposition |
|---|---|
| Appels max | **12** (foundry 1–2, critique 1, plan 1–2, cast 1–3, opening 1, repairs ≤2) |
| Plafond coût | **USD 2.00** |
| Limites/étape | budgets `_provider_call_budget` existants |
| Arrêt | artefacts acceptés + ouverture possible, ou budget épuisé avec `ready=false` |

## Critères d’arrêt / qualité

1. `acceptedWorld` contient lieux/institutions/histoire issus du foundry (provenance renseignée).
2. `acceptedScenario` référence les mêmes ids ; enjeux liés aux PJ ; approches à conséquences distinctes ; `ifIgnored` présent.
3. Pas d’antagoniste/intrigue forcée par région sans utilité scénariale.
4. Population > 8 conservée ; secrets isolés par capability.
5. Deux genres : différences de contraintes et de texture, pas seulement de labels.

Livrable futur : `docs/qa/LOT23_CREATIVE_RECIPE_RECEIPT.md`.
