# Talevyr — lot 10 complet

Ce lot reprend **l’archive complète du lot 9 livré** et corrige les problèmes de jeu et d’interface relevés lors de la recette du 2 novembre 2026. Aucun ancien dossier ni patch n’est nécessaire.

## Installation neuve

1. Arrêtez le serveur de l’ancienne version.
2. Décompressez cette archive dans un nouveau dossier `Talevyr-UI-Lot10`.
3. Dans ce dossier, lancez **avec votre compte habituel, sans sudo** :

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Dans le gestionnaire navigateur, utilisez **Installer / préparer**, puis **Lancer**. Si le navigateur ne s’ouvre pas automatiquement, ouvrez l’adresse affichée dans le terminal. La préparation est normalement accessible sur `http://127.0.0.1:8000/play`.

Python 3.11 ou supérieur est nécessaire. Les dépendances Python se téléchargent au premier lancement ; les modèles locaux ne sont pas fournis. Aucune dépendance de production supplémentaire n’a été ajoutée dans ce lot. SQLite s’initialise automatiquement. Ne recopiez pas l’ancienne base ni les sauvegardes dans ce nouveau dossier : cette livraison vise une installation neuve.

## Brancher le MJ

Dans **L’IA du maître du jeu**, choisissez votre fournisseur, puis **Saisir une clé API** et **Enregistrer la clé**, ou sélectionnez une connexion existante. Choisissez le modèle dans la liste, puis cliquez sur **Tester le MJ**. L’adresse des fournisseurs officiels est renseignée automatiquement. OpenAI n’exige pas Ollama.

La clé est saisie depuis le navigateur et enregistrée dans le fichier privé de l’installation sous votre compte système. Le navigateur garde une référence de connexion, pas la clé en clair. Les réglages de clé se font depuis le navigateur local de l’hôte, sur `localhost` ou `127.0.0.1`. Vous pouvez remplacer une clé incorrecte dans le même bloc.

La liste privilégie les modèles de langage pour le MJ et les modèles d’embedding pour la mémoire. Les autres modèles restent accessibles dans les réglages avancés ; le test vérifie celui que vous choisissez. Les rôles réglés sur **IA principale** reprennent la connexion principale. Les connexions secondaires et les petits modèles locaux restent possibles en mode Expert.

**Enregistrer les paramètres** conserve vos choix dans ce navigateur. Après restauration, refaites le test du MJ. Le choix **Générer un scénario** ignore maintenant tout ancien scénario conservé dans le brouillon ; les contraintes de monde, règles et distribution sont indiquées dans le récapitulatif.

## À la table

- Écrivez directement ce que votre personnage dit ou tente. Les aides de nature et de cible restent facultatives en scène libre.
- Lorsqu’un jet est demandé, le plateau explique la demande. Cliquez sur **Lancer les dés** : les faces, le total et, lorsqu’elle est résolue, l’issue sont affichés. Aucun jet humain lié à une action ne part à votre place.
- **Tour fini · laisser la main** laisse agir un compagnon après le délai prévu, ou retire votre tentative en attente sans la résoudre. Le statut indique la prise en compte de la demande.
- **Rythme des compagnons** permet de suspendre les initiatives ou de régler le temps de lecture. Les compagnons attendent pendant que vous écrivez. Une initiative n’en déclenche pas une chaîne automatique ; les humains gardent la parole.
- **Savoirs** donne accès aux connaissances privées, à l’histoire de votre personnage et aux indices qu’il a effectivement pu lire dans le récit. Poser une question ne consomme pas d’action. **Dire cela au groupe** partage volontairement une réponse.

Sur ordinateur, le récit et le champ de saisie occupent la colonne principale ; les cinq outils personnels restent dans une colonne latérale. Sur téléphone, les outils passent dans la navigation du bas et la page défile pour garder les commandes accessibles.

## Ce qui a été vérifié

Les tests couvrent le moteur, les droits d’accès, les règles, le lancement, les personnages, les fournisseurs et les scripts de l’interface. Un parcours dans Chromium a aussi traversé la saisie de clé, la création, la préparation, l’arrivée du joueur, la disponibilité de sa fiche, la table, les dés, les connaissances, le rechargement et une initiative de compagnon. L’affichage a été contrôlé à 1440 × 1000, 1280 × 800, 1024 × 768 et 390 × 844.

**Les réponses du fournisseur ont été simulées pour cette validation après correction.** Le navigateur, les pages, les routes HTTP, le moteur et SQLite sont réels. Ce contrôle prouve le fonctionnement du parcours et de ses protections ; il ne certifie pas encore la qualité d’une nouvelle aventure produite par votre modèle réel. Le jeu nécessite toujours votre fournisseur local ou distant pour ses véritables réponses IA.

Le détail des modifications, de la méthode et des limites figure dans `TALEVYR_UI_LOT10.md`. Les comptes rendus reproductibles sont dans `qa/artifacts/lot10/`.
