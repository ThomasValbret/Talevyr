# Talevyr — lot 7 complet

Cette archive contient l’application complète, avec les corrections du retour de partie du 1er novembre 2026. Aucun patch ni ancien dossier n’est nécessaire.

## Démarrer

1. Arrêtez l’ancien serveur.
2. Décompressez cette archive dans un nouveau dossier. Ne recopiez pas l’ancienne base de données.
3. Dans `Talevyr-UI-Lot7`, lancez **sans sudo** :

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Dans le gestionnaire navigateur, utilisez **Installer / préparer**, puis **Lancer**. Si le navigateur ne s’ouvre pas, utilisez l’adresse affichée dans le terminal. La page de préparation est normalement `http://127.0.0.1:8000/play`.

Python 3.11 ou supérieur et une connexion pour installer les dépendances sont nécessaires. Les sources sont complètes ; Python, les dépendances et les modèles locaux ne sont pas inclus. Aucun nouveau paquet de production n’a été ajouté dans ce lot. Le gestionnaire navigateur évite le problème Tkinter rencontré sous Chromebook.

## Préparer une nouvelle partie

- Choisissez la langue, le genre et le type de début. Les choix automatiques sont désormais réellement sélectionnés à l’ouverture : le premier univers et le premier scénario de la bibliothèque ne sont plus imposés silencieusement. Un choix précis du manager reste possible avant la création.
- Configurez et testez l’IA principale. OpenAI fonctionne sans Ollama. Choisissez l’identifiant exact dans la liste du fournisseur.
- Les votes sont **désactivés par défaut**. Pour les activer, cochez les catégories souhaitées dans les options de groupe avant de créer la partie. Le carnet permet aussi de **désactiver les votes et conserver les choix actuels**.
- Si le fournisseur échoue pendant la préparation, utilisez le dépannage du carnet : fournisseur, connexion enregistrée, ajout de clé et liste des modèles. Les modifications ne sont plus effacées par les actualisations du carnet.
- Rejoignez votre siège joueur et confirmez la fiche. L’onglet joueur suit la préparation automatiquement. Lorsque tous les joueurs attendus sont prêts, la vérification des fiches est acquise ; le manager peut ouvrir dès que les tâches nécessaires sont terminées.

La mémoire sémantique et les embeddings conservent les réglages du lot 6. Une connexion enregistrée peut être partagée entre le MJ, les rôles spécialisés et les embeddings. La base SQLite est créée automatiquement ; la mémoire textuelle reste disponible si l’index vectoriel ne l’est pas.

## Jouer

Écrivez directement dans le récit. Le menu **Aides facultatives** sert à préciser une intention ambiguë ; il n’est pas obligatoire pour déclarer une action. En mode tactique, le bandeau distingue les contraintes d’initiative et de budget.

Une action humaine incertaine fait apparaître le **plateau de dés**, au-dessus du récit. Cliquez sur **Lancer les dés**. Ce clic demande un nouveau jet au serveur ; les anciens jets libres ne sont pas réutilisés automatiquement. Le résultat reste visible. Le son peut être coupé ; l’animation respecte la préférence de réduction des mouvements.

**Tour fini · laisser la main** retire votre déclaration ou votre jet encore en attente, sans en appliquer les conséquences, puis laisse la main. Il ne retire pas la déclaration d’un autre joueur. Une action déjà résolue n’est pas annulée par ce bouton.

Après la réponse du MJ à une action ou une parole humaine, ainsi qu’après une initiative IA, la table laisse au moins 45 secondes de lecture, davantage pour une réponse longue, calculées après réception de la réponse. La saisie d’un joueur suspend toujours le départ suivant. La case des initiatives automatiques met les compagnons en pause pour la table ; elle n’interrompt pas une réponse déjà en cours.

Le récit conserve jusqu’à 100 entrées récentes. Les anciens événements restent enregistrés dans la partie. Les connaissances privées, les fiches, le sac et le journal restent dans l’espace personnel.

## Vérifications et limites

Le parcours HTTP avec les véritables pages et scripts est testé : rejoindre, confirmer sans rouvrir, ouvrir avec l’accès hôte, envoyer une action libre, attendre le jet, cliquer et recevoir le résultat. Les tests utilisent des réponses de fournisseurs simulées ou le mode MJ humain ; aucun appel payant à un fournisseur réel n’a été effectué. Le navigateur graphique disponible n’accédait pas au serveur de travail : le rendu visuel final et le son n’ont pas été vérifiés dans un navigateur graphique.

Le langage naturel reste imparfait : une cible ambiguë peut nécessiter une précision. Les jets de défense d’une opposition sociale restent gérés par le moteur ; ce lot ne remplace pas cet arbitrage par un système complet de réactions joueur contre joueur. La qualité littéraire d’un modèle réel ne peut pas être garantie par les tests. Les actions secrètes complexes entre groupes séparés restent une limite héritée du lot 6.

- [Détail des corrections et raisons](TALEVYR_UI_LOT7.md)
- Résultats : `qa/artifacts/lot7/results.json`
- Reproduction en environnement de développement : `python3 qa/run_lot7_checks.py`, avec pytest, les dépendances de l’application et jsdom accessibles à Node.
