# Mission Codex sur le VPS — Talevyr

Date : 11 novembre 2026. Mandat de Quentin : corriger, lancer, jouer, observer, corriger et relancer, sans lui faire réinstaller le jeu à chaque itération. Tu exécutes cette mission directement sur le serveur, avec l’authentification Codex du compte déjà connecté.

## Reprise après le premier déploiement — prochaine passe

Le rapport `docs/coordination/VPS_STATUS.md` publié sur `main` au commit `b50376082d86f5a2ce745b284595a6d3f10328b5` décrit un service actif depuis `/opt/Talevyr-release`, SHA testé et déployé `0434dba996311086ff90f0fb7a684091fd037b09`. Les trois commits suivants ne changent que ce rapport. Les 486 tests sont réussis ; aucune nouvelle correction applicative ni recette IA réelle n’a été réalisée. Ces constats viennent du rapport serveur : vérifie les éléments nécessaires à la reprise, sans refaire inutilement tout le déploiement.

**La mission continue. Priorités immédiates : service indépendant de ta session, sauvegarde durable, inspection visuelle, puis partie réelle et corrections.** Une réponse HTTP 200 depuis une session dédiée ne suffit pas à prouver la supervision.

### 1. Fermer les lacunes d’exploitation

- Identifier précisément comment le PID actif est lancé. Si aucun superviseur n’existe, mettre en place une unité systemd limitée à Talevyr, ou employer le superviseur déjà installé. Conserver le répertoire release, l’interpréteur, un seul worker et l’écoute sur `127.0.0.1:8000`. Relever les variables et chemins utiles sans afficher de secret. Préserver la base active `/opt/Talevyr/db/langgraph_builder.db`, les connexions existantes et les autres données persistantes ; vérifier aussi contenus, mémoire et registre, pas seulement `DB_PATH`.
- Passer proprement du processus manuel au service : arrêter seulement le processus identifié, éviter deux moteurs concurrents sur la même base, puis contrôler PID, répertoire, journaux et réponses HTTP. Vérifier son fonctionnement depuis un nouveau processus de contrôle, après fin du shell de lancement. Tester le redémarrage de l’application et la reprise d’une campagne de recette. Ne pas redémarrer le VPS pour cela.
- Les sauvegardes mentionnées sont dans `/tmp`. En conserver une copie vérifiée hors de ce répertoire, dans un emplacement privé durable dédié à Talevyr, avec permissions restrictives. Préserver les copies existantes. Documenter ce que la sauvegarde couvre réellement : SQLite seul n’inclut pas les clés, contenus et autres fichiers. Faire une restauration de contrôle dans un emplacement temporaire isolé, jamais sur la base active. Aucune programmation de sauvegarde périodique demandée ici.
- Indiquer si le service est activé pour le prochain démarrage. Distinguer cette configuration d’un reboot réellement testé. Conserver une procédure de retour vérifiée.

### 2. Vérifier l’interface sans attendre le solde API

Installer si nécessaire un navigateur de recette dans l’environnement de test isolé, depuis ses sources officielles. Examiner la version réellement servie : configuration IA, ajout et changement de clé, modèle, erreur de validation, carnet, fiche, table, saisie et défilement, attente de jet, savoirs et sauvegardes. Utiliser des credentials factices pour les tests négatifs isolés sans remplacer une connexion réelle. Capturer le rendu bureau et petite largeur, relever les erreurs JavaScript et les éléments inaccessibles.

Les fixtures restent utiles pour reproduire les erreurs d’interface sans coût, mais distinguer ces essais d’un parcours avec le véritable backend et de vrais modèles. Une vérification DOM ne remplace pas une capture visuelle. L’assistant ChatGPT n’a toujours pas accès au contrôle effectif du navigateur utilisateur ; sa tentative de prise de contrôle a encore expiré. Ne pas attendre ce canal pour exécuter les contrôles disponibles sur le serveur.

### 3. Reprendre les vrais modèles et le jeu

L’absence de visibilité sur le solde OpenAI n’empêche ni les tests sans fournisseur, ni les essais d’Ollama réellement local. Examiner `/api/tags`, choisir un modèle déjà installé, puis effectuer une requête bornée via le même adaptateur que Talevyr. Mesurer la latence, le contenu reçu et les tokens lorsque disponibles. En cas d’échec, distinguer transport, délai, réponse vide, raisonnement séparé, sortie tronquée et refus du validateur. Limiter les reprises ; ne pas relancer indéfiniment une requête identique. Ne pas assimiler Ollama Cloud à l’inférence locale.

Si un modèle local produit des réponses utilisables, lancer immédiatement une petite vraie campagne puis les parcours de jeu ci-dessous. Corriger les blocages observés et rejouer. Les essais locaux ne consomment pas le crédit API OpenAI ; ils doivent néanmoins respecter les ressources de la machine.

Pour les appels externes, l’autorisation initiale de Quentin reste valable : jusqu’à 10 € au total pour la recette, en pouvant utiliser tout le crédit restant du compte de test qu’il déclare prépayé, sans recharge automatique. Ce n’est pas une nouvelle enveloppe de 10 €. Aucun achat, aucune recharge, aucun relèvement de plafond ni changement vers un autre compte payant n’est autorisé. Les crédits Codex ne sont pas un budget d’API du jeu. L’absence d’accès au tableau de facturation ne retire pas cette autorisation et ne justifie pas, à elle seule, l’absence de tout essai réel ; elle ne permet pas non plus d’affirmer que 10 € restent disponibles.

Avec la connexion existante, commencer par un appel minimal, puis une courte séquence de jeu, sans initiatives IA autonomes. Borner nombre d’appels, contexte, sorties, délais et reprises ; examiner les usages disponibles entre petits lots. Arrêter les appels payants en cas de quota/crédit épuisé, de plafond connu atteint, ou d’élément contredisant le fonctionnement prépayé déclaré. Ne pas répéter les erreurs d’authentification ou de quota. Si un obstacle financier distinct de la seule absence de tableau de bord empêche de respecter l’enveloppe, isoler ce volet et poursuivre Ollama, interface et corrections. Ne pas inventer de solde ni de tarif. Réutiliser les compteurs existants : les plafonds de sortie demandés de `generationCostRuntime` ne sont pas des coûts facturés. Séparer usages observés, estimations et historique inconnu. Une clé expirée doit être signalée sans copie du secret.

Objectif de cette passe : commencer par 6 à 10 interventions et corriger les blocages avant d'élargir ; obtenir une vraie séquence jouée et vérifiée avec PNJ, compagnon, déplacement, jet manuel, question privée, choix ayant une conséquence et sauvegarde/reprise. Ensuite élargir aux deux campagnes de genres et ouvertures différents prévues dans la mission. Vérifier l’état persistant et l’absence de tours consommés à tort après une erreur technique. Ne pas présenter le simple passage des mêmes 486 tests comme une avancée sur la qualité narrative.

### 4. Retour attendu

Mettre à jour `docs/coordination/VPS_STATUS.md` après ces contrôles avec l’unité ou le superviseur, la preuve de fonctionnement hors session de lancement, les sauvegardes durables, les captures expurgées, les modèles réellement testés et au moins quelques entrées de recette avec état avant/après. Séparer réussi, échoué et non testé. Pour chaque blocage restant, indiquer ce qui a été tenté et pourquoi les autres tâches ne peuvent pas le résoudre.

Corriger, tester, intégrer et déployer les modifications utiles dans le mandat existant. Ne pas relancer la totalité des tests sans changement ou inquiétude nouvelle : commencer par les cas concernés, puis effectuer les vérifications nécessaires sur le candidat final. Les consignes détaillées ci-dessous restent applicables ; leurs étapes déjà prouvées n’ont pas à être répétées pour la forme.

## Résultat attendu et autonomie

Rendre Talevyr effectivement jouable sur le VPS, puis laisser la version corrigée en service. Termine les corrections autorisées, leurs tests, leur intégration Git et leur déploiement ; ne t’arrête pas à un audit ou à une PR qui attendrait une permission déjà donnée. Un serveur HTTP qui répond ou une suite de tests verte ne prouvent pas une partie satisfaisante.

Tu peux inspecter et modifier Talevyr, créer des campagnes de recette, installer les seules dépendances de développement nécessaires dans un environnement isolé, sauvegarder, déployer et redémarrer l’application. Préserve les parties existantes, les secrets et les modifications locales. Ne redémarre pas tout le VPS, ne touche pas aux autres applications, aux comptes, au pare-feu ou à l’exposition réseau. Ne supprime pas les données pour faire passer un test. Demande une décision seulement si un obstacle exige une action irréversible, des moyens supplémentaires ou un changement de périmètre ; poursuis les autres travaux indépendants.

Respecte les instructions locales applicables. Ne contourne pas les contrôles d’accès ou d’approbation de ton environnement.

## Références vérifiées, à confronter à l’état présent

- Dépôt : https://github.com/ThomasValbret/Talevyr
- VPS attendu : `srv2084640.hstgr.cloud`, identifiant Hostinger `2084640`, adresse précédemment observée `187.126.8.38`.
- Checkout source préservé : `/opt/Talevyr`. Répertoire en service selon le rapport : `/opt/Talevyr-release`. Vérifie la machine et le vrai répertoire du processus avant toute modification.
- Correctifs déjà intégrés sur `main` par la PR https://github.com/ThomasValbret/Talevyr/pull/1 : commit `29c210417805ba116367290249f763d4c2254afa`.
- Validation antérieure : 41 suites, 407 tests Python et 79 tests JavaScript réussis localement. Ce n’est PAS une validation du déploiement VPS ou des nouvelles réponses de vrais modèles.
- L’assistant de cette conversation n’a exécuté aucune commande sur le VPS. Le rapport de Codex serveur décrit maintenant le déploiement de `0434dba996311086ff90f0fb7a684091fd037b09`, qui contient les corrections ci-dessus. Confirme l’état effectif avant une nouvelle intervention.

Lis d’abord `qa/RECETTE_VPS_2026-11-11.md`, `qa/artifacts/recette-vps-2026-11-11.json`, `docs/console_lot13.md`, `deploy/server/README.md`, le script `qa/run_lot13_checks.py` et les éventuels AGENTS.md. Examine le code existant avant d’ajouter une fonction déjà présente. Le projet vient de GraphWrite-RPG ; son moteur et ses mémoires sont volumineux, une réécriture générale sans diagnostic n’est pas demandée.

## 1. Reprendre l’installation existante

1. Relever le dépôt, sa branche, son SHA, ses modifications, les worktrees et les éventuels agents déjà actifs. Faire `git fetch origin`, puis vérifier que le correctif est présent dans la branche à reprendre. Ne pas appliquer de reset forcé ou écraser une modification inconnue.
2. Identifier le lancement effectif : systemd, Compose, autre superviseur ou processus manuel. Relever seulement les informations nécessaires : répertoire, interpréteur/image, utilisateur, port, chemins de données et journaux. Ne pas publier les variables d’environnement complètes ni les secrets.
3. Identifier la base, les contenus et les paramètres réellement utilisés. Faire une sauvegarde cohérente et vérifiée avant toute mise à jour ; préserver les références aux connexions IA. Si SQLite est actif, utiliser une sauvegarde cohérente ou arrêter brièvement le seul service concerné, pas une simple copie hasardeuse de la base ouverte.
4. Travailler dans un checkout/worktree propre relié au dépôt, avec une seule branche de travail pour cette mission, en réutilisant une branche appropriée si elle existe. Conserver le service disponible pendant les tests isolés. Ne pas lancer deux moteurs sur les mêmes données ni augmenter le nombre de workers : certains registres sont encore en mémoire.
5. Installer et tester les corrections déjà présentes, avant d’ajouter les suivantes. Employer le mécanisme de déploiement existant. Le dossier `deploy/server` documente Compose, mais sa présence ne prouve pas que le VPS l’utilise. Ne migre pas aveuglément une installation systemd vers Docker.
6. Vérifier le contrôle de santé, les journaux et une vraie requête applicative. Identifier le code effectivement chargé, et pas seulement le HEAD d’un worktree. Vérifier la supervision et un redémarrage contrôlé de Talevyr avec reprise de données. Aucun reboot de machine n’est nécessaire.

## 2. Connexions IA et budget

Les crédits de ton compte Codex servent à ton travail de codeur. Ils ne constituent pas une clé API pour Talevyr et ne remplacent pas son fournisseur MJ.

Une connexion OpenAI avait été enregistrée dans le jeu sous « Clé principale », avec une durée de validité annoncée de 24 heures. Vérifie son fonctionnement par le parcours existant sans afficher ou copier son secret. Quentin a autorisé jusqu’à 10 € au total pour les appels IA de recette, en autorisant de tout utiliser si nécessaire. Une partie a déjà été consommée : ne présume pas que 10 € restent disponibles. Ne rachète pas de crédit, n’active pas de recharge et ne relève pas les plafonds. Consigne les appels, tokens et coûts observables ; distingue une estimation du montant réellement facturé. Ne lance pas d’initiatives IA autonomes sans surveillance.

Ollama répondait via `http://127.0.0.1:11434` et listait notamment `qwen3:8b` et `qwen3:0.6b`. Leurs tests de réponse avaient échoué sans diagnostic exploitable. Le correctif demande désormais `think: false` pour Qwen3. Vérifie les modèles effectivement installés, la latence, les réponses, les limites de sortie et la charge mémoire/CPU avant de lui confier un rôle. Un catalogue accessible ne vaut pas validation de l’inférence. Réutilise les petits modèles pour les tâches où ils réussissent réellement. N’impose pas Ollama à une configuration API fonctionnelle. `gpt-4.1-mini` a permis la recette précédente ; ce constat n’est pas un classement général des modèles.

## 3. Reproductions prioritaires

Campagne réelle à préserver : « Recette 11 novembre — Les routes de brume », session `cb57c2c4-b1d2-4129-a806-44934b247289`. Français, fantastique médiéval, un humain et un compagnon IA ; Mira Morrow, rôdeur, Discrétion 5. Forge de Ferbois, PNJ Aster Quill et Marshal Thorn, compagnon Sable. Initiatives IA laissées en pause. Utilise une copie ou une nouvelle campagne pour les essais qui la modifieraient ; n’écrase pas son historique.

### A. Déplacement et conséquences réelles

Aster proposait de guider le joueur vers les chênes noirs à l’est du village. « Je quitte la forge et suis Aster sur le sentier vers les chênes noirs à l’est du village » échouait deux fois. Cause reproduite : les mutations groupées acceptaient un compagnon IA mais rejetaient le PNJ guide. Une seconde réponse ajoutait ensuite « The attempt changes the scene in a bounded but concrete way » malgré l’absence de déplacement.

Rejouer après déploiement, puis vérifier lieux du joueur, d’Aster et de Sable, interlocuteurs accessibles, événement canonique, mémoire et reprise après sauvegarde. Un compagnon laissé à la forge doit y rester. Un autre humain n’est jamais déplacé par cette commande. Une erreur technique ne doit ni inventer une conséquence, ni consommer silencieusement une action, ni déclencher une réponse IA fondée sur un événement inexistant. Vérifier ces derniers points : la correction déjà intégrée ne constitue pas leur preuve exhaustive.

### B. Fiches et scénario

Après génération de la forge, changer Guerrier en Rôdeur faisait revenir une vieille amorce d’objet et de « Pont des serments », ensuite réemployée par les biographies IA. Le catalogue et les modèles individuels ont été corrigés. Vérifier une nouvelle génération, les changements de métier, les biographies proposées, la confirmation du joueur et la reprise. Ne pas écraser un texte écrit par le joueur.

Les PJ, compagnons, PNJ et adversaires doivent avoir des mécanismes cohérents avec le monde : attributs, compétences, capacités, ressources, équipement. Une fiche de science-fiction ne doit pas recopier automatiquement celle d’un mage fantastique. Les compétences doivent modifier les résolutions et les informations accessibles, pas seulement la présentation.

### C. Configuration et interface

Vérifier la saisie d’une clé, sa sauvegarde, sa réutilisation après rechargement, le changement de modèle après échec, les listes filtrées, les embeddings partageant la connexion du MJ et les exceptions de clé explicites. Les erreurs restent dans le formulaire, sans bloquer l’entrée d’une autre clé. Une réponse tardive d’un ancien test ne valide ni n’invalide le nouveau choix.

Vérifier qu’aucun vote n’est imposé lorsque désactivé, que les confirmations joueurs se mettent à jour, que le compteur suit les étapes et que « Sauvegardes · hôte » ouvre le bon écran après lancement. Tester les autorisations de sauvegarde côté serveur, pas seulement le lien.

### D. Table et joueurs

Le texte libre est le parcours normal. Aucun menu d’action obligatoire en scène libre. En combat, rendre la transition de mode et les contraintes explicites. Les jets humains demandés attendent un clic distinct et visible ; annoncer raison, formule et modificateurs. Ne pas lancer à la place de l’humain. Les lancers libres décoratifs ne doivent pas être présentés comme une résolution mécanique.

Tester clarification, sélection d’une cible, abandon de jet et « Tour fini », messages pendant une réponse IA, conflits de révision, deux onglets du même siège et deux sièges humains différents. Pas de duplication ni de perte de brouillon. Les compagnons doivent prendre des initiatives utiles, laisser le temps de lire/écrire et respecter leur présence, leurs objectifs et leurs connaissances.

### E. Connaissances privées et narration — chantiers encore ouverts

Une question privée sur l’itinéraire connu d’une éclaireuse renvoyait sa biographie et l’ouverture, sans répondre. Suivre le chemin réel de retrieval, filtrage et réponse. Répondre à la question à partir du savoir autorisé ; expliciter ce qui manque au lieu de déverser le contexte. Vérifier l’isolation entre deux humains, les différences de compétence et la stabilité des réponses aux reformulations. Un partage explicite rend l’information publique ; une question privée ne divulgue ni les secrets du MJ ni les informations d’un autre personnage, et ne doit pas exécuter une action physique en secret.

Les noms récurrents, fins de réponse à choix multiples, anglais résiduel et situations initiales trop semblables restent à traiter. Préserver les choix d’ouverture calme, sociale, mission ou exploration. Éviter les relances automatiques de pression. Une réussite donne son bénéfice ; un échec laisse une suite praticable avec un coût cohérent. Respecter les blessures, possessions, relations et décisions effectivement établies. Ne pas faire agir ou ressentir le personnage humain à sa place.

## 4. Méthode de correction et de recette

Pour chaque défaut : noter la reproduction et l’état avant, diagnostiquer la cause, corriger au bon niveau, ajouter une régression utile si le comportement le justifie, puis rejouer le cas par le parcours utilisateur. Ne pas masquer une erreur, assouplir les contrôles d’autorité ou modifier les attentes des tests simplement pour obtenir du vert.

Utiliser `talevyr_console.py` et les API publiques autorisées pour les parcours de jeu. Ne pas écrire directement dans SQLite ou appeler une fonction interne pour fabriquer une réussite de recette. Les tests unitaires peuvent évidemment utiliser des fixtures et des réponses simulées, à distinguer des essais réels.

Exécuter les suites concernées puis `python qa/run_lot13_checks.py` sur la version candidate avec pytest, les dépendances JDR et jsdom 26 disponibles. Le lanceur isole les suites Python à cause de fixtures historiques globales. Employer des données temporaires séparées. Toute exclusion doit être justifiée, jamais dissimulée.

Effectuer une vraie recette avec fournisseur réel : viser au moins deux nouvelles campagnes de genres différents, ouvertures différentes et une vingtaine d’interventions humaines par campagne, avec compagnon et PNJ. Ajouter une troisième ouverture si le budget le permet. Adapter le volume au crédit réellement disponible. Couvrir refus d’une mission, détour, déplacement, conversation utile, action avec jet, retrait d’une tentative, objet transféré, savoir privé, partage, sauvegarde et reprise. Vérifier l’état persistant, pas uniquement le texte. Ne pas truquer les dés de la partie réelle pour obtenir les résultats voulus. L'agent peut jouer explicitement le siège humain de recette et déclencher son jet par l'interface ou la console ; cela ne doit pas activer de lancer automatique pour les vrais joueurs.

Inspecter visuellement l’interface avec un navigateur de test si disponible : formulaire simple, préparation, fiche, table, défilement, saisie, panneau de dés, erreurs et sauvegardes. Tester bureau et petite largeur. Les tests DOM seuls ne prouvent pas la lisibilité ou la qualité du son ; signaler les dimensions non vérifiées. Si le navigateur de test manque, poursuivre les corrections et les tests HTTP sans déclarer la vérification visuelle accomplie.

Évaluer à chaque partie : contexte compréhensible, liberté d’action, effet concret des choix, différenciation des personnages, pertinence des PNJ, variété des ouvertures, rythme, répétitions et lisibilité. Conserver quelques exemples courts et leurs conséquences observées. Une petite série ne permet pas de garantir l’originalité de toutes les parties ou zéro bug.

## 5. Intégration, déploiement et coordination

Après les vérifications nécessaires, pousser les changements, vérifier le `main` distant et intégrer sans perdre de travail concurrent. Ne pas déclarer livré un correctif resté uniquement dans un worktree. Déployer le SHA réellement testé, ou retester les changements d’intégration avant déploiement. Redémarrer seulement Talevyr, vérifier ses journaux et son état, puis rejouer un parcours court sur la version effectivement servie. En cas de régression, revenir à la dernière version fonctionnelle et conserver le diagnostic ; ne pas répéter indéfiniment le même redémarrage.

La coordination avec l’assistant ChatGPT passe par le dépôt. Il peut lire les commits, PR et rapports, mais ne peut pas piloter ta session Codex en direct. Ne suppose pas qu’il surveille GitHub en permanence.

Créer ou mettre à jour `docs/coordination/VPS_STATUS.md` avec :

- date, cible et mécanisme de lancement vérifiés ;
- SHA de départ, SHA testé, SHA intégré et SHA réellement déployé ;
- emplacement de sauvegarde et possibilité de retour, sans secret ;
- défauts reproduits, corrections et résultats avant/après ;
- tests exécutés, échecs restants et exemples de parties réelles ;
- coût observé ou estimé et limites de mesure ;
- état final du service, blocages exacts, prochaine action concrète.

Publier des traces techniques expurgées et les captures utiles dans `qa/artifacts/vps/` lorsque pertinent. Ne jamais publier de clé, jeton, code gérant/joueur, fichier d’identifiants ou sauvegarde contenant des secrets. Les rapports doivent indiquer les limites réelles, pas un verdict artificiellement vert. Garder les comptes rendus et les modifications propres à la mission ; ne pas créer de multitude de branches.

À la fin, donner à Quentin un message court avec le SHA déployé, l’état du service, les tests réels effectués, les limites encore ouvertes et le lien du compte rendu. Si tu es bloqué, nommer l’obstacle précis et la seule intervention nécessaire. Commence maintenant par l’état du dépôt et du processus réellement en service.
