# Talevyr — lot 6 complet

Cette archive contient toute l’application, construite sur le lot 5 et le socle Graphwrite-RPG v297. Aucun patch n’est à appliquer. La livraison est datée du 1er novembre 2026.

## Lancement sur Linux / Chromebook

1. Arrêtez le serveur de l’ancien dossier.
2. Décompressez cette archive dans un nouveau dossier. Ne recopiez pas son ancienne base de données.
3. Dans `Talevyr-UI-Lot6`, lancez **sans sudo** :

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Dans le gestionnaire du navigateur, utilisez **Installer / préparer**, puis **Lancer**. Si le navigateur ne s’ouvre pas, utilisez l’adresse indiquée dans le terminal. Le jeu est normalement accessible sur `http://127.0.0.1:8000/play`.

Python 3.11 ou supérieur et une connexion pour installer les dépendances sont nécessaires. Ce paquet contient les sources complètes ; il ne contient pas Python ni les modèles Ollama. Aucun nouveau paquet de production n’est requis pour le lot 6. Le lanceur Windows `.bat` est conservé. L’utilisation du gestionnaire navigateur évite le problème Tkinter rencontré sous Chromebook.

## Première partie

1. Choisissez explicitement **Français** ou **English**, puis le **début de partie** : classique varié, rencontre, mission, arrivée, enquête, crise ou ouverture prévue par le scénario.
2. Configurez l’IA principale et testez-la. OpenAI fonctionne sans Ollama. Une clé enregistrée peut alimenter le MJ, les rôles spécialisés et les embeddings.
3. La mémoire sémantique est activée par défaut. Sur OpenAI, le modèle proposé est `text-embedding-3-small`. Le test de mémoire est conseillé, mais ne bloque plus le lancement : la recherche textuelle prend le relais en cas de problème. Pour un serveur local, choisissez un modèle d’embeddings réellement installé.
4. Préparez le monde, le scénario et les fiches comme dans le lot 5, puis rejoignez votre propre siège joueur et confirmez la fiche.
5. Sur la table, en scène libre, chacun peut intervenir. **Tour fini · laisser la main** invite à poursuivre sans attendre que chaque humain joue une action. Les scènes structurées conservent leurs contraintes et leurs jets.
6. Les personnages IA peuvent intervenir après une pause. La saisie suspend les départs suivants. La case des initiatives permet de mettre l’automatisation en pause pour toute la table. Elle ne peut pas annuler un appel déjà commencé.
7. Ouvrez **Connaissances** pour poser une question privée sur ce que sait votre personnage, même pendant le tour d’un autre joueur. **Dire cela au groupe** partage explicitement une réponse avec les personnages à portée selon les positions connues du moteur.

Les questions de connaissance ne sont pas un deuxième canal d’actions : pour fouiller, se déplacer, voler, lancer un sort ou dissimuler un geste, utilisez le récit et les règles. Le lot 6 ne prétend pas gérer intégralement les actions secrètes entre des groupes séparés dans plusieurs pièces.

La base SQLite est créée automatiquement au chargement du module `db`, appelé par l’application. Elle conserve les sessions, les commandes, les documents mémoire et leurs vecteurs. Les sauvegardes de partie conservent également le registre de connaissances et les réglages de rythme.

- [Changements, limites et architecture](TALEVYR_UI_LOT6.md)
- [Audit du MJ et des rôles déjà présents dans le lot 5](docs/lot5_audit_mj_et_roles_ia.md)
- [Règles des fiches](docs/lot5_character_templates.md)
- Résultats reproductibles : `qa/artifacts/lot6/results.json` et `python3 qa/run_lot6_checks.py` dans un environnement de développement équipé de pytest et jsdom.
