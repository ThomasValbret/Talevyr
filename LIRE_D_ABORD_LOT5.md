# Talevyr — lot 5 complet

Livraison du 1er novembre 2026, construite à partir du lot 4 sur le socle v297. Cette archive contient l’application complète. Aucun correctif à appliquer sur une ancienne installation.

## Démarrage sur Linux / Chromebook

1. Arrêtez l’ancien serveur pour libérer son port.
2. Décompressez l’archive dans un **nouveau dossier**. Ne recopiez pas l’ancienne base de données ni les anciennes sauvegardes.
3. Ouvrez un terminal dans `Talevyr-UI-Lot5` et lancez, **sans sudo** :

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Ce gestionnaire s’ouvre dans le navigateur et évite la dépendance à l’affichage Tkinter qui bloquait sur votre machine. Utilisez **Installer / préparer** pour préparer le nouvel environnement, puis **Lancer** pour lancer le jeu. Si le navigateur ne s’ouvre pas automatiquement, ouvrez l’adresse locale indiquée dans le terminal. Le serveur de jeu utilise normalement `http://127.0.0.1:8000/play`.

Python 3.11 ou supérieur est nécessaire. La première installation télécharge les dépendances Python ; ce n’est pas un paquet autonome hors connexion. Le parcours JDR utilise `requirements-jdr.txt` et ne nécessite pas la compilation de l’éditeur React. Aucun nouveau paquet de production n’a été ajouté pour ce lot.

Sous Windows, le lanceur `GraphwriteRPGLauncher.bat` est également conservé. Les anciens documents de livraison, rangés dans `docs/historique/`, décrivent des versions antérieures : leur procédure de mise à jour ne s’applique pas à cette archive.

## Première partie

1. Choisissez votre fournisseur, renseignez sa clé si nécessaire, chargez les modèles et vérifiez la connexion. Ollama n’est pas obligatoire. Les réglages des connexions et des embeddings du lot 3 sont conservés dans le code.
2. Choisissez le monde, le scénario, les règles, le nombre de joueurs humains et de PJ IA.
3. Dans les paramètres de personnages, choisissez le niveau initial (1 à 10), la répartition **par points**, **au hasard** ou **fixée par le métier**. La liste de métiers autorisés est facultative.
4. Cochez **Personnages imposés** si vous souhaitez une distribution préparée. Un scénario qui exige des personnages précis réclame cette option. La case n’annonce pas l’importance narrative des personnages.
5. Créez la partie, puis ouvrez le lien joueur. Chaque joueur choisit une fiche libre, relit ses valeurs et sa biographie, applique ses changements puis confirme qu’il est prêt. L’hôte qui joue aussi doit prendre un siège joueur.
6. Ouvrez la table lorsque les conditions de préparation et de présence sont satisfaites. Les valeurs de la fiche servent aux jets. Les capacités se préparent depuis la fiche et dépensent une réserve ; elles renforcent le prochain jet de la compétence correspondante.

Une modification de la fiche retire la confirmation du joueur. Les brouillons restent présents pendant les actualisations. Une fiche imposée se consulte et se confirme, mais ne se réécrit pas côté joueur.

## Contenu du lot

- [Fonctionnalités et vérifications](TALEVYR_UI_LOT5.md).
- [Audit du MJ, de la préparation et des rôles IA, avec diagramme](docs/lot5_audit_mj_et_roles_ia.md).
- [Modèles de fiches et contraintes de scénario](docs/lot5_character_templates.md).
- `examples/lot5_station_imposee.json` : requête de création complète, sans clé, pour une station spatiale avec deux personnages imposés.
- `qa/artifacts/lot5/results.json` et journaux associés : résultats des vérifications.

Les sauvegardes produites par le lot 5 conservent les fiches, leur répartition, les réserves et les règles personnalisées. Les anciennes fiches chiffrées ne sont pas importables telles quelles. Les personnages exportés par ce lot sont réutilisables dans un monde et une famille de règles compatibles, sous réserve des contraintes du nouveau scénario.

La livraison est validée par des tests locaux avec fournisseurs simulés. Une campagne longue avec votre fournisseur réel et le rendu sur votre Chromebook restent à éprouver.
