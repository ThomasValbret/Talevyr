# Lot 13 — console et serveurs dédiés

Livraison du 4 novembre 2026. Application complète fondée sur le lot 12, avec deux ajouts : une console distante et un dossier d’exploitation pour serveurs Linux dédiés. Les règles et la génération du jeu restent celles du lot 12.

## Organisation retenue

- Un hôte dédié à la recette, pour les essais et les nouvelles versions.
- Un autre hôte dédié aux parties à conserver, avec ses propres mots de passe, clés, volumes et sauvegardes.
- Aucun partage de base entre ces hôtes ni avec les autres projets.

Le dossier `deploy/server` contient Dockerfile, Compose, passerelle HTTPS Caddy, accès privé, contrôle de santé, démarrage automatique, sauvegarde/restauration et scripts de mise à jour/retour à l’image précédente. Les versions des bibliothèques Python de l’image sont figées sur celles de l’environnement de vérification. Les images de base Python et Caddy utilisent encore des balises ; leur empreinte exacte devra être conservée lors de la recette du premier déploiement.

**Cette configuration est réservée aux opérateurs et testeurs de confiance.** Elle ne transforme pas l’ébauche de comptes locale en service public avec isolation complète entre abonnés. L’accès privé HTTPS protège l’ensemble du site ; l’ajout de clés reste réservé à l’hôte par un tunnel SSH local. Vitrine, actualités, coffre de clés par compte et paiement ne sont pas ajoutés dans ce lot.

Les adresses des serveurs, domaines et accès de déploiement ne sont pas encore fournis : aucun serveur n’a été provisionné ni modifié. Consulter [le guide serveur](deploy/server/README.md) pour le premier déploiement et la procédure de mise à jour.

## Console

Depuis ce dossier, avec Python 3.11 ou supérieur :

```bash
python3 talevyr_console.py --server https://recette.example.com --session IDENTIFIANT_PARTIE --gate-user operator --name Quentin
```

Les mots de passe sont demandés sans affichage. Remplacer le domaine et l’identifiant par ceux du déploiement réel. La partie doit déjà être préparée. La console rejoint un personnage et passe par l’API de la table ; elle n’ouvre pas directement la base de données.

Écrire une phrase pour parler ou agir ; utiliser `/fiche`, `/sac`, `/savoirs`, `/question`, `/des`, `/fin`, `/suivre`, `/pause`, `/ia` ou `/sauver`. Le jet n’est envoyé que sur `/des`. Les commandes détaillées et le mode JSON/script sont dans [le guide console](docs/console_lot13.md).

Cette première console utilise les commandes HTTP et les flux SSE existants. Elle n’ajoute pas un nouveau protocole WebSocket. En écoute, elle reçoit les changements de table ; elle ne pilote pas les IA en arrière-plan. `/ia` demande une étape au serveur, qui conserve ses règles de pause et de rythme.

## Validation et limites

**465 tests réussis : 389 Python et 76 JavaScript, sur 40 suites sélectionnées**, dont 23 nouveaux tests Python. Les résultats exacts sont dans `qa/artifacts/lot13/results.json`. Les nouveaux tests couvrent un vrai serveur HTTP, deux personnages, accès interdit à un autre personnage, jet manuel, sauvegarde réservée à l’hôte, sortie JSON, flux SSE, conflits et coupures, restauration SQLite et contrôle des archives. Le pilotage des commandes Docker est testé avec un exécutable contrôlé, pas avec de vrais conteneurs. Le manifeste `TALEVYR_UI_LOT13_MANIFEST.json` contient les empreintes des fichiers livrés.

**Docker n’est pas disponible dans l’environnement de vérification : construction des images, émission du certificat HTTPS et déploiement sur hôte dédié restent à réaliser.** Aucune nouvelle partie avec modèle réel ni recette visuelle n’a été faite ici. Les limites narratives et mécaniques du lot 12 restent valables.

Pour un usage local, le lanceur précédent est conservé :

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Ne pas utiliser sudo pour le lanceur local. Aucune clé ni sauvegarde personnelle n’est incluse dans l’archive.
