# Journal des actions et modifications — qualification Talevyr (2026-12-10)

## Principe
- **Aucune ligne de code source du dépôt n'a été modifiée** (`git status` : dépôt propre).
- Aucun prompt système touché (contrainte explicite) — le prompt est dynamique, réassemblé à chaque battement.
- Toutes les modifications sont externes : installation, configuration, scripts jetables, ce dossier.
- Aucune valeur de secrète copiée : la clé API est lue à l'exécution depuis `/home/work/.sec/.yek` (section Talevyr → `OPENAI_API_KEY`), jamais affichée ni stockée.

## 1. Espace de travail et dépôt
- Création `/home/work/Talevyrwork/`, clone de `github.com/ThomasValbret/Talevyr` (HEAD `58ed185`, v0.2.97).
- Batterie de tests incluse : `tests/` (422 fichiers, 2334 tests collectés) — pas de dépôt de tests séparé.

## 2. Installation
- `bash ./Install-GraphwriteRPG.sh` : `.venv`, `requirements-jdr.txt` (fastapi/uvicorn/pydantic/jinja2/websockets), init DB locale, provider doctor. OK en ~10 s.
- Complément pour la batterie (aligné CI) : `pip install pytest pytest-asyncio httpx` puis `pip install -r requirements.txt` (stack langchain — 4 modules de tests l'exigent : `test_v30/v32/v38/v39`).

## 3. Vérification console (deux consoles)
- `talevyr_console.py` et `talevyr_beta_console.py` : `--help` OK, compilation OK.
- Tests console `tests/test_talevyr_lot13.py` : 19/21 OK.
- Smoke de bout en bout (serveur local + join code + `--command /fiche --json`) : OK, fiche = bon personnage, aucun jeton fuité.

## 4. Scripts jetables créés puis supprimés (valeurs : hors dépôt, dans /tmp)
- `repro422.py`, `trace422*.py`, `runpatched.py` : diagnostic du bootstrap 422 (cause 1, ci-dessous).
- `console_smoke.py` : smoke console de bout en bout.
- `live_gpt6.py` (v1→v3, archivé dans `config/live_gpt6_demo.py`) : démo table complète.
- `probe_gpt6.py`, `probe_stream.py`, `probe_720.py` : sondes fournisseur (direct / streaming / plafond 720).

## 5. Anomalies découvertes (préexistantes au dépôt, non corrigées — décision produit)
1. **Bootstrap sans composant explicite (tests console, 2 échecs)** : `POST /api/play/bootstrap` sans `worldId`/`settingGenre` → 422 « Aucun composant de bibliothèque compatible ». Cause : `branch_demo/engine.py:10266` → `campaign_frame.default_pack('worlds','unspecified')` (`campaign_frame.py:21`) — aucun pack `worlds` de thème `generic` au catalogue (contrairement à `scenarios`/`rulesets`).
2. **Même 422 en mode `generate` de genre `unspecified`** : le monde générique généré n'a aucun pack `casts` compatible (casts : fantasy / transhuman / urban_noir / urban_gothic uniquement). Contournement : `settingGenre` explicite.
3. **Sortie MJ vide avec plafond 720 tokens** (décisif pour l'expérience) : `_turn_provider_budget` (`engine.py:4018-4025`) plafonne `gm_presenter` à 720 tokens, codé en dur (npc_director/companion_director 360, narrator 520). Avec un modèle de raisonnement en effort par défaut, les tokens de raisonnement consomment tout le plafond → contenu vide → `technicalFailure` (`fault_containment_minimum_continuity`). Prouvé par sonde : prompt lourd + 720 tokens → **0 caractère** (9,1 s) ; même appel à 1200-2200 tokens → 1110-2568 caractères.

## 6. Coût (plafond demandé : 3, € ou $)
- Le dépôt ne connaît pas les prix monétaires (`actualBillingKnown: false`) ; plafond appliqué structurellement.
- Appels facturés passés : ~8 sondes/validation (sorties ≤ 2200 tokens, ~4-15 s) + 1 tentative live (720 tokens demandés, sortie vide).
- Estimation cumulée : de l'ordre de 0,1-0,3 $ [INFERENCE] — loin sous le plafond.
- Politique de coût retenue (archivée) : 0 appel préparatoire (`preGame.maxCalls=0`), ≤ 2-4 appels/tour, ≤ 8/round, ≤ 5200 tokens demandés/tour, 1 tentative/rôle.

## 7. Embranchements provider par rôle (question « où ? »)
- **Régie** (`branch_demo/regie.py`) : `PHASES = ('scenario_plan','npc_and_cast','opening_frame','world_foundry','creative_critique','gm_presenter','npc_director','companion_director','rules_arbiter')` ; `policy(phase)` = politique financée par rôle (modèle, `serviceTier`, `reasoningEffort`, `maxOutputTokens`, `requestTimeoutSeconds`, `maxAttempts: 1`, `onDeadline: 'hold'`) ; `phase_call` enveloppe chaque appel fournisseur et choisit la politique par `task_id`/`role`.
- **Transport contrôlé** (`branch_demo/providers.py:134` `_controlled_post_json`) : quand la régie est active, l'envoi est verrouillé sur `https://api.openai.com/v1/chat/completions` et `model`/`service_tier`/`reasoning_effort`/`max_completion_tokens` sont repris de la politique de la phase ; refus si la phase n'est pas une fonction serveur connue.
- **Affectation par rôle** (`branch_demo/director_stack.py` + `engine.py` `_role_runtime_cfg`, état `directorRuntime.roleAssignments`) : chaque rôle porte son propre fournisseur/modèle/baseUrl/apiKeyEnv/slot (`primary_ai` observé), avec rôles chauds `rules_arbiter`, `npc_director`, `gm_presenter`.
- **Budgets par rôle** : `engine.py:4018` `_turn_provider_budget` (live) et `engine.py:4055` `_provider_call_budget` (préparation, `providerCallBudgets` configurable par tâche) ; plafonds de sortie par rôle aussi dans `branch_demo/generation_cost.py` (`roleMaxTokens` : gm_presenter / companion_director / npc_director / narrator / rules_arbiter).
- **Libellés de coût par rôle** (`branch_demo/ai_costs.py` `ROLE_LABELS`) : scenario_plan, npc_and_cast, opening_frame, gm_presenter, npc_director, companion_director, rules_arbiter, probe.
- **Appel live par rôle** (`branch_demo/engine.py:7616` `_call_provider_with_runtime_cfg`, décoré `@regie.phase_call`) : `_activate_director_role` → `_role_runtime_cfg` (fournisseur/modèle/baseUrl/apiKeyEnv/slot **par rôle**, priorité `directorRuntime.roleAssignments` > `directorStack.roles` > `provider` de session) → `_turn_provider_budget` → `reserve_generation_call` → `call_chat_provider(_stream)`. Identifiant d'appel `turn_{role}_{tour}_{hex}` ; streaming live avec repli synchrone sur échec de handshake et commit partiel (`partialCommitOnLateFailure`).
- **Routage transport** (`branch_demo/providers.py:188` `_post_json`) : le transport contrôlé (`_controlled_post_json`, seul endroit où `reasoning_effort`/`service_tier`/`maxOutputTokens` de la politique sont appliqués) n'est actif **que si l'env `TALEVYR_PROVIDER_SOCKET` est posé** (transport socket dédié, cf. stage lot74) ; sinon envoi direct `_raw_post_json` + tentatives tracées (`regie.begin_attempt/finish_attempt`). Sans ce socket, la politique régisée est observée mais **n'ajuste pas l'effort de raisonnement** — d'où l'épuisement du plafond 720 par le raisonnement par défaut de `gpt-6-luna`.

## 8. Stage lot74 isolé — provisionnement et incidents (2026-12-10)
Stage : `/var/lib/talevyr-lot74-qualif` (layout lot74). Services : portail HTTPS (TLS uvicorn, `https://localhost:18446`, CA `tls/cert.pem`), transport fournisseur privé (UDS `control/transport/provider.sock`, seul émetteur réseau, clé lue par le transport depuis `finance-secrets/`), worker de contributions, moteur par espace (conteneur Docker `talevyr-beta-<space>`, réseau `none`, uid 10001). Comptes synthétiques owner/player ; espace `74325214…` (synthetic, ready) ; 2 parties campagne 2 PJ + 2 compagnons IA (A : réaliste/enquête, B : SF/survie) ; connexion OpenAI déposée (secret jamais affiché) ; 2 délégations `gpt-6-luna`/`flex`, plafond **3.00** (aussi au niveau connexion = agrégat), sélection des 9 rôles, `sharePools` vide ; mandat cognitif 0600 (`ceilingUsd: 3.00`, `maxOutputTokens: 8192`, `maxAttempts: 200`, `maxWireBytes: 64000`, 9 rôles). Attestation transport `/qualification` conforme (sha + digest de mandat).

### Incidents diagnostiqués et corrigés (stage, hors code)
1. **409 « Validation du fournisseur non aboutie »** : `control` et `control/transport` créés `0700 root:root` → le moteur (uid 10001) obtenait `Permission denied` sur `provider.sock` → `OSError` → `ProviderCallError('Réponse du transport perdue…')` → gate 409 (`beta/engine_app.py:119`). Corrigé : group 10001 + `0750` sur les dossiers, socket `0660 root:10001`. Cause racine = écart au layout qualifié (uid 10001), pas le moteur.
2. **« Fresh unprepared party required »** : la course échouée avait déjà déposé bios/ready (sortie de `character_build`) — le banc exige des parties vierges et s'arrête au premier refus sans réémission. Corrigé : recréation des parties (3 itérations au total, anciennes laissées en place, délégations à révoquer en fin de passe).
3. **« Preparation failed » (`world_context`)** : `world_foundry` plafonné à **1600 tokens** (`default_tokens_by_task`, `engine.py:4055`) — sortie tronquée (`finish_reason: length`, 7030 car.) → assemblage du monde invalide → `provider_failed_recoverable`, `fallback: none_until_provider_recovery`. Le portail ne transmet pas `providerCallBudgets` (`PartyCreate`/`_bootstrap_from_setup`, `beta/app.py:41-87,300-348`) et aucun endpoint de config n'existe. Contournement opérateur documenté : injection de `config.providerCallBudgets` (world_foundry/scenario_plan 6144, npc/opening/critique 4096) + `generationCostPolicy.phases.*.maxOutputTokens: 8192` dans l'état des sessions vierges. **Recommandation produit** : exposer `providerCallBudgets` dans `PartyCreate` (ou relever `default_tokens_by_task`) — les budgets de génération sont dimensionnés pour les modèles locaux, pas pour une sortie longue.
4. Registre financier : nettoyé entre les courses (la recette exige un registre vierge au départ ; aucune préparation payante n'avait abouti). Deux appels de diagnostic réels ont été facturés puis effacés du registre de stage : ~665 µ$ au tarif local du dépôt [INFERENCE].
5. Vérification directe : `reasoning_effort: 'none'` **appliqué par le transport contrôlé** (`reasoning_tokens: 0` observés) — réflexion quasi gratuite conforme à la spécification.

### Campagne live — 8 cycles de préparation (bilan)
Chaque cycle : 2 parties vierges (mandat + grants + sélection recollés), registre nettoyé, recette `--phase prepare` avec appels réels. Motifs d'échec successifs, tous fail-closed et documentés :
1. Cycles 1-2 : `Permission denied` socket (droits uid 10001) → gate 409 — corrigé §8.1.
2. Cycle 2 : fraîcheur des parties (bios/ready consommés) → recréation systématique.
3. Cycles 3-4 : `world_context` — sortie `world_foundry` tronquée (1600 tokens, `finish_reason: length`) → budgets injectés (`providerCallBudgets` + `preGame.maxRequestedTokens`) — corrigé §8.3.
4. Cycles 5-6 : `scenario_plan` hors borne filaire (119-125 Ko > 64 Ko) puis contrat de sortie (`open_situation_unbound_handle`).
5. Cycle 7 : `open_situation_activity_bottleneck` (déterministe : 3 activités × 2 canaux = 6 handles mini, le modèle en produit 5) → **2 activités par monde**.
6. Cycle 8 : `world_context` + `rules_context` + `creative_critique` + **`scenario_plan` OK** (59,5 Ko, plan de 15 124 caractères validé) puis `opening_frame` hors borne filaire (**113,5 Ko**, +49,5 Ko) — **bloquant structurel** : le bundle d'ouverture dépasse la borne qualifiée de 64 000 octets pour tout monde généré. Dette « admission contextuelle au prompt » confirmée et chiffrée (voir RAPPORT.md §4).
Coût : 0,0055 $ par cycle complet au tarif local ; campagne ≈ 0,03 $ [INFERENCE] — plafond 3 respecté ×100. Preuves du dernier cycle : `logs/evidence-prepare-cycle8/`.

## 9. Données archivées (ce dossier)
- `config/` : script de démo live + politique de coût.
- `logs/` : sortie batterie complète, sortie démo live, extraits serveur/DB.
- `mocks/` : résultats des tests mockés (console, batterie 88 à transport simulé).
- `RAPPORT.md` : synthèse pour les chefs de projet.
