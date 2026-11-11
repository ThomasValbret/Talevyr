# Talevyr — lot 9 complet : connexion IA et préparation

Ce dossier reprend le lot 8 livré et corrige le démarrage de la page de préparation. L’application complète est incluse ; aucun patch ni ancien dossier n’est nécessaire.

## Installation

1. Arrêtez le serveur de l’ancienne version.
2. Décompressez cette archive dans un nouveau dossier `Talevyr-UI-Lot9`.
3. Ouvrez un terminal dans ce dossier, puis lancez **sans sudo** :

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Dans le gestionnaire navigateur, utilisez **Installer / préparer**, puis **Lancer**. Ouvrez l’adresse donnée dans le terminal si le navigateur ne s’ouvre pas automatiquement. La préparation est normalement sur `http://127.0.0.1:8000/play`.

Python 3.11 ou supérieur est nécessaire. Les dépendances se téléchargent à l’installation ; les modèles locaux ne sont pas inclus. Aucun paquet de production supplémentaire n’a été ajouté. SQLite est initialisé automatiquement. Ce paquet vise une installation neuve ; ne recopiez pas l’ancienne base de données.

## Configurer OpenAI depuis le navigateur

1. Dans **L’IA du maître du jeu**, choisissez **OpenAI**.
2. Cliquez sur **Saisir une clé API**, collez votre clé, puis **Enregistrer la clé**. Si une connexion existe déjà, vous pouvez simplement la sélectionner.
3. Choisissez un modèle dans la liste proposée par le fournisseur.
4. Cliquez sur **Tester le MJ**. Le bouton **Créer la partie** s’active lorsque les choix de partie et le test du MJ sont valides.

L’adresse officielle est automatique. Vous n’avez pas à saisir `OPENAI_API_KEY` ni à installer Ollama pour utiliser OpenAI. En cas de clé incorrecte, vous pouvez saisir une autre clé dans ce même bloc. Le champ secret est vidé après enregistrement.

La clé est saisie dans le navigateur, puis conservée dans le fichier privé de l’installation, sous le compte système qui lance Talevyr. Le navigateur mémorise la référence de connexion et les paramètres, pas la clé en clair. Lancez Talevyr avec votre compte habituel pour retrouver les connexions déjà enregistrées. Les réglages de clé sont accessibles sur le navigateur local de l’hôte (`localhost` ou `127.0.0.1`).

Les paramètres sont enregistrés dans ce navigateur ; le bouton **Enregistrer les paramètres** permet de le faire immédiatement. Un brouillon restauré demande un nouveau test du MJ.

## Mode simple

Le bloc IA garde le fournisseur, la connexion, le modèle et le test. La mémoire partage la connexion du MJ par défaut. Les réglages de streaming, de calcul, de clarification, de température, de mémoire et de répartition des rôles sont accessibles en mode **Expert**, dans **Réglages avancés de l’IA**. Le bouton **Personnaliser les IA et la mémoire** ouvre directement ce bloc. Passer d’un mode à l’autre conserve vos saisies.

## Vérifications et limites

Le nouveau test charge la véritable page `/play`, ses scripts différés et ses styles depuis un serveur local. Il traverse les routes de clés, de catalogue de modèles et de validation. Les réponses du fournisseur externe sont simulées : aucune clé réelle ni requête payante n’a été utilisée. Le contrôle de visibilité porte sur le DOM et les styles ; ce n’est pas une validation graphique dans un navigateur réel.

Le détail de la cause et des corrections figure dans `TALEVYR_UI_LOT9.md`. Les résultats reproductibles sont dans `qa/artifacts/lot9/results.json`.
