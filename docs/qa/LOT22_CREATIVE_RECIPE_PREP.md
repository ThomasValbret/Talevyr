# Lot22 — Recette créative réelle (préparation uniquement)

**Statut :** non exécutée. Aucun appel payant dans la passe Lot22.  
**Prérequis techniques :** chaîne déterministe verte (`test_lot22_world_prep_priority`) + raccordements rich/world_context/PNJ/role_context.

## Objectif

Évaluer la **qualité narrative** d’un monde + scénario produits avec le plan d’artefacts (pas seulement la cohérence structurelle).

## Périmètre proposé

| Paramètre | Valeur |
|---|---|
| Étendue monde | `medium` (régions + cast > ancien plafond 8) |
| Genre | `fantasy` (contraintes genre explicites) |
| Scénario | une région détaillée + enjeux personnels + ≥2 approches |
| Politique coût | `rich` (`world_foundry`, `scenario_plan`, `npc_and_cast`, `opening_frame`, `creative_critique`) |
| Mode | session jetable / DB isolée — **pas** de bascule bêta |
| Lots PNJ | ≥2 lots si population > préférence deep-sim (sélection active explicite) |

Hors périmètre v1 recette : multi-scénarios campagne longue, réparation itérative illimitée, UI lobby complète.

## Estimation d’appels (ordre de grandeur)

Découle du travail, pas d’un plafond « 1 appel monde / 1 scénario ».

| Étape artefact | Tâche provider typique | Appels estimés | Notes |
|---|---|---|---|
| choices_constraints | — (table / intent) | 0 | deterministic + lobby |
| physical_world + history_societies | `world_foundry` | 1–2 | +1 si repair recoverable |
| establishments_characters | `npc_and_cast` (+ lots) | 1–3 | 1 par lot sélectionné |
| present_state | (peut fusionner foundry) | 0–1 | selon binding |
| local_scenario | `scenario_plan` | 1–2 | + critique |
| verify / polish | `creative_critique`, `opening_frame` | 1–2 | |
| **Total nominal** | | **5–10** | rich sans cascade de repairs |
| **Avec 2 repairs** | | **7–12** | borne opérateur |

Tokens indicatifs (famille OpenAI, ordres de grandeur engine) : foundry ~1600, critique ~900, plan/cast/opening dans les budgets existants `_provider_call_budget`.

## Budget proposé (autorisation séparée)

| Poste | Proposition |
|---|---|
| Plafond spend | **USD 2.00** hard stop (reservation + compteur session) |
| Plafond appels | **12** (au-delà → stop + artefacts partiels inspectables) |
| Modèle défaut | même tier que Lot21 post-flex (documenter le modèle réellement utilisé au run) |
| Critère d’arrêt | `worldReady` + `scenarioReady` **ou** budget/appels épuisés avec `ready=false` explicite |

Ne pas lancer sans autorisation explicite de budget et de clé.

## Critères d’évaluation qualité (humain)

1. Cohérence géographie ↔ institutions ↔ personnages (refs `place.*` / `char.*`).
2. Enjeux personnels jouables ; situations ouvertes ; ≥2 approches crédibles.
3. Lieux persistants réutilisables ; intrigues secondaires facultatives.
4. Antagoniste / énigmes concrètes si le genre le demande.
5. Secrets limités aux acteurs concernés (pas de fuite dans le brief joueur).
6. Distinction genres (fantasy vs autres) respectée dans le fond, pas seulement les labels.

Les checks structurels Lot22 restent obligatoires en plus de cette grille.

## Procédure d’exécution (future)

1. Isoler `DB_PATH` / projet QA ; `TALEVYR_INFERENCE_PAUSED=0` uniquement pour la fenêtre autorisée.
2. Forcer politique `rich` ; démarrer prep staged ; journaliser chaque `task_id` + tokens + coût.
3. Sur `failed_recoverable` : une seule retry bornée par tâche, puis stop inspectable.
4. Exporter monde + scénario + plan d’artefacts + reçu coût.
5. Revue humaine grille ci-dessus ; **ne pas** déclarer prêt sur le seul `published` déterministe.

## Livrable attendu du futur run

`docs/qa/LOT22_CREATIVE_RECIPE_RECEIPT.md` avec SHA, modèle, appels, coût réel, scores grille, défauts narratifs, et décision (itérer / élargir lots / ajuster prompts).
