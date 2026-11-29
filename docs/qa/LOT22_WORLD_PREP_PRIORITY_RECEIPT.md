# Lot22 — Priorité création du monde / préparation scénarios

**Mission gratuite.** Aucun nouvel appel fournisseur. Aucun déploiement bêta.

**Référence de départ :** `main` @ `170363147dfa4a38db42c449b47dbe96973cca40` (post PR #40).  
**Branche :** `feature/world-prep-priority-chain`.

## Bilan

| Volet | Contenu |
|---|---|
| **Existant conservé** | world_studio, campaign_studio, launch_game_generation, preparation_choices, campaign_frame (empreintes/invalidation), prepared_objectives, narrative_focus, ludic_quality, scene_affordances, ordinary_npc (préférence deep-sim), npc_runtime, world_continuity, temporal_memory, canonical_consequences, memory_cluster, checkpoints/budgets prep async |
| **Raccordements corrigés** | generation_cost rich (`world_foundry`/`creative_critique`) ; world_context `effectApplied=false` sur échec recoverable ; create_game_session sans plafond PNJ `[:8]` ; role_context `search_memory` + `consequence_summary.records` |
| **Nouvelle capacité utilisable** | `world_prep_contract_v1` : objets monde/campagne/scénario/contexte d’appel, plan d’artefacts, readiness, chaîne déterministe, reprise, événements de lieu, knowledge scopée |
| **Reste pour la profondeur** | Multi-lots LLM réels, UI lots PNJ, campagne multi-scénarios durable, orchestration engine ↔ contrat ; recette créative payante préparée (non exécutée) |

## Preuves (simulées / unitaires)

```text
pytest tests/test_lot22_world_prep_priority.py -v
# 5 passed
```

Couvre : politique rich ; world_context non-appliqué en échec ; population PNJ > 8 ; mémoire/conséquences ; chaîne monde→scénario (refs stables, reprise, lieu évolué, secrets scopés, incomplet ≠ prêt).

Chaîne smoke : `extent=medium`, `genre=fantasy`, `seed=4222` → `published=True`, 12 personnages, 7 lieux.

## Artefacts versionnés

- Inventaire : `docs/architecture/WORLD_SCENARIO_PREP_INVENTORY.md`
- Contrat : `branch_demo/world_prep_contract.py`
- Tests : `tests/test_lot22_world_prep_priority.py`
- Recette créative (préparation seulement) : `docs/qa/LOT22_CREATIVE_RECIPE_PREP.md`

## Hors scope confirmé

Pas d’appel OpenAI/Anthropic. Pas de cutover bêta. Les textes déterministes ne prouvent pas la qualité narrative.
