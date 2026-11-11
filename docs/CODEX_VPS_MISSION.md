# Mission Codex sur le VPS — Talevyr

Date : 11 novembre 2026. Mandat de Quentin : corriger, lancer, jouer, observer, corriger et relancer, sans lui faire réinstaller le jeu à chaque itération. Tu exécutes cette mission directement sur le serveur, avec l’authentification Codex du compte déjà connecté.

## Résultat attendu et autonomie

Rendre Talevyr effectivement jouable sur le VPS, puis laisser la version corrigée en service. Termine les corrections autorisées, leurs tests, leur intégration Git et leur déploiement ; ne t’arrête pas à un audit ou à une PR qui attendrait une permission déjà donnée. Un serveur HTTP qui répond ou une suite de tests verte ne prouvent pas une partie satisfaisante.

Tu peux inspecter et modifier Talevyr, créer des campagnes de recette, installer les seules dépendances de développement nécessaires dans un environnement isolé, sauvegarder, déployer et redémarrer l’application. Préserve les parties existantes, les secrets et les modifications locales. Ne redémarre pas tout le VPS, ne touche pas aux autres applications, aux comptes, au pare-feu ou à l’exposition réseau. Ne supprime pas les données pour faire passer un test. Demande une décision seulement si un obstacle exige une action irréversible, des moyens supplémentaires ou un changement de périmètre ; poursuis les autres travaux indépendants.

Respecte les instructions locales applicables. Ne contourne pas les contrôles d’accès ou d’approbation de ton environnement.

## Références vérifiées, à confronter à l’état présent

- Dépôt : https://github.com/ThomasValbret/Talevyr
- VPS attendu : `srv2084640.hstgr.cloud`, identifiant Hostinger `2084640`, adresse précédemment observée `187.126.8.38`.
- Répertoire observé : `/opt/Talevyr`. Vérifie la machine et le vrai répertoire du processus avant toute modification.
- Correctifs déjà intégrés sur `main` par la PR https://github.com/ThomasValbret/Talevyr/pull/1 : commit `29c210417805ba116367290249f763d4c2254afa`.
- Validation antérieure : 41 suites, 407 tests Python et 79 tests JavaScript réussis localement. Ce n’est PAS une validation du déploiement VPS ou des nouvelles réponses de vrais modèles.
- L’assistant de cette conversation n’a exécuté aucune commande sur le VPS et n’a pas confirmé l’installation du commit ci-dessus. Ne déduis pas du contenu GitHub ce qui tourne réellement.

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

Effectuer une vraie recette avec fournisseur réel : viser au moins deux nouvelles campagnes de genres différents, ouvertures différentes et une vingtaine d’interventions humaines par campagne, avec compagnon et PNJ. Ajouter une troisième ouverture si le budget le permet. Adapter le volume au crédit réellement disponible. Couvrir refus d’une mission, détour, déplacement, conversation utile, action avec jet, retrait d’une tentative, objet transféré, savoir privé, partage, sauvegarde et reprise. Vérifier l’état persistant, pas uniquement le texte. Ne pas truquer les dés de la partie réelle pour obtenir les résultats voulus.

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
