# Plan d'intégration proposé — récupération et rappel

Cette branche de consolidation ne change pas le service. Les propositions ci-dessous restent locales et séparées.

| Candidat local | Contenu | Base / commit | Niveau de preuve | Risque / effort | Suite proposée |
|---|---|---|---|---|---|
| `codex/canonical-recall-20261118` | Sélection de connaissance par requête et transmission de la question pour les chemins action/conversation; tests de prompt existants. | `5e00822` → `326c567`; worktree courant `49cbe1782bbfea0d276915eb287efb1b8f2990fd` inclut documentation de qualification. | Prévol déterministe, tests et une réponse réelle correcte antérieure; réponse réelle en présence de la contradiction refusée/429. | Moyen/élevé; revue des audiences et de sélection nécessaire. | PR candidate distincte après revue du diff code. Conserver le statut partiel fournisseur; pas de release beta avant décision et revue normale. |
| `codex/lot18-fixtures-candidate-20261118` | Projection en lecture seule des résultats de reçus historiques autorisés, plus l'adaptation des fixtures. | Ancêtre applicatif `326c567`; complément `8d00724`, fixtures et test de liste rechargée `5b4d481`. | Test API de projection, autorisation auteur, absence d'état/prompt privé, 19 + 27 tests, `node --check`; pas de navigateur nouveau. | Moyen; les reçus ont contenu narratif sensible. | PR candidate distincte, conditionnée à la revue de projection et à une observation navigateur authentifiée sur instance isolée. |
| `codex/lot18-fixture-requalification-5e00822` | Ajustement des préconditions de huit fixtures sans relâcher autorité/confidentialité. | Base `5e00822` → `eebe1feee8d3477112f305be361f67e3530c96ab`. | 11 tests passent sur la base exacte; mêmes 11 sur le candidat; huit scénarios concernés maintenant exécutent les assertions. | Faible; changements de tests uniquement. | PR QA candidate indépendante; revue des fixtures et chemin de setup, sans fusion automatique. |

Les branches ne sont pas poussées et aucune PR distante n'a été créée dans cette mission. Cette décision conserve le contrôle demandé; les commits sont des candidats locaux relisibles. La branche de consolidation documentaire est fondée sur `5e00822` et n'inclut pas les changements applicatifs ci-dessus.

## Ordre de revue

1. Revoir le diff du rappel dans `engine.py` et `temporal_memory.py`, en vérifiant que le filtrage de connaissance précède le classement et que la source documentaire n'est pas transformée en vérité globale.
2. Revoir la projection historique pour les lectures directes/listes, `private_question`, erreurs et flux; confirmer les autorisations au serveur et l'échappement UI. Observer l'écran après actualisation et changement de siège sur navigateur isolé.
3. Fusionner séparément le patch de fixtures qui garde le `401` négatif et les contrôles de métiers/positions explicitement arrangés.
4. Si une autorisation financière est accordée ultérieurement et le 429 réconcilié selon le mécanisme normal, une unique demande indépendante post-erreur peut être exécutée avec le reliquat prudent; ne pas réémettre les tentatives incertaines existantes. Aucun appel n'est autorisé par cette mission.
5. Après revue/fusion, une publication éventuelle requiert une autorisation distincte et les gardes de sauvegarde/préflight habituelles. Aucune modification de service n'est faite ici.

Fonctions produit indépendantes peuvent reprendre depuis un worktree propre basé sur le `main` vérifié : évolution de la qualité du scénario, des conséquences durables, de l'initiative des PNJ/compagnons et des reprises. Le rappel canonique constitue une dépendance ciblée à fusionner avant de prétendre que les rappels post-contradiction sont qualifiés; il ne bloque pas les travaux sans dépendance mémoire.
