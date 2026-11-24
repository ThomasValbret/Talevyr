# Talevyr — lot 2 : de la préparation à la table

Livraison du 31 octobre 2026, cumulative avec le lot 1. Base exacte : `Talevyr-UI-Lot1-v297-2026-10-31.zip`. Le moteur, les studios, les sauvegardes et le routage des modèles de cette version sont conservés.

Révision du même jour : le correctif décrit dans `CORRECTIF_LANCEUR_LINUX.md` ajoute le secours navigateur quand Tkinter ne peut pas accéder à l’affichage. Ses 14 tests ciblés complètent les vérifications du lot 2 décrites ci-dessous.

## Ce qui est livré

Le parcours `/play` regroupe les réglages en trois ensembles : la partie, les personnages, puis les IA et la préparation. Il réutilise les contrôles existants, leurs imports de fiches et leurs connexions au serveur.

- Les choix de fiches libres, préparées, imposées et sélectionnées par le meneur sont accessibles en mode simple. L’écriture peut rester aux joueurs ou utiliser les modes d’assistance existants. Le hasard utilise la randomisation des paramètres déjà présente dans le moteur.
- Plusieurs modèles peuvent être déclarés et affectés à des rôles depuis le mode simple. Le routage existant reste responsable des appels et du repli sur le généraliste. Aucun fournisseur n’est supprimé.
- Un brouillon automatique est conservé dans le navigateur et restauré sur demande. Il comprend les fiches, les réglages et les modèles spécialisés. Les brouillons nommés existants sont également enrichis. Codes gérant/joueur et jetons de validation ne sont pas enregistrés dans ces nouveaux instantanés. Les mécanismes d’autorisation existants restent distincts.
- Le salon affiche six étapes issues de l’état serveur, avec un nombre de tâches réellement terminées. Les cartes de progression ne changent plus la phase de la partie. Une action principale indique la prochaine décision ; les commandes manuelles restent disponibles dans un volet.
- L’hôte choisit d’attendre toute la préparation ou les tâches nécessaires à l’ouverture. Il choisit aussi d’attendre tous les joueurs prêts, ou d’autoriser un départ avec des absents. Ces choix sont enregistrés et contrôlés côté serveur.
- L’ouverture utilise un compte à rebours annulable. Les doubles clics ne produisent pas plusieurs ouvertures. Le serveur vérifie de nouveau les conditions à la transition.
- Le lien de reprise conserve l’identifiant de session sans code gérant. Une session protégée peut être reprise avec l’autorisation existante ; la saisie utilise désormais une fenêtre de dialogue. Un rechargement reprend automatiquement le salon lorsque le navigateur possède déjà l’autorisation.

## Correspondance avec le moteur existant

| Étape affichée | État utilisé | Limite explicite |
| --- | --- | --- |
| Paramètres de partie | Configuration persistée à la création | Les paramètres de lancement restent verrouillés après création. |
| Monde et règles | `world_context`, `rules_context` | Ce lot ne remplace pas les générateurs ou le moteur de règles. |
| Scénario | `scenario_plan` | L’indicateur décrit la tâche, pas une évaluation de qualité littéraire. |
| Évènements, PNJ et lieux | `npc_and_cast`, reliée au scénario | Les lieux et évènements restent portés par le scénario et les structures existantes ; aucun éditeur indépendant d’évènements n’est ajouté. |
| Fiches des joueurs | Places humaines liées à un personnage et confirmations de préparation | La présence d’une fiche JSON ne prouve pas que son joueur est prêt. |
| Préparation de l’ouverture | `memory_seed`, `opening_frame` | La préparation peut avancer pendant que les joueurs travaillent leurs fiches. |

Le contrôle d’ouverture ne dépend pas de `scene_handoff` : cette transition est le résultat de l’ouverture, pas son préalable. La projection publique du nouveau suivi ne contient que des états, des compteurs et des libellés fixes ; elle n’expose pas le scénario secret.

Les anciennes sessions sans `launchPreparationMode` gardent leur politique de lancement. Les nouvelles parties créées par cette UI utilisent une préparation par étapes, même si un appel API combine cette nouvelle politique avec `stagedLaunch=false`.

## Corrections rencontrées pendant les essais

- Une création échouée rend les paramètres à nouveau accessibles et conserve les saisies.
- Deux valeurs numériques par défaut, auparavant incompatibles avec leur pas HTML, empêchaient l’envoi du formulaire : limites de tokens et taille des fragments mémoire. Leurs bornes sont conservées et leur pas devient entier.
- Un ancien positionnement flottant du panneau IA recouvrait les boutons situés plus bas ; il est neutralisé sur ce parcours.
- La récupération fournisseur ne réécrit plus les champs pendant qu’ils sont utilisés.
- Les liens d’invitation et le transfert vers la table ne reprennent plus un code remplacé par `[redacted]` dans une projection du salon.
- Avant de rejoindre un siège, la table indique « Choisissez votre place » et ne sonde pas les vues protégées sans capacité joueur. Les autres comportements du lot 1 restent en place.
- Les noms et métadonnées des brouillons et parties récentes sont échappés avant insertion dans le HTML.

## Vérifications

48 tests ciblés passent : 11 tests du suivi de préparation, 5 tests d’intégration serveur, 15 tests v297, 3 tests v152 et 14 tests JavaScript sur les commandes et transitions. Les tests d’intégration Python se lancent dans des processus séparés, car la suite historique fixe sa base SQLite à l’import.

```bash
python -m pytest -q tests/test_talevyr_launch_workflow.py
python -m pytest -q tests/test_talevyr_launch_integration.py
python -m pytest -q tests/test_v297_human_test_readiness_qa.py
python -m pytest -q tests/test_v152_shared_frontend_free_dice.py
node --test qa/test_campaign_ui.cjs qa/test_table_ui.cjs
```

Essais navigateur avec base de test et fournisseur simulé : restauration des choix et d’un modèle auxiliaire, création réelle via l’API, progression des tâches, rechargement du salon, transitions de phase, annulation du compte à rebours, ouverture et arrivée sur la table du lot 1. Le salon est vérifié à 390 pixels de largeur, sans débordement horizontal. Le dialogue de reprise et son annulation ont été vérifiés en navigateur ; les refus et autorisations par code sont vérifiés au niveau API.

Ce résultat ne signifie pas que toute la suite historique a été exécutée, ni que la qualité narrative, les coûts ou les délais d’un vrai modèle sont validés. Les deux échecs v151 déjà identifiés dans la base originale ne sont pas traités ici.

## Installation et reprise

L’archive contient le projet complet, cumulant les deux lots, ainsi que `TALEVYR_UI_LOT2.patch`, applicable au lot 1 livré. Le patch a été vérifié avec `git apply --check`, appliqué sur une copie des fichiers de base et comparé aux fichiers livrés. Les fichiers de prévisualisation, bases de test, dépendances temporaires et données de session ne sont pas inclus.

Utiliser le lancement habituel du projet et ouvrir `/play`. Aucune migration de base ni dépendance de production supplémentaire n’est requise. Pour intégrer dans une installation existante, sauvegarder ses données et appliquer le patch au code correspondant au lot 1 ; ne pas remplacer sa base de données par une base de test. Les fichiers du lot 1 qui changent à nouveau sont inclus dans ce patch cumulatif de travail.

## Suite du travail

La tolérance d’attente peut atteindre sept jours. C’est une préférence enregistrée, pas un ordonnanceur capable de garantir plusieurs jours de calcul : le serveur et les fournisseurs doivent rester disponibles. Le moteur actuel rend la mémoire préalable à la première scène ; les modes « complète » et « socle » peuvent donc finir au même moment.

Les priorités suivantes restent : fiabiliser la reprise des travaux après arrêt du serveur, tester la cohérence du scénario et des conséquences avec de vrais modèles, puis consolider le moteur généraliste à templates et ses exceptions explicites. La séparation entre conversation libre et résolution ordonnée, la voix, la fin de campagne et la réutilisation de personnages expérimentés restent des chantiers distincts. Ce lot ne prétend pas corriger les risques transversaux de sécurité et de concurrence recensés dans l’audit.
