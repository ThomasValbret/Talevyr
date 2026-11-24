# Audit complet — LangSuite / Table Vivante v272 → v273

Date de l'audit : 13 juillet 2026  
Périmètre : archive `jdr_v272_native_tkinter_launcher_restore.tar.gz`, code extrait, interfaces JDR, persistance, launchers, tests, packaging et trajectoire produit.  
Empreinte SHA-256 de l'archive source : `b07cd434cd2764c506df7d6c8b6e11a7ced5f3ee84115c0015ca93dacbaeca3c`.

## 1. Verdict exécutif

Le projet est **cohérent comme bêta locale de JDR assisté par IA**, mais il n'est pas cohérent comme produit hébergé ni comme dépôt à double identité « éditeur LangGraph + jeu JDR » maintenu au même niveau. Son workflow principal fonctionne réellement : création d'une table, lobby, votes, préparation, passage en jeu, parole, actions, jets, tours IA, résolution d'une scène et sauvegarde. Un smoke HTTP réel l'a terminé en 5 tours.

- **Utilisable pour le workflow principal ?** Oui, localement, avec le backend seul et soit un fournisseur simulé/déterministe, soit un fournisseur réel préalablement validé.
- **Fiable au niveau de maturité apparent ?** Assez fiable pour une bêta locale supervisée. Pas assez pour une production distante ou une partie importante sans sauvegardes externes.
- **Trois problèmes dominants :** état de partie monolithique sans contrôle de concurrence ; suite historique contradictoire (59 échecs malgré 815 succès) ; architecture et interface devenues beaucoup trop larges autour d'un moteur de 20 684 lignes.
- **Trois actions à plus forte valeur :** introduire révision/transaction sur chaque mutation de partie ; séparer les tests de release actuels des contrats obsolètes puis migrer ces derniers ; extraire le moteur en services de domaine bornés autour du corridor création → table → tour → sauvegarde.
- **Direction recommandée :** poursuivre sur l'architecture actuelle **après consolidation**, avec une refonte partielle et incrémentale des frontières. Une réécriture complète n'est pas justifiée : le corridor et beaucoup de règles fonctionnent déjà.

## 2. Finalité reconstruite du projet

### But déclaré

Le README d'origine présentait LangSuite comme un éditeur visuel « LangGraph-first ». Il décrivait le JDR comme une branche ou un groundwork, et le jeu en ligne comme non terminé.

### But inféré du produit actuel

Le launcher choisit `jdr` par défaut, `/play` est le point d'entrée principal, 170 versions environ de passes JDR se sont accumulées depuis v103, et le code JDR représente environ 5 Mo. La direction réelle est donc **Table Vivante : un meneur de jeu IA local, un lobby multijoueur et une table navigateur**, l'éditeur LangGraph devenant une surface secondaire.

### Utilisateurs cibles

- Hôte/MJ qui prépare et lance une partie locale.
- Joueurs qui rejoignent via un code, choisissent/reçoivent un personnage, votent puis jouent depuis `/table` ou `/player`.
- Utilisateur avancé qui configure des modèles locaux/OpenAI-compatibles et les rôles IA.
- Secondairement, auteur technique de graphes LangGraph.

### Problèmes centraux résolus

- Préparer rapidement un monde, une campagne et une distribution.
- Orchestrer un MJ IA et des rôles IA sans cacher les indisponibilités du fournisseur.
- Offrir une boucle de table lisible : parole libre, intention, arbitrage, jet demandé, conséquence, tour suivant.
- Persister la session et créer des snapshots nommés.

### Promesses explicites et implicites

- Une partie locale « papier-first » doit rester jouable même si l'IA est lente ou dégradée.
- Une sélection de modèle non vide doit être validée avant lancement.
- Les joueurs ne doivent voir que leur information privée.
- Le launcher doit installer/lancer le JDR sans exiger le build React de l'éditeur.
- Les sauvegardes SQLite doivent permettre la reprise.

### Maturité

**Bêta locale avancée / outil interne**, pas production. Les flux sont riches et réels, mais l'authentification distante, la cohérence transactionnelle, la migration de données, la release CI et l'ergonomie de masse ne sont pas au niveau d'un service public.

## 3. Maturité actuelle et aptitude opérationnelle

| Dimension | État | Verdict |
|---|---|---|
| Installation JDR locale | Backend Python, sans npm | Utilisable ; test launcher à sec réussi |
| Création et lobby | Réels et persistés | Utilisables |
| Boucle de jeu | Réelle jusqu'à résolution et snapshot | Utilisable en bêta |
| Fournisseur IA | Ollama, OpenAI et compatibles ; validation préalable | Réel, mais aucun fournisseur externe réel n'a été exercé pendant cet audit |
| Persistance | SQLite + gros JSON de session | Fonctionne en séquentiel ; fragile en concurrence |
| Multijoueur distant | Routes nombreuses, comptes/groupes groundwork | Non prêt pour Internet |
| Packaging conteneur | Incomplet dans l'archive, corrigé | Layout importable ; build Docker non exécuté faute de binaire Docker |
| QA | Très volumineuse mais historiquement stratifiée | Contrat récent vert ; suite globale rouge |
| Exploitation | Logs launcher et quelques diagnostics UI | Observabilité production insuffisante |

## 4. Ce qui fonctionne réellement aujourd'hui

1. `/play`, `/table`, `/player` et les assets JDR sont servis directement par FastAPI sans dépendre du frontend React.
2. Le catalogue de mondes, règles, casts et scénarios est chargé depuis `branch_demo_content/`.
3. Le bootstrap crée projet, session SQLite, acteurs, scène, lobby et configuration du fournisseur.
4. Le lobby accepte deux sièges distincts, chat, votes, readiness, codes hôte/joueur et progression de phase.
5. La préparation asynchrone expose progression, streaming et récupération du fournisseur ; le lancement refuse honnêtement une préparation incomplète.
6. La table distingue parole de rôle et action mécanique, maintient l'acteur actif, demande/résout des jets et automatise les acteurs IA.
7. Le test v271 atteint le second round avec un faux fournisseur synchronisé/streamé.
8. Le smoke HTTP réel atteint une scène résolue en 5 tours puis crée une session de sauvegarde distincte.
9. Le portail joueur peut lire un transcript filtré, les jets publics, la narration de table et son briefing privé. La réponse joueur corrigée ne transporte plus les codes hôte/joueur ni les secrets des autres personnages.
10. Les launchers Linux et leur scénario install/launch/stop/reset/shortcuts/uninstall à sec passent.

Ce qui n'a pas été prouvé : qualité narrative d'un vrai modèle, jeu multi-processus sous charge, reprise après crash pendant une mutation, restauration depuis une sauvegarde corrompue, compatibilité Windows réelle, build frontend npm et build Docker complet.

## 5. Vue d'ensemble du système et de l'architecture

### Composants

| Zone | Responsabilité réelle |
|---|---|
| `main.py` | FastAPI, CORS, routes statiques, redirection `/play` → `/table` en jeu |
| `branch_demo/router.py` | 1 319 lignes de modèles Pydantic et endpoints JDR |
| `branch_demo/engine.py` | 20 684 lignes ; création, préparation, lobby, tours, mémoire, narration, saves et régie |
| `branch_demo/providers.py` | Appels HTTP Ollama/OpenAI-compatibles, streaming et jetons de validation |
| `branch_demo/*_studio.py`, `characters.py`, `npc_runtime.py` | Génération et projections métier spécialisées |
| `branch_demo_static/` | UI JDR vanilla : `play.js` 6 002 lignes, `table.js` 2 245 lignes |
| `db/` | SQLite ; projets et sessions, état de session sérialisé en JSON |
| `branch_demo_content/` | Contenus intégrés et bibliothèque utilisateur JSON |
| `api/`, `core/`, `client/`, `templates/` | Éditeur/compiler LangGraph secondaire et runtime associé |
| `qa/`, `tests/` | Launchers, probes et 237 fichiers de test |

L'OpenAPI contient 95 chemins et 102 opérations, dont la majorité sous `/api/play`.

### Flux principal

`/play` → validation provider éventuelle → `/api/play/bootstrap` → session/projet SQLite → lobby join/vote/ready → préparation asynchrone → phase `in_play` → `/table` → parole/action/jet/tours IA → scène résolue → snapshot de sauvegarde.

### Données et persistance

- Tables `projects`, `sessions`, `memory_collections`, `memory_entries`.
- Chaque `sessions.workspace_state` contient un document JSON très large.
- Une sauvegarde crée une nouvelle ligne `sessions`, puis met à jour la liste de slots dans le projet.
- Comptes/groupes et admin sont des fichiers JSON adjacents à `DB_PATH`, avec tokens en mémoire.

### Dépendances externes

FastAPI, Uvicorn, Pydantic, Jinja, WebSockets, LangChain/LangGraph et adaptateurs OpenAI/Anthropic. Le JDR appelle Ollama ou une API OpenAI-compatible via `urllib`; les clés sont lues depuis une variable d'environnement dont le nom est configuré.

### Frontières de confiance

- Navigateur hôte/Joueur ↔ API FastAPI.
- API ↔ SQLite et bibliothèque de contenus locale.
- API ↔ URL de fournisseur configurable.
- Éditeur secondaire ↔ compiler/runtime de graphes.
- Le bind direct est maintenant loopback par défaut ; le conteneur reste prévu pour écouter sur toutes les interfaces.

### Configuration et déploiement

- `DB_PATH`, `LANGSUITE_HOST`, `LANGSUITE_PORT`, `LANGSUITE_RELOAD`.
- Variables de clés fournisseur (`OPENAI_API_KEY`, etc.) indirectement sélectionnées par `apiKeyEnv`.
- Garde-fous runtime locaux documentés dans `docs/security_runtime_containment_advisory.md`.
- Installateurs Linux/Windows, launcher Tkinter et mode navigateur de repli.

### Duplication, dette et couplage

- `engine.py` concentre trop de responsabilités et multiplie les projections dérivées.
- Beaucoup de petits modules `*_truth.py` modélisent des variantes de cockpit très fines, tandis que le même état agrégé reste muté partout.
- `/player` et `/table` servent le même fichier ; l'alias est utile mais les anciens tests et docs se disputent encore la surface canonique.
- 245 Markdown à la racine, 144 sous `docs/` et 102 pass reports rendent la documentation active difficile à distinguer de l'historique.

## 6. Alignement produit-finalité

Le corridor actuel est aligné avec une table locale assistée par IA : il est découvrable depuis le launcher, réalisable de bout en bout, persisté et muni de messages de récupération fournisseur. Le produit était en revanche mal nommé et mal hiérarchisé : le README affirmait encore que l'éditeur LangGraph était le cœur tandis que le launcher et la majorité du développement visaient le JDR. Cette contradiction a été corrigée.

Les principaux faux-semblants restants sont :

- Les comptes/groupes « serveur » donnent une impression de produit en ligne, alors que `server_instance_status()` annonce lui-même `local_file_backed_server_stub`.
- Le cockpit expose une profondeur de régie bien supérieure à ce qu'un nouvel hôte doit comprendre pour lancer une partie.
- Les studios et dizaines de contrats de « truth » sont techniquement présents, mais une grande partie n'a pas de test navigateur de parcours humain.
- L'éditeur LangGraph et le jeu partagent un dépôt, des dépendances et un serveur sans proposition produit commune évidente.

Le cœur à conserver est : setup simple, validation fournisseur, lobby, table joueur, boucle de tour, récupération fournisseur, sauvegarde/reprise. Les studios avancés, la régie multi-rôle et l'éditeur LangGraph doivent rester secondaires ou être séparés en surfaces clairement nommées.

## 7. Constats classés par sévérité

### F-01 — Critique — Le mode hébergé n'a pas de frontière d'autorisation de session

- **Confiance :** élevée.
- **Preuve :** `branch_demo/router.py` expose lecture, action, roll, save, mémoire, régie et mutations PNJ par simple `session_id`; `get_game_session()` retourne encore l'état complet aux routes hôte. `branch_demo/server_instance.py` utilise un stub fichier et des tokens mémoire.
- **Impact :** sur un serveur accessible, un tiers connaissant/devinant un identifiant peut lire ou altérer une partie. Les secrets joueur ont été retirés de `/view`, mais l'API globale n'est pas une frontière distante complète.
- **Cause :** évolution d'un outil local vers un groundwork en ligne sans couche d'identité par session.
- **Correction :** capability tokens distincts hôte/joueur/spectateur, association siège-compte, politiques FastAPI centralisées, refus de démarrer en écoute publique sans configuration explicite.
- **Portée :** architecturale. **Risque de régression :** élevé.
- **Validation :** matrice d'accès par endpoint, tests IDOR, secrets croisés, rotation/révocation et restart.

### F-02 — Haute — Mutations concurrentes susceptibles d'écraser l'état

- **Confiance :** élevée sur le risque architectural ; perte de mise à jour non reproduite pendant cet audit.
- **Preuve :** `advance_async_preparation_for_session()`, les workers daemon, `get_game_session()` et les endpoints font tous `_load_session_state()` puis `update_session_workspace_state(...json.dumps(state))`. La table `sessions` n'a ni colonne de révision ni `UPDATE ... WHERE revision=?`.
- **Impact :** chat, jet, tour ou progression de préparation peuvent se perdre si deux requêtes partent en même temps ; une partie multi-joueur est précisément concurrente.
- **Cause :** document JSON unique utilisé comme base de données de domaine.
- **Correction :** transaction courte par commande, révision monotone/optimistic locking, retries bornés et séparation des événements append-only du snapshot.
- **Portée :** architecturale. **Risque :** moyen à élevé.
- **Validation :** tests concurrents avec barrières, 100 mutations parallèles, invariant de révision et reprise après conflit.

### F-03 — Haute — La suite globale n'est pas une porte de release fiable

- **Confiance :** élevée.
- **Preuve :** `pytest -q` : **59 failed, 815 passed, 2 skipped**. Les échecs attendent notamment l'ancien redirect `/player`, 9 connecteurs au lieu de 10, un lancement IA sans validation, d'anciens labels ou composants React déplacés.
- **Impact :** impossible de distinguer rapidement régression et obsolescence ; risque de livrer malgré du rouge chronique.
- **Cause :** tests ajoutés version après version sans migration/suppression des contrats remplacés.
- **Correction :** geler une spécification actuelle, migrer ou archiver chaque test rouge avec décision documentée, puis exiger zéro échec.
- **Portée :** consolidation QA. **Risque :** faible si les décisions sont explicites.
- **Validation :** full suite verte et test de non-régression du corridor. Une porte locale actuelle a été ajoutée en attendant.

### F-04 — Haute — Persistance distribuée et archive source impropre à une livraison

- **Confiance :** élevée.
- **Preuve :** l'archive source contenait `db/langgraph_builder.db` de 235 401 216 octets ; `PRAGMA integrity_check` levait `sqlite3.DatabaseError: database disk image is malformed`. L'import `db` échouait avec ce fichier, alors qu'une DB neuve passait les CRUD.
- **Impact :** installation inutilisable, archive énorme, confusion entre code et données, risque de perte de partie.
- **Cause :** état runtime emballé malgré `.gitignore`, absence de contrôle de packaging.
- **Correction :** ne jamais distribuer la DB, initialiser au premier lancement, ajouter backup/restore et test d'intégrité au démarrage.
- **Portée :** locale + architecture données. **Risque :** faible pour l'exclusion, moyen pour migrations.
- **Validation :** archive sans DB, bootstrap à froid, sauvegarde/restauration, corruption simulée. Le package corrigé exclut DB/caches/bytecode.

### F-05 — Haute — Le moteur métier est devenu un monolithe à très fort rayon de blast

- **Confiance :** élevée.
- **Preuve :** `branch_demo/engine.py` = 1 478 770 octets / 20 684 lignes ; `play.js` = 6 002 lignes. Lobby, mémoire, provider, tours, sauvegarde et régie partagent le même document.
- **Impact :** revue difficile, régressions croisées, onboarding lent, tests obligés d'asserter des chaînes et détails internes.
- **Cause :** passes incrémentales répétées sans extraction après stabilisation des concepts.
- **Correction :** extraire, dans cet ordre, repository/transaction de session, service de lobby, service de tour/résolution, préparation provider et projections de lecture.
- **Portée :** architecturale incrémentale. **Risque :** moyen.
- **Validation :** mêmes tests de contrat aux frontières avant/après chaque extraction.

### F-06 — Haute, corrigée — Le conteneur ne pouvait pas démarrer le JDR

- **Confiance :** élevée.
- **Preuve :** le Dockerfile source ne copiait que `main.py`, `api/`, `core/`, `db/`, `templates/`, alors que `main.py` importe `branch_demo` et lit contenus/registry/contracts.
- **Impact :** `ModuleNotFoundError` au démarrage et absence des surfaces JDR.
- **Cause :** Dockerfile resté aligné sur l'ancien éditeur.
- **Correction appliquée :** copie de `branch_demo`, `branch_demo_content`, `branch_demo_static`, `artifact_registry` et contrats client requis.
- **Portée :** locale. **Risque :** faible.
- **Validation :** layout conteneur synthétique importé, OpenAPI 94 chemins dans ce layout. Build Docker réel restant à exécuter.

### F-07 — Moyenne — Tokens provider et sessions de comptes non durables

- **Confiance :** élevée.
- **Preuve :** `_PROVIDER_VALIDATION_TOKENS`, `_ACTIVE_TOKENS` et `_ACTIVE_PLAYER_TOKENS` sont des dictionnaires process-local.
- **Impact :** redémarrage = revalidation du provider et déconnexion ; comportement différent entre workers.
- **Cause :** groundwork local.
- **Correction :** jetons hachés persistés avec TTL, audience et révocation, ou session signée ; documentation claire du coût de revalidation.
- **Portée :** architecturale pour mode serveur. **Risque :** moyen.
- **Validation :** restart et multi-worker.

### F-08 — Moyenne — Dépendances et builds non reproductibles

- **Confiance :** élevée.
- **Preuve :** `requirements.txt` ne fixe que des minimums ; aucun lock Python ; trois URLs du lock npm pointaient vers un registre interne ; `npm ci` a rencontré des tarballs corrompus dans l'environnement d'audit.
- **Impact :** installations différentes, régressions transitoires et difficulté à reproduire une release.
- **Cause :** requirements de développement utilisés comme manifeste de release.
- **Correction :** contraintes/lock générés, mise à jour contrôlée, registry npm public normalisé, hash/SBOM.
- **Portée :** build. **Risque :** faible à moyen.
- **Validation :** installation vierge hors réseau interne, deux builds identiques.

### F-09 — Moyenne — Interface trop dense et localisation incomplète

- **Confiance :** élevée.
- **Preuve :** `play.html` 924 lignes et `play.js` 6 002 lignes ; page `lang="en"` avec texte français ; `/table` mélange « Show join details », « Optional join preferences » et français.
- **Impact :** charge cognitive, accessibilité vocale/localisation incohérente, difficulté à découvrir le chemin minimal.
- **Cause :** accumulation de contrôles avancés sur une même page.
- **Correction :** assistant en 3 étapes, français/anglais cohérent, cockpit avancé séparé, audit clavier/lecteur d'écran.
- **Portée :** produit/UI. **Risque :** moyen.
- **Validation :** tests navigateur, axe, parcours novice chronométré.

### F-10 — Moyenne — Observabilité insuffisante pour diagnostiquer une vraie table

- **Confiance :** moyenne à élevée.
- **Preuve :** événements provider et launcher existent, mais aucun pipeline métriques/traces, corrélation de requête ou journal de mutation durable n'est configuré.
- **Impact :** les attentes, écrasements de state et erreurs fournisseur sont difficiles à attribuer après coup.
- **Cause :** priorité aux surfaces de vérité UI plutôt qu'à la télémétrie opérationnelle.
- **Correction :** logs JSON avec session/revision/command, métriques latence/erreur/provider, journal d'événements borné.
- **Portée :** architecture exploitation. **Risque :** faible.
- **Validation :** scénario de panne fournisseur et conflit de révision observable sans données privées.

### F-11 — Moyenne, corrigée — Vue joueur trop large

- **Confiance :** élevée.
- **Preuve :** `get_game_view()` copiait tout `state`, ne filtrant que `history`, puis retournait `{**bundle}` avec codes et secrets.
- **Impact :** objectifs privés, notes de régie et codes pouvaient apparaître dans la réponse joueur.
- **Correction appliquée :** redaction récursive des secrets/codes, filtrage croisé par claim de siège, régression dédiée.
- **Portée :** locale. **Risque :** moyen.
- **Validation :** tests secrets de deux personnages et claim du mauvais siège : réussis.

### F-12 — Faible — Métadonnées de packaging génériques

- **Preuve :** `python-template`, auteur fictif, description vide, dépendances vides dans `pyproject.toml`.
- **Correction appliquée :** nom `langsuite-table-vivante`, version `0.2.72`, description et dépendances cohérentes.

## 8. Évaluation QA et tests

- 237 fichiers de tests, 5 424 occurrences d'`assert`.
- 133 fichiers utilisent `TestClient`, 21 `subprocess`, 164 lisent du code source avec `read_text()`.
- Point fort : couverture fonctionnelle remarquable des règles, du lobby, des tours, de la préparation et des projections.
- Point faible : beaucoup de tests prouvent la présence d'une chaîne/structure au lieu du comportement utilisateur ; les versions historiques ne sont pas migrées.
- Le corridor v271 avec faux provider teste réellement provider → lobby → préparation → `in_play` → tour 2.
- Le smoke HTTP lance un vrai Uvicorn et vérifie création → deux joueurs → votes/ready → table → 5 tours → scène résolue → save.
- Aucun test navigateur réel n'a été exécuté ; le frontend JDR vanilla n'est donc pas validé visuellement.
- Aucun CI n'était présent. `qa/run_jdr_release_gate.sh` fournit maintenant une porte locale, mais une CI hébergée et la migration du full suite restent nécessaires.

## 9. Évaluation sécurité et fiabilité

Le package ne montrait aucun binaire ELF/PE/Mach, aucun motif de reverse shell, mineur ou downloader, et seulement les IP `127.0.0.1` et `0.0.0.0`. Les URLs observées correspondent aux fournisseurs locaux/cloud, à npm et à trois références de registre interne dans le lock npm. Cela ne prouve pas l'absence absolue d'incident, mais aucun payload attribuable à un visiteur n'a été confirmé.

Les corrections de confinement empêchent par défaut l'exécution de Python personnalisé et les mutations hôte non autorisées, valident l'origine WebSocket et rendent l'écoute directe locale par défaut. La vue joueur est désormais expurgée. Le produit reste néanmoins **local/internal-first** : le stub de comptes, les endpoints de session non autorisés individuellement et les URLs provider configurables interdisent de le considérer comme Internet-ready.

Côté fiabilité, la sauvegarde séquentielle fonctionne et crée des snapshots distincts. Les risques dominants restent la concurrence sur le JSON de session, l'absence de migrations versionnées/backup automatisé et les workers daemon non durables.

## 10. Analyse des écarts prévu/réel

| Capacité prévue | État réel et preuve | Manque / impact | Cible | Effort | Priorité |
|---|---|---|---|---|---|
| Lancer une partie locale | Smoke HTTP complet réussi | Aucun test navigateur | Parcours navigateur E2E | M | P1 |
| MJ IA réel | Adaptateurs + validation + fake provider validés | Qualité et compatibilité de vrais modèles non testées | Matrice Ollama/OpenAI-compatible | M | P1 |
| Multijoueur | Lobby/sièges/table réels | Auth session et concurrence insuffisantes | Capabilities hôte/joueur + révisions | Architectural | P0 |
| Secrets joueur | Vue privée réelle ; fuite de state corrigée | Endpoint global encore local-only | Projection publique stricte partout | L | P0 avant hébergement |
| Sauvegarde/reprise | Snapshots SQLite réels | DB source corrompue, pas de restore/backup robuste | Migrations + backup + integrity gate | L | P0 |
| Produit simple | Setup simple existe | Cockpit et studios dominent encore le volume | Parcours novice 3 étapes | M | P1 |
| Packaging | Launcher JDR réel ; Docker corrigé | Build Docker non exécuté, deps non lockées | Release reproductible | M | P1 |
| Qualité release | 94 tests actuels + smoke verts | Full suite 59 rouges | Full suite verte, CI obligatoire | M | P0 |
| Éditeur LangGraph | Toujours substantiel | Concurrence avec l'identité JDR | Produit secondaire séparé | L | P2 |

Décisions autrefois raisonnables mais dépassées : document JSON unique pour prototyper vite ; un seul `engine.py` pour itérer ; fichiers JSON pour comptes ; tests cumulatifs par version ; cockpit unique. Elles ne conviennent plus à une bêta multi-joueur.

## 11. Produit et architecture cibles recommandés

### Définition produit

**Table Vivante est une table de JDR locale, assistée par un MJ IA configurable, qui permet à un hôte de créer une partie en quelques minutes et à des joueurs de rejoindre, parler, agir, lancer les dés et reprendre une sauvegarde sans manipuler l'infrastructure IA.**

### Cœur

- Setup simple et validation fournisseur.
- Lobby avec code, sièges, votes et readiness.
- Table joueur avec transcript, action/parole, jets et état du tour.
- Préparation/récupération IA honnête.
- Sauvegarde, reprise et export de campagne.

### Secondaire

- Studios monde/campagne/personnage.
- Cockpit multi-rôle avancé.
- Mémoire/RAG avancée.
- Éditeur LangGraph, idéalement servi sous une application ou un package distinct.

### À différer

- Hébergement public et groupes tant que l'autorisation et la concurrence ne sont pas corrigées.
- Nouveaux micro-contrats de cockpit avant consolidation.
- Nouvelles abstractions « truth » sans workflow utilisateur et test comportemental.

### Frontières recommandées

1. `GameSessionRepository` : transaction, révision, migration, snapshot.
2. `LobbyService` : join/vote/ready/advance et politiques hôte/joueur.
3. `TurnService` : commandes, règles, jets, réactions et événements.
4. `PreparationService` : tâches durables, budgets, recovery provider.
5. `PlayerProjection` / `HostProjection` : aucune réponse brute du state.
6. `ProviderGateway` : allowlist de schémas/hôtes selon mode local/hébergé.
7. Routes FastAPI fines, sans logique métier.

### Définition de « production-ready »

- Zéro échec dans la suite canonique et CI sur Linux/Windows.
- Auth/capability par session, endpoint et siège ; aucune donnée privée dans une projection non autorisée.
- Révisions transactionnelles et tests concurrents.
- Migrations, backup automatique, test d'intégrité et restauration documentée.
- Dépendances verrouillées et image reconstruisible.
- Tests réels Ollama + un fournisseur OpenAI-compatible, avec timeouts/recovery.
- Test navigateur complet, clavier et accessibilité de base.
- Logs corrélés et diagnostics exploitables sans exposer les prompts/secrets.

## 12. Feuille de route priorisée

### Stabilisation immédiate

| Action | Pourquoi / bénéfice | Portée et dépendances | Risque | Effort | Critère d'acceptation / tests |
|---|---|---|---|---|---|
| P0 — Révision transactionnelle des sessions | Empêche les tours/jets/chat perdus | DB + repository avant extraction moteur | M | L | 100 mutations concurrentes, aucune perte, conflits retriés |
| P0 — Décider/migrer les 59 tests rouges | Restaure la confiance release | Product owner pour anciens comportements | F | M | `pytest -q` zéro échec ou archive explicitement exclue |
| P0 — Capability hôte/joueur | Rend le multi-joueur défendable | Projection publique et comptes | H | Architectural | Matrice d'accès/IDOR verte |
| P0 — Intégrité/backup DB | Protège les parties | Migration et UX de récupération | M | M | corruption détectée, backup restauré |

### Consolidation court terme

| Action | Bénéfice | Portée | Risque | Effort | Acceptation |
|---|---|---|---|---|---|
| P1 — Extraire repository + LobbyService | Réduit le rayon de blast | Incrémental sous tests actuels | M | L | routes inchangées, corridor vert |
| P1 — Assistant setup 3 étapes | Réduit charge cognitive | `/play`, i18n | M | M | novice lance sans ouvrir le cockpit |
| P1 — Lock Python/npm et CI | Builds reproductibles | Packaging | F | M | install vierge + hash/SBOM |
| P1 — Matrice providers réels | Prouve la promesse IA | Ollama + OpenAI-compatible | F | M | validation, préparation, turn, recovery verts |
| P1 — Backup/export campagne | Valeur utilisateur directe | DB + format versionné | M | M | export/import round-trip |

### Évolution moyen terme

| Action | Bénéfice | Effort | Acceptation |
|---|---|---|---|
| P2 — Extraire TurnService et projections | Maintenabilité/performance | L | état brut inaccessible aux routes joueur |
| P2 — Jobs durables de préparation | Reprise après crash | L | restart au milieu d'une tâche sans perte |
| P2 — Observabilité structurée | Support opérationnel | M | latence/erreur/revision corrélées |
| P2 — Tests navigateur/a11y | Usabilité réelle | M | parcours host/player automatisé |
| P2 — Séparer l'éditeur LangGraph | Identité produit nette | L | dépendances/builds indépendants |

### Opportunités ultérieures

- Hébergement public, groupes persistants et invitations.
- Bibliothèque de campagnes partageables.
- Images de scène réellement générées après validation du cœur textuel.
- Régie multi-modèle et optimisation de coûts.
- Plugins de règles, une fois le kernel et les migrations stabilisés.

## 13. Gains rapides

- Utiliser `qa/run_jdr_release_gate.sh` avant chaque livraison.
- Déplacer les 245 rapports racine dans une archive de développement indexée.
- Ajouter `.env.example` sans secret et une page « premier lancement ».
- Uniformiser les libellés FR/EN de `/table`.
- Ajouter un bouton export/backup visible après sauvegarde.
- Normaliser le lock npm pour supprimer le registre interne.
- Ajouter une vérification « aucune DB/pyc/cache dans le tar » au packaging.

## 14. Changements implémentés

1. Exclusion de la DB corrompue, bytecode et caches du package corrigé.
2. Confinement du runtime dynamique et remplacement de l'`exec` généré par normalisation AST + rendu direct.
3. Origines WebSocket/CORS bornées et bind local direct par défaut.
4. Redaction de la projection joueur : codes, secrets d'autres acteurs et champs de régie ; claim siège/acteur vérifié.
5. Correction du stop launcher Linux sous `set -e`.
6. Correction du test table : spectateurs autorisés à lire, acteur requis pour déclarer.
7. Smoke HTTP aligné sur `/table` et rendu déterministe par `preparation/tick forceComplete`.
8. Porte de release locale ajoutée.
9. Dockerfile complété pour le JDR.
10. README recentré sur Table Vivante et `pyproject.toml` rendu cohérent.
11. Tests de régression ajoutés pour confinement et confidentialité joueur.

## 15. Validation exécutée et résultats exacts

### Inventaire et intégrité de l'archive

- Inspection tar : 1 247 membres, 1 198 fichiers, 49 dossiers ; aucun lien symbolique/hardlink/device/traversal.
- SHA-256 source : `b07cd434cd2764c506df7d6c8b6e11a7ced5f3ee84115c0015ca93dacbaeca3c`.
- SQLite source : `PRAGMA integrity_check` impossible, `database disk image is malformed`.
- Scan types/chaînes/adresses : pas de binaire natif ni motif payload confirmé ; IP brutes `127.0.0.1`, `0.0.0.0`.

### Commandes de validation principales

```text
python -m compileall -q main.py api core db branch_demo qa
Résultat : succès.

python -m pytest -q
Résultat : 59 failed, 815 passed, 2 skipped, 1 warning in 117.31s.

python -m pytest -q <tests v245..v272> tests/test_v95_cross_platform_launcher.py tests/test_security_runtime_containment.py tests/test_player_view_privacy.py
Résultat final : 94 passed, 1 warning in 10.89s.

python -m pytest -q tests/test_player_view_privacy.py tests/test_v125_secret_briefings_and_relationship_arcs.py::test_bootstrap_and_private_view_expose_private_briefings_and_arc_seeds tests/test_v247_game_loop_creation_turns_end_and_wiring.py tests/test_v259_turn_loop_player_table_conductor.py tests/test_v271_full_launch_corridor_turn2_qa.py
Résultat final : 8 passed, 1 warning in 6.05s.

PYTHON_BIN=/tmp/langsuite-audit-venv/bin/python LANGSUITE_QA_PORT=8878 bash qa/run_jdr_release_gate.sh
Résultat : 94 passed ; smoke HTTP status ok, 5 tours, scène resolved, progress 4/4, snapshot distinct.

Extraction du package final puis `PYTHON_BIN=/tmp/langsuite-audit-venv/bin/python LANGSUITE_QA_PORT=8879 bash qa/run_jdr_release_gate.sh`
Résultat : 94 passed, 1 warning in 11.86s ; smoke HTTP status ok, 5 tours, scène resolved, progress 4/4, snapshot distinct.

bash qa/linux/Stop-LangSuite.sh --dry-run --log-path /tmp/langsuite-stop-audit.log
Résultat final : succès.

Import d'un layout reproduisant les COPY Docker
Résultat : import main réussi ; OpenAPI 94 chemins dans ce layout synthétique.
```

Le premier appel direct du smoke sans serveur a échoué `Connection refused` comme attendu. Le premier smoke avec serveur a ensuite exposé la course de préparation (`HTTP 422 préparation encore en cours`) ; après correction du probe, il passe. Une première sélection pytest a aussi échoué avant exécution car deux noms de fichiers étaient inexacts ; elle n'a pas été comptée comme validation.

### Limitations environnementales

- `npm ci` n'a pas abouti à cause de tarballs signalés corrompus dans cet environnement ; aucun build frontend n'est déclaré réussi.
- Docker n'était pas disponible ; seul le layout runtime a été reproduit et importé.
- Aucun vrai fournisseur IA externe ni navigateur graphique n'a été utilisé.
- Warning persistant : Starlette indique que `httpx` via `starlette.testclient` est déprécié et suggère `httpx2`.

## 16. Incertitudes et questions pour le product owner

1. Table Vivante devient-il officiellement le produit principal, l'éditeur LangGraph étant séparé/secondaire ?
2. Le produit doit-il rester local/LAN ou viser un hébergement Internet ? La réponse change l'ordre des travaux d'authentification.
3. Les anciennes sémantiques (jets libres à conséquence, `/player` canonique, lancement provider sans probe) doivent-elles être supprimées définitivement ?
4. Quelle garantie de sauvegarde est attendue : snapshots locaux, export fichier, backup automatique, cloud ?
5. Quel est le nombre maximal de joueurs et de parties simultanées visé ?
6. Quels fournisseurs/modèles forment la matrice officiellement supportée ?
7. Français d'abord, anglais d'abord, ou localisation complète des deux ?

## 17. Prochaine passe de développement recommandée

Faire une passe **« session fiable »** sans ajouter de nouvelle mécanique :

1. Ajouter `revision` à `sessions` et un repository transactionnel avec conflit explicite.
2. Migrer lobby, chat, roll et action vers des commandes atomiques.
3. Écrire un test de concurrence reproductible avec deux joueurs et le worker de préparation.
4. Projeter séparément `HostSessionView`, `PlayerSessionView` et `SpectatorSessionView`.
5. Trier les 59 tests rouges : migré, remplacé ou archivé avec justification.
6. Terminer par le release gate, le full suite et le smoke HTTP.

Cette passe apporte plus de valeur qu'une nouvelle fonction de régie : elle protège directement chaque partie, chaque tour et chaque sauvegarde tout en préparant l'extraction progressive du monolithe.
