# Talevyr — Lot 4 : personnages, biographies et ouverture de table

Cette version complète reprend le lot 3 livré le 31 octobre 2026. Elle conserve ses connexions IA, son gestionnaire de clés, ses menus de modèles, ses embeddings, ses paramètres enregistrés et son correctif de lanceur Linux.

## Installer sur votre partie existante

1. Arrêtez le serveur Talevyr.
2. Décompressez cette archive et ouvrez un terminal dans `Talevyr-UI-Lot4`.
3. Vérifiez puis appliquez la mise à jour sur votre dossier actuel :

```bash
python3 METTRE_A_JOUR_LOT4.py ~/Talevyr-UI-Lot2 --check
python3 METTRE_A_JOUR_LOT4.py ~/Talevyr-UI-Lot2
```

Si votre installation se trouve dans `~/Talevyr-UI-Lot3`, utilisez ce chemin à la place. Le nom du dossier existant reste identique ; son code devient celui du lot 4.

4. Relancez Talevyr depuis votre dossier habituel, sans `sudo` :

```bash
python3 GraphwriteRPGLauncher.py
```

5. Rechargez les onglets de l’hôte et des joueurs avec **Ctrl+Maj+R** pour charger les nouveaux scripts.

L’outil vérifie les empreintes avant toute écriture, conserve les bases de données, les sauvegardes, l’environnement Python et les clés, et crée une copie des fichiers remplacés dans `talevyr-backups/lot4-…`. Il refuse de remplacer un fichier modifié localement. Il peut être relancé sans réappliquer les mêmes changements. Aucun ajout de dépendance de production.

## Débloquer la partie déjà créée

Ne recréez pas votre campagne. Les anciens sièges « Auto / plus tard » sans personnage sont associés à une fiche libre lors de la reprise. Une éventuelle bio déjà saisie est récupérée. La confirmation est retirée une fois, puisque le joueur doit relire la fiche nouvellement attribuée.

- Côté joueur, ouvrez le lien de la table, relisez la bio, puis cliquez sur **Enregistrer et confirmer**.
- Côté hôte, le carnet affiche pour chaque joueur son personnage et sa confirmation. Si vous jouez aussi, utilisez **Préparer mon personnage**, dans un nouvel onglet, avec le code joueur du salon.
- Passez à la vérification des joueurs, puis ouvrez la table lorsque la préparation du monde et du scénario est terminée.

Si l’hôte a choisi d’attendre deux joueurs, un seul joueur prêt ne suffit pas. Si l’attente des joueurs a été désactivée dans les paramètres, les absences restent visibles mais ne bloquent pas l’ouverture.

## Ce qui change

### Un seul calcul de préparation

Le problème a été reproduit sur le lot 3 : après une arrivée automatique et un clic « prêt », le salon comptait **1 joueur prêt**, tandis que le contrôle d’ouverture comptait **0 joueur associé à une fiche et 0 prêt**. La partie restait bloquée malgré ses six tâches de préparation terminées.

Le lot 4 attribue une fiche humaine disponible dès l’arrivée. Il refuse les personnages inexistants ou déjà pris. Le carnet, le salon, la liste de joueurs et le contrôle serveur partagent le même calcul. Les sièges et les personnages dupliqués ne permettent pas de satisfaire artificiellement le nombre attendu. L’état individuel de confirmation est maintenant effectivement envoyé au joueur.

### Biographies proposées par l’IA

La biographie enregistrée est préremplie dans l’éditeur privé du joueur. Le bouton **Proposer des bios avec l’IA** demande deux variantes, avec une indication personnelle facultative. Le joueur choisit une proposition, la modifie, puis l’enregistre ou confirme directement sa fiche.

La génération utilise le routage existant du rôle `companion_director`, avec repli sur le fournisseur principal. Vous pouvez donc affecter un petit modèle local à ce rôle. Une demande correspond à un appel limité à 1 600 tokens de sortie et 60 secondes d’attente. Les propositions ne sont pas lancées automatiquement au rechargement et ne remplacent jamais la bio sans sélection explicite. Une erreur de fournisseur ou de format conserve le texte existant.

Le contexte contient le résumé public du monde et les éléments de ce personnage ; aucun dossier caché du MJ ni bio des autres joueurs n’est ajouté. Le serveur exige l’accès du propriétaire du siège pour consulter sa bio, demander des propositions, enregistrer et confirmer. Les règles existantes de longueur et de fiche imposée sont respectées.

### Parcours jusqu’à la table

- Les actualisations périodiques conservent le texte en cours d’édition et les sélections dans les menus.
- « Enregistrer et confirmer » sauvegarde d’abord une modification. Un échec de sauvegarde ne confirme pas la fiche.
- Une modification d’une bio confirmée retire la confirmation. Une modification des règles de personnages par l’hôte réclame également une nouvelle confirmation.
- Le navigateur avertit avant de quitter avec une bio non enregistrée.
- La reprise utilise le siège authentifié de cette partie, même si un autre salon a été ouvert entretemps dans le navigateur.
- La bio choisie est conservée lors de l’ouverture ; une seconde demande d’ouverture ne la régénère pas.
- Les écritures du salon et du travailleur de préparation sont coordonnées dans le serveur local pour éviter la perte d’une bio ou d’une arrivée simultanée.

## Vérifications

**100 tests ciblés réussis**, dont **22 nouveaux tests** pour ce lot : 13 tests d’intégration API et 9 tests de l’interface sur le HTML et les scripts réels.

| Ensemble | Tests réussis |
| --- | ---: |
| Préparation et conditions de lancement | 11 |
| Lancement et reprise du gestionnaire | 5 |
| Réglages des fournisseurs | 20 |
| Connexions et embeddings | 3 |
| Droits et commandes de session v277 | 5 |
| Régressions de présentation et confidentialité v297 | 15 |
| Arrivée, bio, confirmation, concurrence et ouverture — lot 4 | 13 |
| Scripts d’interface, dont les 9 nouveaux scénarios de bio | 28 |

Le scénario API traverse une arrivée automatique de deux joueurs, une bio sauvegardée, les confirmations, l’ouverture, la lecture de la vue joueur puis la première prise de parole. D’autres scénarios couvrent une ancienne partie bloquée, le retrait d’une confirmation, les accès à une autre fiche, les erreurs IA, la double arrivée et une sauvegarde pendant un point de contrôle de préparation.

Les appels IA sont simulés pour les tests : aucun appel payant ni accès à votre compte n’a été effectué. Les tests d’interface utilisent jsdom ; le rendu visuel dans votre navigateur et un scénario long avec un fournisseur réel restent à vérifier sur votre installation. Ce chiffre ne signifie pas que l’ensemble des suites historiques du projet a été exécuté ou corrigé. Le lot 3 documente les échecs historiques déjà identifiés.

La coordination ajoutée vise le serveur local à un processus utilisé par le lanceur. Un déploiement avec plusieurs processus de serveur nécessiterait une coordination partagée en base. Lors d’un calcul de préparation en cours, une écriture du salon peut attendre sa fin avant de s’enregistrer.

## Suite prioritaire

Le prochain chantier reste la première scène jouable sur un scénario réel : demandes de jets compréhensibles, conséquences persistées, informations connues de chaque joueur et reprise après fermeture. Ce lot consolide l’accès à cette scène et teste une première prise de parole ; il ne prétend pas valider une campagne entière.
