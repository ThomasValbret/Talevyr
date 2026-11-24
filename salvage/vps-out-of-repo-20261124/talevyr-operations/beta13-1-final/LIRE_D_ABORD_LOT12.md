# Talevyr — lot 12 complet

Livraison du 4 novembre 2026, après les essais réels du lot 11. Cette archive contient l’application complète et les corrections précédentes ; aucun patch n’est nécessaire.

## Installation

1. Arrêtez le serveur de l’ancien lot.
2. Extrayez cette archive dans un nouveau dossier. Ne recopiez pas l’ancienne base de données.
3. Dans ce dossier, lancez avec votre compte habituel, **sans sudo** :

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Dans le gestionnaire, utilisez **Installer / préparer**, puis **Lancer**. Python 3.11 ou supérieur et un accès Internet pour installer les dépendances sont nécessaires. La base SQLite se crée automatiquement. Le terminal indique l’adresse à ouvrir si le navigateur ne s’ouvre pas.

Choisissez votre fournisseur, saisissez/enregistrez la clé dans le navigateur, choisissez le modèle, puis utilisez **Tester le MJ**. Aucune clé ni partie enregistrée n’est incluse. Un test de connexion ne garantit pas que le modèle saura préparer et arbitrer une partie complète.

## Ce qui change

- **Intentions :** plusieurs refus, citations et demandes adressées à autrui ne sont plus exécutés comme des gestes du personnage. Les actions courantes, dont le déplacement et le repos, ne demandent plus systématiquement un jet.
- **Fiches et règles :** les actions utilisent les identifiants de compétences, sans dépendre de leur traduction. Les professions françaises concernées sont reconnues. Une tentative magique reconnue exige que la fiche dispose de pouvoirs magiques ; les techniques non magiques restent distinctes.
- **Conséquences :** le MJ reçoit un contrat de changement d’état pour les déplacements et acquisitions/transmissions d’objets. Les changements déclarés sont vérifiés et les positions et inventaires mis à jour ensemble. Si la validation échoue, le message de secours ne prétend plus avoir effectué le changement.
- **Récupération :** les points réellement récupérés et le temps écoulé sont appliqués avant la narration. Le MJ reçoit le résultat réel de la fiche.
- **Personnages séparés :** la sélection des interlocuteurs tient compte du lieu. Les échanges concernés sont filtrés pour les personnages qui peuvent les entendre ; les personnages restés ailleurs ne sont plus automatiquement déplacés avec le groupe.
- **Connaissances et sauvegardes :** le dossier secret du MJ n’est plus enregistré comme connaissance publique. Une sauvegarde possède sa propre copie de mémoire, afin que les modifications ultérieures du projet ne réécrivent pas son contexte.
- **Progression :** répéter une action sans jet ou le même défi dans une scène ne donne plus mécaniquement de l’expérience à chaque envoi.
- **Table :** les conflits temporaires de commande sont repris de façon bornée avec le même identifiant, sans renvoyer aveuglément une requête dont le résultat est incertain. La pause IA reste stable. Un ancien jet ne masque plus un nouveau jet à lancer. Le texte dispose de plus de largeur et les commandes facultatives restent dans le flux du formulaire.
- **Scénario :** les noms proposés par la génération des PNJ sont désormais appliqués au scénario préparé, en conservant leurs identifiants. Les contraintes et les mécanismes de diversité du lot 11 restent présents.
- **Lancement Linux :** correction d’un démarrage qui pouvait rester bloqué en attendant la fin du serveur qu’il venait de lancer.

## Ce qui est vérifié

**442 tests réussis : 366 Python et 76 JavaScript, répartis sur 38 suites sélectionnées.** Ils couvrent notamment règles, confidentialité, sauvegardes, parcours HTTP, commandes de table et jets manuels. Un démarrage Linux supplémentaire avec une base vide a réussi ; `/play` et `/openapi.json` répondent, et SQLite est créé.

Ces tests utilisent des réponses de fournisseur contrôlées. **Le lot 12 n’a pas encore été joué avec un vrai modèle, et sa mise en page modifiée n’a pas été validée visuellement dans un navigateur.** La tentative d’ouverture de l’aperçu a été bloquée par la politique du navigateur. L’application déjà ouverte chez vous n’a pas été remplacée à distance.

L’interprétation du texte reste en partie heuristique ; elle ne reconnaît pas toutes les paraphrases. Le nouveau contrat mécanique couvre les objets et les déplacements, pas toutes les conséquences imaginables. Le moteur ne détecte pas encore tous les cas où le MJ annoncerait un succès dans le récit mais fournirait une liste vide de changements. Les scènes parallèles partagent encore une partie de la progression du monde. L’originalité absolue, l’absence totale de répétitions et le plaisir d’une longue campagne restent à éprouver en situation réelle.

Voir [TALEVYR_UI_LOT12.md](TALEVYR_UI_LOT12.md) pour le périmètre technique et les résultats reproductibles.
