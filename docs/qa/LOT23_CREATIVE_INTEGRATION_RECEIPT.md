# Lot23 — Intégration créative monde/scénario (générique)

**Base :** PR #41 @ `7da7680`. Aucun appel payant. Aucune bascule bêta.

## Principe de génération

La préparation est **hybride** :

1. **Procédural** — `world_studio` / packs / choix de table fournissent le socle et les contraintes de genre.
2. **LLM** — `world_foundry`, `creative_critique`, `scenario_plan`, `npc_and_cast` enrichissent les entités.
3. **Acceptation** — les sorties validées rejoignent `worldPrep.acceptedWorld` / `acceptedScenario` (pas seulement `preparedScenario.*`).

Les fixtures simulées utilisent des **jetons procéduraux** `genre-kind-seed-index` — aucun nom propre ni scénario préécrit.

## Raccordements créatifs

| Production | Entrées | Destination persistante | Consulté ensuite |
|---|---|---|---|
| `world_foundry` | contenu monde + choix | `providerWorldFoundry` → `enrich_world_from_provider_foundry` → places/institutions/history/presentState | artefacts `physical_world`…`present_state`, MJ |
| `creative_critique` | proposition foundry | `providerCreativeCritique` + hooks dans `presentState` | MJ / reprise |
| `scenario_plan` | monde accepté + PJ | `providerScenarioPlan` → `enrich_scenario_from_provider_plan` → dossier | `acceptedScenario`, ouverture |
| `npc_and_cast` | roster | acteurs + sync `enrich_world_from_session_actors` | cast monde accepté |

## Preuves

```text
pytest tests/test_lot22_world_prep_*.py tests/test_lot23_creative_world_scenario.py -v
```

- Intégration foundry/critique/plan/cast dans artefacts acceptés
- >8 personnages conservés
- Reprise **nouvel interpréteur** + WAL checkpoint
- Invalidation ciblée sur changement de brief
- Secrets via `validate_capability` (opérateur vs joueur)

Exemple QA (secrets caviardés) : `docs/qa/LOT23_EXAMPLE_WORLD_SCENARIO.json`

## Défauts encore ouverts

- Qualité narrative réelle non prouvée (simulation seulement)
- `world_studio` produit encore des titres procéduraux locaux (attendus) ; la chaîne LLM ne pré-écrit plus de lore nommé
- Lots UI PNJ et multi-scénarios campagne restent hors passe
- Recette créative payante : `docs/qa/LOT22_CREATIVE_RECIPE_PREP.md` (actualisée) — **non lancée**
