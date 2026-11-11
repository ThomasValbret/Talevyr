# Lot 11 — préparation et narration centrées sur les personnages

Base : archive complète Talevyr-UI-Lot10-v297-2026-11-02, SHA-256 `e27ef8dcfcaa778895a204cdf3f48bc036dad9c11216dde6962e7cc0f56a5735`. Travail du 3 novembre 2026.

## Causes corrigées

| Défaut | Cause dans le code | Correction |
| --- | --- | --- |
| Même intrigue sous de nouveaux noms | Fusion du plan généré avec les fronts, pistes et secrets du bootstrap | Remplacement avant jeu uniquement ; mise à jour du lieu, des faits canoniques et des mémoires initiales |
| Nouvelle génération orientée par l’ancienne amorce | Résumé, ouverture et liens des fiches envoyés comme contexte du scénario à créer | Retrait de cette fiction provisoire ; conservation des capacités et des biographies soumises par les joueurs |
| Trop de relances et de pression | Accumulation du réservoir d’amorces, de la préparation cachée, des phases et des opportunités dans chaque requête MJ | En mode direct, contexte limité à l’action, au personnage, aux faits établis et au plus une piste lexicalement pertinente |
| Compagnon qui ne répond pas | Dialogue autorisé à 900 caractères puis rejeté par le validateur d’action à 260 | Validation propre au dialogue, questions permises, contrôles de structure conservés |
| Réponses répétées | Comparaison exacte seulement pour les dialogues ; absence de contrôle MJ équivalent | Comparaison normalisée et similarité textuelle sur un historique borné ; reprise bornée avant publication |
| Conversation qui finit par se bloquer | Coût cumulé sur un tour inchangé en scène libre | Plafond par commande acceptée, partagé entre ses rôles et tentatives ; plafond du round conservé en combat strict |
| Préparation incomplète déclarée terminée | Budget consommé par un échec puis étape suivante renvoyée comme non nécessaire | Échec récupérable ; nouveau budget borné après reprise explicite réussie, compteurs cumulés conservés |
| Ouverture générique malgré génération | Reconstruction privilégiant le cadrage provisoire | Mise à jour du cadrage conservé avec le texte réellement préparé |
| Observation de Sable transformée en persuasion | Étiquette d’action du modèle prise telle quelle malgré sa description | Correction conservatrice pour recherche/discrétion/franchissement/résistance explicitement reconnus et légaux |
| Fiche modifiée après confirmation | Application de biographie sans invalider le « prêt » | Reconfirmation requise pour le siège concerné ; application identique sans effet |

Le brief de diversité comporte cinq dimensions indépendantes et une graine reproductible. Il n’est pas une banque d’intrigues et ne prouve pas l’unicité sémantique des aventures. Une graine explicitement réutilisée redonne le même brief.

Les objectifs privés restent du contexte de MJ, avec une consigne de non-divulgation ; cette consigne n’est pas une nouvelle garantie d’étanchéité. Les contrôles de projection des connaissances et les droits existants restent en place.

## Vérifications reproductibles

Après installation des dépendances de l’application, de pytest et de httpx, avec Node.js 20 ou supérieur pour les tests DOM :

```bash
npm --prefix qa install --ignore-scripts
python -m pytest tests/test_talevyr_lot11.py -q
python qa/run_lot11_checks.py
```

Le lanceur de vérifications exécute chaque suite Python dans un processus séparé, car plusieurs anciens modules de test choisissent leur base SQLite à l’import. Les résultats et journaux de cette exécution sont dans `qa/artifacts/lot11/`.

Résultat de cette livraison : **36 suites sélectionnées, 332 tests Python et 72 tests JavaScript réussis**, dont 25 reproductions nouvelles du lot 11. Exécution sous Linux avec Python 3.12 et Node.js 24. Les tests DOM incluent trois parcours avec serveur HTTP réel ; les sorties de fournisseur sont simulées et jsdom n’effectue pas de rendu visuel. La suite historique v108 n’est exécutée que pour son endpoint de compatibilité, comme indiqué dans le rapport.

Les dépendances de test absentes (jsdom) et le choix du Python par les sous-processus HTTP ont été corrigés dans l’environnement et le lanceur QA, puis les suites concernées ont été rejouées. Le test des règles a également fait rétablir explicitement le cadre d’arbitrage dans le contexte MJ simplifié. Les journaux finaux correspondent aux derniers passages réussis. Un avertissement de dépréciation Starlette/httpx demeure dans certains tests.

Les nouvelles reproductions couvrent notamment : remplacement atomique d’un scénario valide, refus d’un plan incomplet ou d’une réécriture après démarrage, conservation des fiches et du scénario après rechargement, retrait de l’ancienne ouverture, respect d’une biographie écrite par le joueur, différence parole/action, étiquette d’action IA incohérente, dialogue réaliste, copies proches, 60 commandes de conversation, plafonds de relance, budget de préparation et reconfirmation de fiche.

Trois anciens fichiers de tests ont des fixtures actualisées : deux lectures utilisent désormais la capacité opérateur déjà retournée à la création ; deux réponses françaises simulées sont associées à une partie française. Aucun contrôle d’accès ou de langue de production n’a été assoupli.

## Ce qui reste à établir

- Rejouer avec un vrai modèle les demandes de Bram, l’inspection, les jets humains, puis une séquence longue sans répétition.
- Comparer plusieurs ouvertures, genres et personnages sur le contenu effectivement produit, pas seulement sur leurs briefs.
- Suivre plusieurs décisions divergentes, vérifier objets, relations, accès et refus après sauvegarde/reprise.
- Tester plusieurs humains et onglets simultanés ; le refus d’une demande pendant une réponse IA n’est pas corrigé dans ce lot.
- Reprendre les statuts et la densité du formulaire, puis faire une recette visuelle. Aucun changement CSS n’est inclus ici.

Une validation automatique de mécanismes ne certifie ni « zéro bug », ni l’absence de répétition sémantique, ni une campagne agréable. Les logs historiques des lots précédents restent identifiés comme tels.
