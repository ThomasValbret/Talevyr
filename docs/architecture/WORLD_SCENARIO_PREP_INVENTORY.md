# Inventaire — préparation monde / scénario

**Référence HEAD de départ :** `main` @ `170363147dfa4a38db42c449b47dbe96973cca40` (post PR #40).  
**Contrat associé :** `branch_demo/world_prep_contract.py` (`world_prep_contract_v1`).  
**Branche de passe :** `feature/world-prep-priority-chain`.

Aucun nouvel appel fournisseur payant ni déploiement dans cette passe. Les réponses simulées valident le parcours technique, pas la qualité narrative.

---

## Objets de référence (séparés)

| Objet | Rôle | Identifiants stables | Stockage |
|---|---|---|---|
| **Monde initial validé** | Géographie, histoire, sociétés, établissements, techno, faune/flore, personnages | `worldId`, `place.*`, `inst.*`, `char.*` | document monde + packs `content.world` |
| **État / historique de campagne** | Évolution entre scénarios (`eventLog`, conditions de lieux) | `evt.*` + refs `placeId` | campagne / session + continuity |
| **Dossier de scénario** | Région détaillée, enjeux, approches, cast — **référence** le monde | `scenarioId` + `regionPlaceIds` / `castCharacterIds` | `content.scenario` + `preparedScenario` |
| **Contexte d’appel** | Projection courte pour un prompt | ne tronque **jamais** le document stocké | éphémère (`select_call_context`) |

**Prêt monde :** catégories requises présentes, places/personnages ≥ étendue, refs `placeId` valides.  
**Prêt scénario :** `worldId` concordant, régions/cast non vides et résolus, ≥1 enjeu, ≥2 approches.  
Incomplet ⇒ `ready=false` (jamais publié comme prêt). Une limite de prompt/lot ne tronque jamais le contenu conservé.

---

## Plan d’artefacts (reprise)

`choices_constraints` → `physical_world` → `history_societies` → `establishments_characters` → `present_state` → `local_scenario` → `verify_publish`

Chaque étape : dépendances, fingerprint, `accepted`, artefact inspectable. Reprise = réutilise les étapes acceptées. Une section requise incomplète empêche `worldReady` / publication. Le nombre d’appels LLM découle des lots/réparations (`generation_cost`), pas d’un appel unique monde/scénario.

Checkpoints / empreintes / budgets / invalidations **réutilisés** : `campaign_frame.fingerprint` / `invalidate_changed`, réservations `reserve_generation_call`, artefacts `preparationArtifacts`, worker async prep.

---

## Modules (tri détaillé)

Légende **nature** : exécuté · prep provisoire · secours déterministe · projection courte · documentation · génératif.

| Module | Path | Entrées | Appelants parcours normal | Données produites | Consommateurs | Stockage | LLM | Limites | Nature | Tri |
|---|---|---|---|---|---|---|---|---|---|---|
| world_studio | `world_studio.py` | `generate_world_frame(payload)` | `launch_game_generation`, `world_prep_contract` | frame monde (régions, factions, foundry) | engine packs, campaign_studio | pack / session | non (procédural) | complexité `COMPLEXITY_BLUEPRINTS` | génératif procédural | **conserver** |
| campaign_studio | `campaign_studio.py` | `generate_campaign_frame(payload, world=)` | `launch_game_generation`, `world_prep_contract` | squelette scénario, fronts, leads | preparedScenario, engine | pack / session | non (procédural) | complexité campagne | génératif procédural | **conserver** |
| launch_game_generation | `launch_game_generation.py` | `normalize_launch_intent`, `generate_world_from_minimal_intent`, `generate_scenario_from_minimal_intent` | `create_game_session` / bootstrap | packs world+scenario | engine content | packs | non direct | intent → genre | exécuté | **conserver** |
| preparation_choices | `preparation_choices.py` | `finish_vote`, `maybe_finish_vote` | lobby votes | choix table → ouverture | launch_round / engine | session | non | catégories actives | exécuté | **conserver** |
| campaign_frame | `campaign_frame.py` | `accepted`, `fingerprint`, `invalidate_changed`, `context` | engine prep / provider prompts | empreintes tâches | invalidation prep | session | non | par tâche | exécuté / prep | **conserver** |
| prepared_objectives | `prepared_objectives.py` | `install`, `ready`, `gm_context` | engine objectifs | contrats matériels | GM / validation | session | non | — | prep | **conserver** |
| engine prep DAG | `engine.py` (`_apply_async_preparation_task_effect`, world_context…) | tâches async | worker prep | artefacts + packs enrichis | lobby / ouverture | `preparationArtifacts` | oui (foundry, plan, cast, opening, critique) | budget + retries | exécuté + LLM | **raccorder** (échec foundry) |
| generation_cost | `generation_cost.py` | `normalize_generation_cost_policy`, `reserve_generation_call` | engine / provider | politique + réservations | gating tâches | session config | n/a | profils free/standard/rich | exécuté | **raccorder** (allowlist rich) |
| narrative_focus | `narrative_focus.py` | briefs focus | GM / casting | focus anti-répétition | role prompts | session | non | projection | prep / projection | **conserver** |
| ludic_quality | `ludic_quality.py` | cadres de genre | prep / critiques | contraintes ludiques | prompts | session | non | — | projection | **conserver** |
| scene_affordances | `scene_affordances.py` | opportunités scène | runtime | affordances | GM / players | session | non | scène courante | exécuté | **conserver** |
| ordinary_npc | `ordinary_npc.py` | `initial_deep_sim_preference` | `create_game_session` | préférence deep-sim | roster PNJ | session actors | non | densité ≠ plafond monde | exécuté | **raccorder** (plus de `[:8]` bootstrap) |
| npc_runtime | `npc_runtime.py` | simulation PNJ | tours | états PNJ | director | session | optionnel | deep-sim | exécuté | **conserver** |
| world_continuity | `world_continuity.py` | continuité inter-scènes | campagne | faits persistants | prep / GM | session / projet | non | — | exécuté | **conserver** |
| temporal_memory | `temporal_memory.py` | timeline / croyances | role_context, conséquences | events / beliefs | prompts | session | non | max_events projection | exécuté | **conserver** |
| canonical_consequences | `canonical_consequences.py` | `apply_canonical_consequence`, `consequence_summary` | engine / role_context | ledger `records` | mémoires / UI | session | non | actor-scoped | exécuté | **conserver** |
| memory_cluster | `memory_cluster.py` | `search_memory`, `ingest_memory_text` | role_context | `items` | prompts | SQLite projet | embeddings optionnels | `top_k` | exécuté | **conserver** |
| role_context | `role_context.py` | `build_role_context`, `_select_actor_memories` | prompts provider | projection rôle | LLM system/user | éphémère | non | tronque projection seulement | projection | **raccorder** |
| world_prep_contract | `world_prep_contract.py` | `run_deterministic_prep_chain`, readiness, call context | tests / future orchestration | monde + scénario + plan | QA / prochaine fusion engine | dict / futur store | non (simulé) | étendue explicite | exécuté (chaîne) | **nouveau** |
| world_context | tâche async engine | enrichissement foundry/critique | `_apply_async_preparation_task_effect` | artefact world_context | ouverture | preparationArtifacts | oui | recoverable | prep LLM | **raccorder** |

Aucune suppression : aucune inutilité démontrée. Extractions futures doivent suivre ces dépendances.

---

## Défauts de raccordement corrigés

1. **generation_cost** — renormalisation `rich` avec `providerTasks` écho : allowlist élargie à `world_foundry` + `creative_critique` (sinon disparition silencieuse).
2. **world_context** — `failed_recoverable` foundry/critique ⇒ `effectApplied=false` (aligné scenario_plan) ; plus d’échec enregistré comme étape appliquée.
3. **create_game_session** — suppression des `[:8]` sur roster PNJ ; `npcDensity` = préférence deep-sim via `initial_deep_sim_preference` ; roster ordinaire conservé (lots sélectionnables restent possibles).
4. **role_context** — `search_memory(..., viewer_actor_id=, top_k=)` + lecture `items` ; `consequence_summary` via clé `records` (plus `committed`/`active`).

Note : des `[:8]` restent sur **projections prompt** (ex. `_npc_cast_provider_prompt_bundle`) — c’est du contexte d’appel, pas une troncature du contenu stocké.

---

## Première chaîne vérifiable

`run_deterministic_prep_chain(extent, genre, seed)` produit un monde structuré (catégories du contrat), une région de scénario détaillée référençant lieux/PNJ du monde, fingerprints + reprise, événements de lieu, knowledge/secrets scopés, et refuse `ready` si incomplet.

Preuve gratuite : `tests/test_lot22_world_prep_priority.py` (5 tests).

---

## Raccord parcours normal (passe suivante)

Le contrat n’est **pas** un second orchestre : `materialize_*_for_session` est appelé depuis
`_apply_async_preparation_task_effect` (`world_context` / `scenario_plan`).  
Persistance : `state.worldPrep` + invalidation via `campaign_frame.invalidate_changed`.  
Ouverture staged : `world_prep_opening_blockers` + tâches async.  
Preuve : `tests/test_lot22_world_prep_normal_path.py` ; reçu `docs/qa/LOT22_WORLD_PREP_WIRING_RECEIPT.md`.

## Lot23 — enrichissement créatif générique

Génération **hybride** : socle procédural (`world_studio` / choix) + enrichissements LLM
(`world_foundry` / `creative_critique` / `scenario_plan` / `npc_and_cast`) qui rejoignent
`worldPrep.acceptedWorld` / `acceptedScenario` (pas seulement `preparedScenario.provider*`).

Fixtures simulées : jetons `genre-kind-seed-index` — **aucun nom propre ni scénario préécrit**
dans le code de test. Les titres pack `world_studio` restent procéduraux locaux.

**Cohérence dossier accepté :** région scénario résolue depuis le plan narratif ; approches /
opportunités structurées (pas de `str(dict)` ni `"None"`) ; évolutions causales ou invariance
documentée ; sync cast après `npc_and_cast` sans collision de noms ambigus ;
`scenario_readiness` renforcé.

Preuves : `tests/test_lot23_creative_world_scenario.py` ; reçu `docs/qa/LOT23_CREATIVE_INTEGRATION_RECEIPT.md` ;
exemple `docs/qa/LOT23_EXAMPLE_WORLD_SCENARIO.json`.

## Travail restant (profondeur narrative)

- Enrichissement LLM multi-lots réel (qualité) avec budget estimé — voir `docs/qa/LOT22_CREATIVE_RECIPE_PREP.md`.
- Lots de génération PNJ sélectionnables côté UI (mécanisme runtime déjà sans plafond arbitraire).
- Fusion campagne persistante multi-scénarios au-delà de `eventLog` local du contrat.
