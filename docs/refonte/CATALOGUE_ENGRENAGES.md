# Talevyr — Catalogue des engrenages et frontières de migration

Base vérifiée : [958e28d](https://github.com/ThomasValbret/Talevyr/tree/958e28d4e26eefd8e981f22d273371898347bc14). PR #90 séparée, non intégrée à cette base. Inventaire de réutilisation proposé, non preuve que chaque fonction est opérationnelle ou autonome. Aucun code historique supprimé.

## Politique

Conserver l'enveloppe serveur et les garanties (identités, droits, transactions, sauvegarde, finance). Pour la fiction : la génération LLM conçoit, les procédures calculent, le canon enregistre, les agents choisissent dans leurs droits. Ne jamais confondre une fonction existante, son contrat et sa politique historique. Les décisions de migration sont conditionnées par le prototype et par des tests de bout en bout.

### Types d'amorces

- **Factuelle** : référence à une situation ou un fait réel du canon; ne prescrit aucune action.
- **Abstraction créative** : motif, contraste, relation ou dynamique proposés par le LLM ou tirés d'un espace d'abstractions; ne contient pas une scène préécrite.
- **Ressort de jeu** : objectif, besoin, posture, contrainte, opportunité ou déclencheur d'une décision d'un MJ/PNJ/PJ IA. Le modèle interprète et propose; le moteur valide seulement les effets autorisés.
- **Récurrence** : mémoire d'un élément déjà joué, non obligation de réexposer cet élément.

Une amorce peut être refusée, oubliée, réinterprétée, devenir obsolète ou être consommée. Son statut ne modifie pas par lui-même le monde ni la volonté d'un joueur. Une graine reproduit les tirages et la variation des instructions; ne garantit pas la reproductibilité du fournisseur ni la diversité sémantique.

## Catalogue par famille

### 1. Enveloppe et exploitation — CONSERVER

Serveur, comptes, espaces, habilitations, transports, contributions durables, sauvegarde/restauration. Conserver les frontières d'autorisation et d'idempotence.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`beta/admin_cli.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/admin_cli.py) | 1081 |
| [`beta/app.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/app.py) | 62295 |
| [`beta/contribution_context.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/contribution_context.py) | 1373 |
| [`beta/contribution_worker.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/contribution_worker.py) | 22547 |
| [`beta/contributions.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/contributions.py) | 18286 |
| [`beta/controller.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/controller.py) | 4587 |
| [`beta/engine_app.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/engine_app.py) | 12613 |
| [`beta/finance.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/finance.html) | 7080 |
| [`beta/finance.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/finance.py) | 51671 |
| [`beta/finance_telemetry.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/finance_telemetry.py) | 4335 |
| [`beta/finance_ui.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/finance_ui.js) | 20210 |
| [`beta/game_bridge.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/game_bridge.js) | 6112 |
| [`beta/native_status.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/native_status.py) | 6198 |
| [`beta/operations.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/operations.py) | 5686 |
| [`beta/portal.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/portal.html) | 43508 |
| [`beta/preflight.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/preflight.py) | 3541 |
| [`beta/provider_transport.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/provider_transport.py) | 9762 |
| [`beta/qualification_mandate.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/qualification_mandate.py) | 5485 |
| [`beta/reconcile.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/reconcile.py) | 8034 |
| [`beta/regie.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/regie.html) | 18303 |
| [`beta/regie_portal.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/regie_portal.py) | 14888 |
| [`beta/serving_identity.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/serving_identity.py) | 4219 |
| [`beta/store.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/beta/store.py) | 11390 |
| [`branch_demo/admin.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/admin.py) | 5130 |
| [`branch_demo/lobby_lock.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/lobby_lock.py) | 609 |
| [`branch_demo/lobby_readiness.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/lobby_readiness.py) | 2754 |
| [`branch_demo/router.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/router.py) | 104080 |
| [`branch_demo/server_instance.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/server_instance.py) | 20637 |
| [`branch_demo/session_authority.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/session_authority.py) | 24449 |
| [`branch_demo/slot_model_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/slot_model_truth.py) | 9710 |
| [`branch_demo/slot_reachability.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/slot_reachability.py) | 11709 |
| [`branch_demo/slot_readiness.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/slot_readiness.py) | 10985 |
| [`db/__init__.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/db/__init__.py) | 43 |
| [`db/database.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/db/database.py) | 10101 |
| [`db/projects.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/db/projects.py) | 3273 |
| [`db/sessions.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/db/sessions.py) | 1617 |
| [`deploy/beta/backup.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/beta/backup.py) | 11103 |
| [`deploy/beta/install.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/beta/install.py) | 14397 |
| [`deploy/beta/ops_runtime.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/beta/ops_runtime.py) | 2179 |
| [`deploy/server/backup.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/server/backup.py) | 6183 |
| [`deploy/vps/admin_access.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/vps/admin_access.py) | 1526 |
| [`deploy/vps/check_local.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/vps/check_local.py) | 5428 |
| [`deploy/vps/execute_local.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/vps/execute_local.py) | 4230 |
| [`deploy/vps/prompt12_https.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/vps/prompt12_https.py) | 1697 |
| [`deploy/vps/qualify.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/vps/qualify.py) | 7061 |
| [`deploy/vps/qualify_rollback_audience.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/vps/qualify_rollback_audience.py) | 2696 |
| [`deploy/vps/release_runtime.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/vps/release_runtime.py) | 4321 |
| [`deploy/vps/release_tool.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/vps/release_tool.py) | 5160 |
| [`deploy/vps/switch.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/deploy/vps/switch.py) | 12046 |
| [`main.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/main.py) | 6916 |

### 2. Fournisseurs, coûts, diagnostics — CONSERVER / ADAPTER

Transport, budgets, reçus, journal d'appels et reprise. Les politiques de rôle et de contexte ne doivent pas décider à la place du créateur.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`branch_demo/ai_costs.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/ai_costs.py) | 14392 |
| [`branch_demo/ai_launch_plan.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/ai_launch_plan.py) | 12832 |
| [`branch_demo/director_stack.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/director_stack.py) | 14584 |
| [`branch_demo/generation_cost.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/generation_cost.py) | 23874 |
| [`branch_demo/invocation_trace.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/invocation_trace.py) | 7576 |
| [`branch_demo/module_runtime.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/module_runtime.py) | 2881 |
| [`branch_demo/preparation_context_budget.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/preparation_context_budget.py) | 6199 |
| [`branch_demo/provider_credentials.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/provider_credentials.py) | 5414 |
| [`branch_demo/provider_effect_runtime.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/provider_effect_runtime.py) | 15412 |
| [`branch_demo/provider_settings.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/provider_settings.py) | 3780 |
| [`branch_demo/providers.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/providers.py) | 29124 |
| [`branch_demo/regie.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/regie.py) | 25751 |
| [`branch_demo/regie_routes.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/regie_routes.py) | 2629 |
| [`branch_demo/runtime_fault_containment.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/runtime_fault_containment.py) | 10701 |

### 3. Canon, campagne, temps et mémoire — CONSERVER / EXTRAIRE

Identité, journal, versions, croyances et visibilité; appliquer les propositions validées de manière atomique. Séparer contenu réel, hypothèse, savoir individuel, narration et historique.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`branch_demo/canonical_consequences.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/canonical_consequences.py) | 60173 |
| [`branch_demo/gm_world_views.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/gm_world_views.py) | 15591 |
| [`branch_demo/hypothetical_campaign_branches.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/hypothetical_campaign_branches.py) | 15046 |
| [`branch_demo/knowledge_retrieval.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/knowledge_retrieval.py) | 9940 |
| [`branch_demo/memory_cluster.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/memory_cluster.py) | 42612 |
| [`branch_demo/memory_vectors.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/memory_vectors.py) | 3707 |
| [`branch_demo/state_changes.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/state_changes.py) | 51002 |
| [`branch_demo/temporal_memory.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/temporal_memory.py) | 31954 |
| [`branch_demo/world_campaign_layers.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/world_campaign_layers.py) | 50852 |
| [`branch_demo/world_continuity.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/world_continuity.py) | 77918 |
| [`branch_demo/world_library.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/world_library.py) | 7399 |

### 4. Géographie, écologie, économie, vie — RÉUTILISER PAR CONTRAT

Calculs et procédures activés selon des faits et lois proposés, pas automatiquement selon genre. Valeurs inventées révisables avant acceptation; pas de modèle terrestre imposé.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`branch_demo/causal_geography.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/causal_geography.py) | 73479 |
| [`branch_demo/causal_societies.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/causal_societies.py) | 108454 |
| [`branch_demo/geographic_depth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/geographic_depth.py) | 14560 |
| [`branch_demo/historical_dossier.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/historical_dossier.py) | 36469 |
| [`branch_demo/inhabited_region.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/inhabited_region.py) | 186570 |
| [`branch_demo/journey_waypoint.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/journey_waypoint.py) | 3191 |
| [`branch_demo/local_ecology.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/local_ecology.py) | 6123 |
| [`branch_demo/local_travel.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/local_travel.py) | 8541 |
| [`branch_demo/material_economy.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/material_economy.py) | 46101 |
| [`branch_demo/milieu_sketch.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/milieu_sketch.py) | 41496 |
| [`branch_demo/regional_network.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/regional_network.py) | 12176 |
| [`branch_demo/regional_travel.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/regional_travel.py) | 10546 |
| [`branch_demo/site_life.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/site_life.py) | 10824 |
| [`branch_demo/site_routine_runtime.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/site_routine_runtime.py) | 8010 |
| [`branch_demo/world_hierarchy.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/world_hierarchy.py) | 50066 |
| [`branch_demo/world_naming.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/world_naming.py) | 17380 |
| [`branch_demo/world_producers.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/world_producers.py) | 16233 |

### 5. Règles, fiches, inventaire et effets — EXTRAIRE / GÉNÉRALISER

Garder jets, coût, état, références, vérifications et transactions. Remplacer les catalogues figés par des définitions déclaratives; garder les packs comme choix optionnels.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`branch_demo/character_assets.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/character_assets.py) | 2916 |
| [`branch_demo/character_development.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/character_development.py) | 20686 |
| [`branch_demo/character_evolution.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/character_evolution.py) | 30721 |
| [`branch_demo/character_rules.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/character_rules.py) | 36654 |
| [`branch_demo/character_service.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/character_service.py) | 11343 |
| [`branch_demo/characters.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/characters.py) | 80416 |
| [`branch_demo/development_evidence.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/development_evidence.py) | 14554 |
| [`branch_demo/play_contracts.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/play_contracts.py) | 5334 |
| [`branch_demo/prepared_objectives.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/prepared_objectives.py) | 6192 |
| [`branch_demo/rule_systems.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/rule_systems.py) | 39760 |
| [`branch_demo/rules_profiles.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/rules_profiles.py) | 20666 |
| [`branch_demo/runtime_kernel.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/runtime_kernel.py) | 49417 |
| [`branch_demo/social_opposition.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/social_opposition.py) | 5105 |
| [`branch_demo/tactical_cooperation.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/tactical_cooperation.py) | 9063 |

### 6. Préparation et création — REMPLACER LA POLITIQUE / ADAPTER LES CONTRATS

Récupérer workflow, choix, votes, droits, validations, publication et dépendances. Les propositions génératives deviennent le contenu de référence après acceptation.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`branch_demo/biography_proposals.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/biography_proposals.py) | 2960 |
| [`branch_demo/campaign_frame.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/campaign_frame.py) | 8488 |
| [`branch_demo/campaign_studio.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/campaign_studio.py) | 102011 |
| [`branch_demo/compatibility.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/compatibility.py) | 8637 |
| [`branch_demo/content.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/content.py) | 25061 |
| [`branch_demo/creation_handoff.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/creation_handoff.py) | 8646 |
| [`branch_demo/generated_vocabulary.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/generated_vocabulary.py) | 5764 |
| [`branch_demo/generation_manifest.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/generation_manifest.py) | 113277 |
| [`branch_demo/generation_params.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/generation_params.py) | 4932 |
| [`branch_demo/launch_game_generation.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/launch_game_generation.py) | 41908 |
| [`branch_demo/launch_round.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/launch_round.py) | 5769 |
| [`branch_demo/launch_workflow.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/launch_workflow.py) | 4012 |
| [`branch_demo/opening_presence.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/opening_presence.py) | 14475 |
| [`branch_demo/preparation_choices.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/preparation_choices.py) | 7330 |
| [`branch_demo/world_prep_contract.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/world_prep_contract.py) | 211669 |
| [`branch_demo/world_studio.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/world_studio.py) | 60523 |

### 7. Table, parole, agents — CONSERVER LE TRANSPORT / REMPLACER LES DÉCISIONS FIGÉES

Présence, destinataires, tours facultatifs, parole privée et droits à conserver. Les classifications lexicales ne font que proposer des indices; décisions, ton, initiatives et sentiments relèvent des agents contextualisés.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`branch_demo/behavior_policy.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/behavior_policy.py) | 4588 |
| [`branch_demo/clarification.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/clarification.py) | 11013 |
| [`branch_demo/language_policy.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/language_policy.py) | 5979 |
| [`branch_demo/narrative_adjudication.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/narrative_adjudication.py) | 10194 |
| [`branch_demo/natural_address.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/natural_address.py) | 5480 |
| [`branch_demo/npc_runtime.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/npc_runtime.py) | 130365 |
| [`branch_demo/ordinary_npc.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/ordinary_npc.py) | 11715 |
| [`branch_demo/player_commands.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/player_commands.py) | 2588 |
| [`branch_demo/role_context.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/role_context.py) | 51173 |
| [`branch_demo/table_buffer_events.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/table_buffer_events.py) | 6487 |
| [`branch_demo/table_intents.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/table_intents.py) | 13031 |
| [`branch_demo/table_round.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/table_round.py) | 31172 |

### 8. Amorces, dramaturgie, régie fictionnelle — REFACTORER / ARCHIVER LES POLITIQUES

Conserver abstraction, références et états de suivi; retirer le texte et les déclencheurs narratifs arbitraires du mode génératif. Une amorce peut être un fait latent ou un ressort abstrait proposé par LLM, non une action imposée au joueur.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`branch_demo/causal_narrative.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/causal_narrative.py) | 21527 |
| [`branch_demo/continuity_nudge_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/continuity_nudge_truth.py) | 4078 |
| [`branch_demo/deterministic_outcomes.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/deterministic_outcomes.py) | 6166 |
| [`branch_demo/ludic_quality.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/ludic_quality.py) | 28063 |
| [`branch_demo/micro_nudge_cooldown_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/micro_nudge_cooldown_truth.py) | 5515 |
| [`branch_demo/micro_nudge_shape_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/micro_nudge_shape_truth.py) | 4466 |
| [`branch_demo/narrative_focus.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/narrative_focus.py) | 22515 |
| [`branch_demo/open_situations.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/open_situations.py) | 17660 |
| [`branch_demo/scene_affordances.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/scene_affordances.py) | 54033 |
| [`branch_demo/turn_wait_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/turn_wait_truth.py) | 3466 |
| [`branch_demo/wait_texture_policy.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/wait_texture_policy.py) | 3861 |
| [`branch_demo/wait_texture_reset_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/wait_texture_reset_truth.py) | 3733 |
| [`branch_demo/wait_voice_reentry_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/wait_voice_reentry_truth.py) | 4474 |
| [`branch_demo/world_hooks.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/world_hooks.py) | 18771 |

### 9. Cockpit historique et présentation — AUDITER / EXTRAIRE

Maintenir interfaces et observabilité utiles; les nombreuses politiques historiques doivent être mesurées avant retrait.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`branch_demo/cockpit_commit_seam_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_commit_seam_truth.py) | 4098 |
| [`branch_demo/cockpit_detail_opening_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_detail_opening_truth.py) | 5589 |
| [`branch_demo/cockpit_followup_stability_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_followup_stability_truth.py) | 3066 |
| [`branch_demo/cockpit_post_commit_reread_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_post_commit_reread_truth.py) | 7364 |
| [`branch_demo/cockpit_post_commit_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_post_commit_truth.py) | 3044 |
| [`branch_demo/cockpit_repair_preview_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_repair_preview_truth.py) | 14387 |
| [`branch_demo/cockpit_repair_priority_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_repair_priority_truth.py) | 5680 |
| [`branch_demo/cockpit_seam_flow_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_seam_flow_truth.py) | 3851 |
| [`branch_demo/cockpit_stale_first_followup_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_stale_first_followup_truth.py) | 2966 |
| [`branch_demo/cockpit_stale_truth_visibility.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_stale_truth_visibility.py) | 3499 |
| [`branch_demo/cockpit_why_this_first_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_why_this_first_truth.py) | 2842 |
| [`branch_demo/cockpit_writeback_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/cockpit_writeback_truth.py) | 8743 |
| [`branch_demo/mj_cockpit_distribution_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/mj_cockpit_distribution_truth.py) | 10677 |
| [`branch_demo_static/ai-costs.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/ai-costs.html) | 15333 |
| [`branch_demo_static/campaign-studio.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/campaign-studio.html) | 3929 |
| [`branch_demo_static/character-studio.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/character-studio.html) | 2969 |
| [`branch_demo_static/generation-guide.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/generation-guide.html) | 2408 |
| [`branch_demo_static/memory-studio.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/memory-studio.html) | 3062 |
| [`branch_demo_static/play-assets/biography.css`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/biography.css) | 581 |
| [`branch_demo_static/play-assets/campaign-studio.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/campaign-studio.js) | 8974 |
| [`branch_demo_static/play-assets/campaign-ui.css`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/campaign-ui.css) | 10409 |
| [`branch_demo_static/play-assets/campaign-ui.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/campaign-ui.js) | 16132 |
| [`branch_demo_static/play-assets/character-sheet-ui.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/character-sheet-ui.js) | 10676 |
| [`branch_demo_static/play-assets/character-sheet.css`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/character-sheet.css) | 1255 |
| [`branch_demo_static/play-assets/character-studio.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/character-studio.js) | 9020 |
| [`branch_demo_static/play-assets/memory-studio.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/memory-studio.js) | 4219 |
| [`branch_demo_static/play-assets/play.css`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/play.css) | 66047 |
| [`branch_demo_static/play-assets/play.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/play.js) | 372428 |
| [`branch_demo_static/play-assets/provider-settings.css`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/provider-settings.css) | 4782 |
| [`branch_demo_static/play-assets/provider-settings.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/provider-settings.js) | 24051 |
| [`branch_demo_static/play-assets/table-contributions.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/table-contributions.js) | 27997 |
| [`branch_demo_static/play-assets/table-dice-stage.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/table-dice-stage.js) | 5658 |
| [`branch_demo_static/play-assets/table-lot7.css`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/table-lot7.css) | 5712 |
| [`branch_demo_static/play-assets/table-round.css`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/table-round.css) | 1546 |
| [`branch_demo_static/play-assets/table-round.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/table-round.js) | 14369 |
| [`branch_demo_static/play-assets/table-ui.css`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/table-ui.css) | 20457 |
| [`branch_demo_static/play-assets/table-ui.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/table-ui.js) | 6580 |
| [`branch_demo_static/play-assets/table.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/table.js) | 134012 |
| [`branch_demo_static/play-assets/world-studio.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play-assets/world-studio.js) | 10178 |
| [`branch_demo_static/play.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/play.html) | 75748 |
| [`branch_demo_static/regie.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/regie.html) | 10289 |
| [`branch_demo_static/table.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/table.html) | 21809 |
| [`branch_demo_static/world-studio.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo_static/world-studio.html) | 4013 |
| [`talevyr_beta_console.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/talevyr_beta_console.py) | 9971 |
| [`talevyr_console.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/talevyr_console.py) | 16700 |

### 10. GraphWrite et couches transversales — ISOLER / AUDITER

Héritage potentiellement réutilisable en orchestration, schémas, compilation et collaboration. Séparer le produit JDR des surfaces GraphWrite anciennes; vérifier usages.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`GraphwriteRPGLauncher.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/GraphwriteRPGLauncher.py) | 121 |
| [`LangSuiteLauncher.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/LangSuiteLauncher.py) | 121 |
| [`api/__init__.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/api/__init__.py) | 0 |
| [`api/artifacts.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/api/artifacts.py) | 1802 |
| [`api/collaboration.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/api/collaboration.py) | 12276 |
| [`api/routes.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/api/routes.py) | 2143 |
| [`api/runner.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/api/runner.py) | 29225 |
| [`client/index.html`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/client/index.html) | 494 |
| [`client/postcss.config.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/client/postcss.config.js) | 81 |
| [`client/src/index.css`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/client/src/index.css) | 19944 |
| [`client/tailwind.config.js`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/client/tailwind.config.js) | 1575 |
| [`core/__init__.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/__init__.py) | 0 |
| [`core/artifact_registry.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/artifact_registry.py) | 22852 |
| [`core/bridge_lowering.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/bridge_lowering.py) | 24397 |
| [`core/capability_matrix.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/capability_matrix.py) | 4426 |
| [`core/compiler.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/compiler.py) | 28217 |
| [`core/mode_contracts.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/mode_contracts.py) | 7441 |
| [`core/prompt_strips.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/prompt_strips.py) | 10238 |
| [`core/provider_contracts.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/provider_contracts.py) | 4381 |
| [`core/runtime_dependencies.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/runtime_dependencies.py) | 11333 |
| [`core/runtime_preflight.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/runtime_preflight.py) | 12699 |
| [`core/runtime_security.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/runtime_security.py) | 4873 |
| [`core/runtime_truth.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/runtime_truth.py) | 6135 |
| [`core/schemas.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/core/schemas.py) | 50192 |

### 11. Moteur monolithique — DÉCOUPER

Point d'intégration et de dette. Extraire par frontière fonctionnelle et contrat, conserver les appels publics jusqu'à migration.

| Module (source figée) | Taille (octets) |
|---|---:|
| [`branch_demo/engine.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/engine.py) | 1838485 |

### À classer après inspection

- [`branch_demo/__init__.py`](https://github.com/ThomasValbret/Talevyr/blob/958e28d4e26eefd8e981f22d273371898347bc14/branch_demo/__init__.py) — 244 octets

## Étapes de réception

1. Inventaire des symboles et imports, par module; les noms ne prouvent ni l'accessibilité ni les effets. Voir les index de code qui complètent ce document.
2. Pour chaque engrenage retenu, décrire entrées, sorties, mutations, invariants, dépendances, appelant réel, tests pertinents, et l'adaptateur minimal vers le prototype.
3. Vérifier la réutilisation par un test de contrat, puis une partie issue des cinq prompts. Aucun test de fiction historique ne doit devenir une contrainte du mode génératif.
4. Classer le code historique en conservé, extrait, compatibilité optionnelle, retrait candidat, ou non qualifié. Les archives/sauvegardes et accès historiques doivent continuer de fonctionner. Ne pas supprimer avant preuve d'absence de dépendances et qualification comparative.

Inventaire initial : 219 fichiers applicatifs Python/JS/HTML/CSS, 421 fichiers Python de tests (nombre de fichiers, pas de tests). Documents, contenus, scripts QA et autres formats non inclus.
