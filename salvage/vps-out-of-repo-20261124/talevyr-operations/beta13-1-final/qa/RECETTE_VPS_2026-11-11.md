# Corrections après la recette VPS du 11 novembre 2026

Base vérifiée : `1c39a10c6d9b4a3b0132a5bc5119f2af039578f3`.

## Comportements corrigés

- Un PNJ nommé et présent peut accompagner ou guider le personnage vers la même destination. Le déplacement est atomique, ne déplace pas les autres humains ni les personnages laissés sur place, et conserve les vérifications de preuve narrative et de résultat du jet.
- Une reprise de génération reçoit le motif de refus du bloc de mutations. Une tentative de déplacement ou d’objet non confirmée, sans jet ni effet déterministe, ne produit plus une deuxième conséquence fictive ni sa mémoire.
- Le scénario définitif remplace l’amorce provisoire dans le catalogue de création et les modèles individuels. Un changement de métier ne réintroduit plus l’ancienne intrigue. Les biographies rédigées par les joueurs restent conservées pendant cette mise à jour du scénario.
- Le lien hôte des sauvegardes reste accessible après lancement. Les API conservent leurs contrôles d’autorisation.
- Les erreurs du test MJ apparaissent dans le formulaire et laissent les réglages accessibles. Une erreur tardive sur un ancien modèle ne remplace pas l’état de la nouvelle connexion.
- Le carnet compte les étapes affichées, y compris les fiches joueurs. La liste de modèles distingue les choix proposés des modèles spécialisés masqués et classe `paraphrase-multilingual` comme embedding.
- Les appels Ollama à `qwen3` demandent explicitement une réponse sans raisonnement séparé, en flux et sans flux. Ce correctif est vérifié sur les requêtes envoyées ; il ne prouve pas la cause exacte des échecs observés sur le VPS.
- Le contrat MJ demande explicitement la balise de liste vide, pour éviter son affichage comme texte public. Ce guidage ne garantit pas à lui seul l’obéissance de chaque modèle.

## Validation effectuée

41 suites sélectionnées, **407 tests Python et 79 tests JavaScript réussis**, dont 18 tests ciblés VPS et trois nouveaux tests DOM. Résultats dans `artifacts/recette-vps-2026-11-11.json`.

Commande reproductible avec pytest, les dépendances JDR et jsdom 26 installés :

```sh
python qa/run_lot13_checks.py
```

Le lanceur exécute les suites Python dans des processus séparés, car certaines fixtures historiques partagent une configuration globale de base SQLite. Les tests HTTP réels utilisent des bases temporaires. Les réponses fournisseur des régressions sont simulées afin de reproduire exactement les refus et les reprises.

## Limites et suite nécessaire

Cette validation concerne le code corrigé local et les sources publiées, pas une nouvelle partie sur le VPS. L’accès de contrôle à la console web Hostinger expire avant toute commande. Aucun redémarrage ou déploiement distant confirmé pendant cette correction.

Après déploiement : rejouer le déplacement avec Aster, changer le métier dans une nouvelle préparation, tester Qwen3, ouvrir une sauvegarde hôte et vérifier visuellement les erreurs de connexion. Tester ensuite la reprise après redémarrage et une partie prolongée avec plusieurs sièges. Les réponses privées peu pertinentes, les noms récurrents, les conclusions à choix multiples et les autres défauts de langue restent des chantiers ouverts ; l’originalité narrative et l’absence générale de bugs ne sont pas certifiées.
