# Serveurs Talevyr dédiés — accès privé

Configuration pour deux **hôtes Linux indépendants**, l’un de recette et l’autre destiné aux parties réelles. Répéter l’installation avec un domaine, un nom d’instance et un mot de passe différents. Les volumes ne se partagent pas entre les hôtes.

Le service tourne en permanence et redémarre avec Docker, sauf arrêt explicite. Un seul processus applicatif est lancé : certains registres de sessions restent en mémoire et ne permettent pas encore de multiplier les workers. SQLite et les fichiers annexes sont persistants.

## Avant le premier lancement

Prérequis : Docker Engine avec plugin Compose v2 récent (`up --wait`), Python 3, domaine pointant vers l’hôte, accès SSH et ports HTTPS/HTTP disponibles pour Caddy. Aucun provisionnement ni achat de serveur n’est effectué par ce dossier. Le port applicatif 8000 doit être libre et reste lié à 127.0.0.1.

La configuration utilise le réseau hôte Linux pour conserver les contrôles localhost de l’application et permettre l’administration par tunnel SSH. Elle n’est pas destinée à Docker Desktop. L’application tourne sous UID 10001, avec code en lecture seule, écritures dans les volumes déclarés et exécution de code arbitraire désactivée. L’image sert le jeu ; elle n’inclut pas les dépendances optionnelles de l’éditeur généraliste GraphWrite.

Le service lancé par cette configuration utilise explicitement `TALEVYR_SERVER_PROFILE=rpg`. Dans ce profil, seuls les parcours de jeu sont montés ; les routes GraphWrite de projets, sessions, compilation, artefacts et WebSocket de synchronisation ne le sont pas. Le profil `workbench` est réservé à l’éditeur GraphWrite lancé séparément (`--surface-mode editor` ou `TALEVYR_SERVER_PROFILE=workbench`). Le choix est fixé au démarrage du serveur ; une valeur inconnue fait échouer le démarrage et aucune requête cliente ne peut changer de profil.

1. Placer l’application complète dans un chemin stable, par exemple `/srv/talevyr`, sur l’hôte de recette.
2. Depuis `deploy/server`, copier `env.example` vers `.env`, puis protéger ce fichier :

```bash
cp env.example .env
chmod 600 .env
docker run --rm -it caddy:2 caddy hash-password
```

3. Renseigner le vrai domaine, un nom d’instance unique, le nom d’accès et le hash obtenu. Conserver les apostrophes autour du hash bcrypt : ses `$` doivent rester littéraux. Le mot de passe en clair ne figure pas dans `.env`. N’y ajouter aucune clé de fournisseur IA.
4. Lancer depuis ce même dossier :

```bash
bash manage.sh up
bash manage.sh status
```

Caddy protège toutes les pages par mot de passe et gère HTTPS pour le domaine configuré. Le contrôle de santé vérifie que l’application répond et peut lire SQLite. La première installation télécharge les dépendances et construit l’image.

**Accès réservé à des opérateurs/testeurs de confiance.** Le mot de passe de passerelle n’est pas un système d’abonnement ou une isolation multi-utilisateur. Les routes historiques d’administration et d’édition restent dans l’application derrière cette protection. Ne pas distribuer cet accès comme une offre publique.

## Clés et préparation de partie

L’API de réglage des fournisseurs reste volontairement locale. Depuis votre ordinateur, ouvrir un tunnel :

```bash
ssh -N -L 8765:127.0.0.1:8000 utilisateur@serveur-recette
```

Ouvrir `http://localhost:8765/play` pour configurer les connexions et préparer une campagne. Les clés restent dans le volume de données du serveur. Les références à une clé enregistrée sont encore soumises aux contrôles locaux ; effectuer la préparation et le dépannage provider par ce tunnel. La table préparée est ensuite accessible par le domaine HTTPS et la console.

Fermer le tunnel n’arrête pas le serveur. Une instance hébergée ne donne pas automatiquement accès à un assistant : le dépôt et le mécanisme de déploiement doivent lui être accessibles par ses outils autorisés. Ne pas mettre une clé SSH privée ou une clé de fournisseur dans le chat ou le dépôt.

## Mise à jour depuis le code versionné

Conserver le même dossier et son fichier `.env` pendant les mises à jour. Le code peut ensuite être géré par un dépôt dédié et une tâche de déploiement SSH ; aucun dépôt distant ni secret CI n’est créé par cette archive. Les volumes sont nommés à partir de `TALEVYR_INSTANCE`, qui doit rester stable.

Après avoir placé le code de la nouvelle version dans le dossier stable, lancer :

```bash
bash manage.sh deploy VERSION_UNIQUE
```

Le script construit d’abord une nouvelle image, refuse d’écraser un tag déjà existant, sauvegarde les données après arrêt de l’application, puis lance la nouvelle version et attend sa santé. En cas d’échec du lancement, il tente de revenir à l’image précédente par son empreinte. Les fichiers `.current-image` et `.last-good-image` conservent cette sélection ; les préserver avec `.env` lors d’un changement de code.

Pour demander le retour à l’image précédente :

```bash
bash manage.sh rollback
```

Le retour à une image **ne restaure pas la base**. Une future migration de schéma incompatible exige une stratégie de migration et, si nécessaire, une restauration de données. Ce lot ne change pas le schéma du jeu. Ne pas exécuter deux mises à jour ou restaurations simultanément sur le même hôte.

## Sauvegardes et restauration

```bash
bash manage.sh backup
```

Cette commande suspend l’application, archive les données SQLite, les clés et paramètres de l’hôte, les contenus personnalisés et le registre d’artefacts, vérifie toutes les empreintes, puis relance l’application si elle tournait. Les sauvegardes sont privées (mode 600) dans `backups/`. Elles contiennent des secrets : leur copie hors serveur doit être protégée et chiffrée. Aucune planification ni suppression automatique de sauvegardes n’est activée.

Le fichier `.env`, le code et les certificats Caddy ne sont pas dans cette archive de données. Conserver `.env` séparément de façon protégée ; le code provient du dépôt/version livrée, et Caddy peut renouveler ses certificats. Conserver aussi une copie hors de l’hôte : une sauvegarde uniquement sur le même disque ne couvre pas sa perte.

Pour vérifier puis restaurer une sauvegarde :

```bash
python3 backup.py verify backups/ARCHIVE.tar.gz
bash manage.sh restore backups/ARCHIVE.tar.gz
```

La restauration vérifie l’archive avant d’écrire, sauvegarde d’abord l’état courant, arrête l’application, remplace les données puis redémarre. En cas d’échec, l’application reste arrêtée pour permettre une reprise. Les chemins hors des volumes, liens symboliques et fichiers spéciaux sont refusés. Prévoir assez d’espace disque pour la sauvegarde, les données existantes et une copie temporaire décompressée. Limite de restauration actuelle : 20 Gio décompressés. Les volumes Caddy sont conservés.

## Exploitation et validation restante

`bash manage.sh logs` affiche les 100 dernières lignes du serveur ; `status` donne son état ; `stop` arrête les services. Les journaux HTTP d’accès ne sont pas activés par cette configuration afin de ne pas enregistrer les codes présents dans d’anciens liens de table. Les journaux de processus ont une rotation bornée.

Le client console et le serveur HTTP ont été testés ensemble. Les sauvegardes ont été restaurées sur des données de test, y compris SQLite. Les chemins de mise à jour réussie et de retour après échec ont été testés avec les commandes Docker simulées. La structure Compose et la syntaxe du script ont été vérifiées.

**Construction Docker, Caddy, certificat TLS, reprise après redémarrage réel de l’hôte et restauration dans les volumes Docker restent non testés**, faute de Docker et d’hôtes fournis dans l’environnement de travail. Ce sont les critères à vérifier sur le serveur de recette avant d’y transférer des parties à conserver.

Références : [Docker : politiques de redémarrage](https://docs.docker.com/engine/containers/start-containers-automatically/), [réseau Compose](https://docs.docker.com/compose/how-tos/networking/), [variables Compose](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/), [authentification Caddy](https://caddyserver.com/docs/caddyfile/directives/basic_auth).

## VPS existant sous systemd (qualification du 15 novembre 2026)

Le VPS actuel utilise une unité systemd; ne pas le migrer vers Compose pour une mise à jour. La release et le repli qualifiés, la sauvegarde SQLite en ligne, les plans et la séquence de bascule/retour répétée sur copies sont documentés dans [deploy/vps/RUNBOOK.md](../vps/RUNBOOK.md). La préparation n'a pas remplacé le service actif. Les secrets, données restaurées et manifestes privés restent sur le VPS, hors Git.
