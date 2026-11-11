# Talevyr — lot 11 complet

Cette archive reprend tout le lot 10 et corrige plusieurs causes des scénarios répétitifs et des réponses bloquées. Elle ne demande aucun patch.

## Installation

1. Arrêtez le serveur précédent.
2. Extrayez l’archive dans un nouveau dossier, sans recopier l’ancienne base.
3. Dans ce dossier, lancez avec votre compte habituel, **sans sudo** :

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Utilisez **Installer / préparer**, puis **Lancer**. Le terminal indique l’adresse à ouvrir si le navigateur ne s’ouvre pas. Python 3.11 ou supérieur est requis ; les dépendances se téléchargent au premier lancement. SQLite s’initialise automatiquement.

La configuration des connexions reste celle du lot 10 : choisir le fournisseur, saisir et enregistrer la clé depuis le navigateur local, choisir le modèle, puis **Tester le MJ**. Les secrets ne sont pas inclus dans cette archive. Un test de connexion réussi ne garantit pas que le modèle saura terminer un scénario structuré.

## Changements de jeu

- **Nouvelle aventure :** le scénario produit par le fournisseur remplace la fiction provisoire avant le jeu. L’ancien secret, les anciennes pistes et l’ancienne ouverture ne sont plus ajoutés à la nouvelle intrigue.
- **Débuts variés :** la préparation combine activité, relations, incertitude, place des personnages et coût des choix. Le style d’ouverture choisi et vos contraintes restent prioritaires.
- **Moins de relances :** en mode narratif normal, le MJ ne reçoit plus le réservoir tournant d’amorces ni les consignes imposant une montée de tension et une invitation finale à chaque échange.
- **Personnages :** le MJ reçoit l’histoire et le but du personnage qui agit, avec sa fiche mécanique. Une biographie imposée modifiée pendant la préparation retire l’état « prêt » : le joueur doit la reconfirmer.
- **Dialogue :** une réponse de compagnon de plus de 260 caractères n’est plus rejetée par le contrôle réservé aux actions. Les longues réponses presque copiées sont détectées avant affichage ; une nouvelle tentative reste bornée par le budget.
- **Actions :** plusieurs gestes explicites ne sont plus traités comme de simples paroles. Une recherche clairement décrite par un PJ IA ne peut plus recevoir par erreur une étiquette de persuasion.
- **Préparation :** le budget équilibré autorise jusqu’à 4 096 tokens pour le scénario, au lieu de le couper à 1 200. Une étape bloquée par le budget reste à reprendre et n’est plus déclarée inutile. Cela peut augmenter le coût de préparation ; les plafonds en jeu restent présents.
- **Conversations prolongées :** leur budget suit la demande acceptée, au lieu de s’épuiser définitivement dans un tour de combat qui n’avance pas.

## Validation et limites

Les tests de ce lot utilisent des réponses de fournisseur contrôlées. Ils vérifient les reproductions de défauts, les règles, la persistance, les droits, le lancement et les scripts d’interface. Voir `qa/artifacts/lot11/results.json`.

**Ce lot n’a pas encore fait l’objet d’une nouvelle partie avec un modèle réel, ni d’une nouvelle recette visuelle.** Les observations réelles du lot 10 ont servi à construire les corrections ; elles ne constituent pas une validation du lot 11.

L’originalité absolue à chaque partie, l’absence totale de répétitions et le plaisir de jeu ne sont pas garantis. Le filtre de répétitions détecte les copies textuelles proches, pas toutes les paraphrases. La différenciation narrative des personnages dépend encore de la réponse du modèle. Les choix ne modifient durablement le monde que lorsqu’ils passent par les mécanismes de conséquences existants, qui restent à éprouver sur des parties longues.

Le mode historique `layered_legacy` et le profil économique sans préparation IA conservent leurs anciennes limites narratives. Le mode normal avec préparation IA est la cible de ces corrections. La concurrence entre onglets et la simplification du formulaire restent des travaux distincts.

Les détails techniques et la commande de vérification figurent dans `TALEVYR_UI_LOT11.md`.
