# Portail bêta publié — 16 novembre 2026

URL : https://talevyr.intelmusic.tech. Version applicative figée et servie : `6636788bc567df5bce67db436a20ab1ec6a5e291`, archive `/opt/talevyr-beta-releases/6636788bc567df5bce67db436a20ab1ec6a5e291`. Base `634a77960a158e1c36cea33201bc7183257dedf9`. Les commits suivants peuvent porter uniquement recettes, sauvegarde et compte rendu : ce SHA applicatif reste distinct du main documentaire.

## Accès de Quentin

Compte réservé avant exposition, UUID `8e945000-0f78-4e20-907b-ee1ae3d36a0c`, superadministration liée à cet identifiant interne. **Activation à effectuer : aucun mot de passe définitif choisi par Codex.** Depuis un shell SSH administrateur privé :

```sh
sudo cat /var/lib/talevyr-beta/quentin-activation
```

Lire le code uniquement dans ce canal privé, puis ouvrir l’URL, déplier « Activer mon compte ou récupérer mon accès », sélectionner Activation, saisir le code dans le formulaire et choisir son mot de passe. Ne pas mettre ce code dans une URL, un ticket ou un compte rendu. Fichier root:root0600, activation à usage unique expirant après sept jours. Une copie issue d’une première transaction avortée reste conservée séparément et n’est pas un accès valide. Aucun ancien accès n’a été tourné.

Après connexion : Administration des comptes → valider/suspendre les demandes, préparer un compte sans mot de passe, émettre/révoquer une invitation globale. Gestionnaire inclut l’identité joueur, mais ne donne aucune appartenance implicite aux autres espaces. Le propriétaire peut demander son espace durable depuis l’accueil. Quatre espaces propriétaires maximum pour cette première capacité; deux sont actuellement des fixtures synthétiques, donc deux places restent disponibles. Les comptes `qa13_*` sont des comptes de recette, pas des personnes indépendantes.

Récupération bêta : Quentin émet un code privé depuis l’administration. Pour la récupération du propriétaire lui-même, l’administrateur du VPS utilise la CLI protégée, depuis la release figée, avec une destination privée **nouvelle** :

```sh
cd /opt/talevyr-beta-releases/6636788bc567df5bce67db436a20ab1ec6a5e291
sudo /opt/talevyr-beta-env/bin/python -m beta.admin_cli recovery quentin /var/lib/talevyr-beta/quentin-recovery-next
```

Le destinataire choisit son mot de passe; la commande n’imprime pas le code. Nouvelle récupération révoque les anciennes récupérations et les sessions; elle ne valide pas un compte en attente. Les inscriptions publiques arrivent en attente. Une invitation de partie ne remplace jamais la validation globale. Pas de récupération automatique par courriel dans cette bêta.

## Autorité réellement exposée

| Sujet | Organisation | Jouer | Secrets MJ / audit | Coûts |
|---|---|---|---|---|
| Visiteur / compte en attente | refus | refus | refus | refus |
| Joueur validé sans appartenance | refus | refus | refus | refus |
| Membre joueur + participant | refus | son acteur | refus | si partage actuel activé |
| Gestionnaire / coorganisateur | ses paramètres et membres | seulement si participant | refus par défaut | ses parties autorisées |
| MJ humain distinct | selon appartenance distincte | projection de son acteur | audit de la partie explicitement habilitée | selon droit indépendant |
| Quentin superadministrateur | administration identifiée | même projection joueur | audit identifié par partie | aucune clé ni financement implicite |

Les pages, proxys, détails, exports et flux vérifient le serveur. Capacités natives B restent côté serveur, jamais dans le navigateur. La passerelle refuse tout chemin non exposé, tout autre acteur/siège/session et les capacités apportées par le client. Les routes historiques bootstrap/admin/délégation/authorize-manager ne sont pas montées sur le portail. Sur la recette historique, les mutations propriétaire sont désormais refusées par Caddy; son script de publication conserve son préflight local et sa configuration versionnée comprend cette protection.

Configuration propriétaire absente, invalide ou illisible :503 dès l’entrée, sans parcours public de première appropriation. Les tests isolés exercent ces trois cas; un vrai processus UID10001 a également refusé le fichier propriétaire root-owned mode000 (503), puis accepté le même fichier lisible (200), sans bootstrap public (404). Recette maintenue `qa/beta_owner_gate.py`. Un délégué ancien ne peut plus changer le mot de passe propriétaire ni créer un autre délégué, y compris par les handlers directs. Régie et interface de jeu restent distinctes : aucun chat de pilotage nouveau. L’habilitation MJ distincte donne une API d’audit de partie, pas un audit global. Le budget global d’espace n’est pas livré à cet audit.

## Jeu, persistance et collecte

Le portail relie compte → appartenance → partie UUID → participation → siège/acteur → capacité B privée. Une partie est réservée durablement avant la préparation; un envoi rejoué ou une réponse perdue retrouve la même création canonique. Les choix initiaux sont conservés pour cette reprise.

Deux espaces Docker réels, quatre parties synthétiques. Les moteurs sont non privilégiés UID10001, sans réseau ni port publié, rootfs en lecture seule, capabilities supprimées, mémoire768MiB/CPU1/pids128, données et socket Unix propres. Le contrôleur root borné est le seul composant ayant Docker; ni moteur ni portail ne reçoit son socket. Un gestionnaire A a joué dans B, sans contrôle d’organisation B. Un changement d’espace recharge explicitement le contexte; une réponse d’espace retardée n’écrase pas le contexte sélectionné.

Une contribution libre de repos a été jouée depuis le navigateur, enregistrée et retrouvée après sauvegarde et remplacement réel du conteneur. Rejeu du même identifiant deux fois sur la version finale : une seule ligne de commande, histoire et révision inchangées. Biographie confirmée conservée exactement. `view.locations` conserve position inconnue, scène Val des pèlerins et absence de passage : aucune position inventée.

Les comptes, sessions, appartenances, habilitations MJ et autorisations de partage vivent dans le contrôle d’accès, hors sauvegardes de fiction. Révoquer puis restaurer une fiction ne rend pas le droit. Le lignage des sessions natives d’une même partie est conservé pour lire ses dépenses durables sans les recopier. La source native d’une autre partie ne peut pas être ajoutée par une query publique.

La collecte des parties est annoncée avant inscription/participation. Les captures natives existantes reçoivent compte/espace/partie de la passerelle authentifiée. Mot de passe, session, CSRF, invitation, code gestionnaire, capacité et autres secrets techniques sont expurgés avant diagnostic; contrôle sur les valeurs privées réelles de la recette. Les événements du contrôle d’accès enregistrent seulement des métadonnées autorisées. Aucun atelier personnel exposé : aucune case d’exclusion fictivement fonctionnelle. Le fichier de création utilisé pour la preuve Docker est une fixture de conservation du volume, pas un atelier livré.

## Fournisseurs et limites

Nouveaux espaces : **aucun financeur, aucune clé importée, aucune inférence réelle**. Préparation procédurale locale et mode MJ humain existants; IA/BYOK suspendus. Les deux espaces synthétiques sont identifiés; leur double se situe à la frontière fournisseur. La fixture de coûts contient une seule ligne simulée de0,001USD, modèle et fournisseur explicitement simulation, sans transport. Ce n’est ni une dépense supplémentaire ni une facture.

Les quinze tentatives historiques du prompt11 restent15, estimation0,007748375USD et réservation incertaine0,00167USD inchangées, hors nouveaux espaces. Aucun budget n’a été remis à zéro ou partagé implicitement. La régie n’accorde pas de financement. BYOK complet, atelier enrichi, paiements, fine-tuning et lobby avancé ne sont pas livrés.

La concurrence de contributions peut encore répondre409; pas d’ordonnanceur ou de tour universel nouveau. Les anciens outils IA du moteur nécessitent un financement et ne constituent pas une connexion réelle autorisée ici. Après restauration dans un autre onglet, revenir au portail pour recharger le nouveau contexte natif. Les écrans connexion/accueil/compte/changement d’espace/reprise et les coûts ont été observés avec Chromium automatisé sur VPS,1440 et390px; ce n’est pas un avis de joueurs humains ni une matrice de navigateurs. DNS/TLS publics ont été utilisés sans Host forcé; l’outil extérieur n’a pas pu ouvrir le domaine. Ne pas présenter ceci comme une observation depuis un navigateur extérieur.

Production historique `talevyr.service`, PID235259, a01c4d9, conserve son service et ses données. Recette historique et site racine toujours accessibles. Pour l’incident ancien, les preuves conservées n’établissent ni intrusion ni absence d’intrusion. Une rotation générale exige une décision distincte.

## Preuves et commandes

Voir `qa/artifacts/vps/prompt13/result.json`, les JSON de navigateur/API/rejeu, logs et captures synthétiques relues. Les données, vrais secrets et journaux bruts initiaux restent dans `/var/lib/talevyr-beta/qa`, hors Git. Les scénarios `qa/beta_*` reprennent ces fixtures protégées; ils ne créent pas d’appels réels. Ne pas lancer la recette payante du prompt11.

```sh
/opt/talevyr-beta-env/bin/python -m pytest -q tests/test_beta_accounts.py
/opt/talevyr-beta-env/bin/python -m pytest -q tests/test_prompt11_regie.py tests/test_prompt11_costs.py
node --test qa/test_lot_f_locations.cjs
node qa/beta_browser.cjs after
node qa/beta_portal_checks.cjs
node qa/beta_costs_browser.cjs
/opt/talevyr-beta-env/bin/python qa/beta_replay_check.py
```

Exécuter les groupes Python dans des processus séparés : l’ancien DB_PATH est importé globalement. A/B et D utilisent leurs répertoires neufs isolés avant import; preuves finales1A+5B,8comptes,14régie+6coûts,4testsJSF et recette D à trois processus. L’initialisation admin du fixture B emploie l’administration locale légitime, sans affaiblir une assertion d’autorité. La preuve backend348f0bb est réutilisée : les changements suivants portent sur le DOM/CSS des coûts puis une condition de récupération des comptes préparés (testée avant/après, huit régressions comptes). Rejeu de jeu, provenance, navigateur et quatre vues sont également contrôlés sur6636788.

Prochaine unité : délégation des financements par partie. Aucun besoin découvert d’inverser cet ordre; Quentin doit d’abord activer son accès et choisir qui valider.
