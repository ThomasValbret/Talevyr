# Lot23 — Intégration créative monde/scénario (générique + cohérence)

**Base :** PR #41. Aucun appel payant. Aucune bascule bêta.

## Principe de génération

La préparation est **hybride** :

1. **Procédural** — `world_studio` / packs / choix de table fournissent le socle et les contraintes de genre.
2. **LLM** — `world_foundry`, `creative_critique`, `scenario_plan`, `npc_and_cast` enrichissent les entités.
3. **Acceptation** — les sorties validées rejoignent `worldPrep.acceptedWorld` / `acceptedScenario` (pas seulement `preparedScenario.*`).

Les fixtures simulées utilisent des **jetons procéduraux** `genre-kind-seed-index` — aucun nom propre ni scénario préécrit.

## Cohérence du dossier accepté (passe corrective)

| Sujet | Correction |
|---|---|
| Ancrage géographique | `openingLocation` / `regionPlaceRefs` résolus une fois (`resolve_place_references`) ; `regionPlaceIds` suit le plan narratif ; refs ambiguës signalées ; refus si le lieu central est hors région |
| Approches | objets structurés avec `id`, `consequenceKind` (`possible` / `cost_or_risk` / `intentional_none` / `undetermined`) ; plus de `str(dict)` ni conséquence `"None"` ; `exhaustive=false` |
| Évolutions | branches `ifPlayersAct` / `ifPlayersIgnore` distinctes, ou `invariantReason` documenté ; initiatives indépendantes du `presentState` conservées |
| Cast | `npc_and_cast` après `scenario_plan` resynchronise le dossier sans changer les ids ; match par id, nom seulement s’il est unique |
| Validation | `scenario_readiness` renforcé ; `_normalize_provider_scenario_plan` conserve les refs géographiques |

## Raccordements créatifs

| Production | Entrées | Destination persistante | Consulté ensuite |
|---|---|---|---|
| `world_foundry` | contenu monde + choix | `providerWorldFoundry` → `enrich_world_from_provider_foundry` → places/institutions/history/presentState | artefacts `physical_world`…`present_state`, MJ |
| `creative_critique` | proposition foundry | `providerCreativeCritique` + hooks dans `presentState` | MJ / reprise |
| `scenario_plan` | monde accepté + PJ | `providerScenarioPlan` → `enrich_scenario_from_provider_plan` → dossier | `acceptedScenario`, ouverture |
| `npc_and_cast` | roster | acteurs + `enrich_world_from_session_actors` + `sync_accepted_scenario_after_cast` | cast monde + scénario acceptés |

## Preuves

```text
pytest tests/test_lot22_world_prep_*.py tests/test_lot23_creative_world_scenario.py -v
```

- 16 tests verts (dont régression seed `2310` : géographie, approches structurées, évolutions causales, cast ambigu, reprise)
- Exemple QA (secrets caviardés) : `docs/qa/LOT23_EXAMPLE_WORLD_SCENARIO.json`

## Défauts encore ouverts

- Qualité narrative réelle non prouvée (simulation seulement)
- Titres pack `world_studio` encore procéduraux locaux
- Lots UI PNJ et multi-scénarios campagne restent hors passe
- Recette créative payante : `docs/qa/LOT22_CREATIVE_RECIPE_PREP.md` — **non lancée**
