# Lot 12 — intentions, conséquences et cohérence de la table

Date : 4 novembre 2026. Base : lot 11 complet / Graphwrite-RPG v297. Installation propre ; aucune migration d’ancienne sauvegarde promise.

## Décisions et effets

| Problème observé ou reproduit | Changement | Limite actuelle |
| --- | --- | --- |
| Refus, citation ou consigne exécutée comme action | Filtrage des clauses non affirmées ; conservation d’une action affirmative suivante | Analyse heuristique, pas compréhension universelle |
| Compétences françaises mal reliées aux actions | Utilisation des identifiants canoniques ; correspondances de professions françaises ; distinction technique/magie | Les systèmes de règles restent des familles de templates |
| Narration d’un objet reçu ou d’un déplacement sans état durable correspondant | Bloc de changements borné dans la même réponse du MJ, validation sur copie, puis application atomique | Objets identifiés par libellé ; deux objets homonymes ne sont pas encore des instances distinctes |
| Fausse récupération annoncée | Récupération mécanique et temps appliqués avant le MJ ; reçu de résultat dans son contexte | Pas de promesse de récupération complète |
| Personnage éloigné qui répond ou reçoit un échange local | Positions des acteurs, choix des interlocuteurs et audience du journal cohérents ; flux public limité à la progression | Objectifs et horloge du monde encore partiellement globaux |
| Secrets du dossier préparatoire présentés comme lore partagé | Dossier MJ privé ; seuls les éléments explicitement publics sont partagés ; visibilité implicite refusée | Les documents historiques sans métadonnées de partage doivent être requalifiés ; installation propre recommandée |
| Projet modifié après une sauvegarde contaminant sa mémoire | Copie isolée des collections, documents et vecteurs lors de la sauvegarde | Coût de stockage supplémentaire par copie |
| Expérience obtenue à chaque geste banal | XP de résolution limitée aux défis réellement résolus par un jet réussi, une fois par défi dans la scène | Ce n’est pas encore un modèle universel de progression narrative |
| Préparation de technique sans effet mécanique lisible | Liaison et consommation du bonus par la résolution existante | Les pouvoirs propres à chaque système restent limités au catalogue |
| Conflit de révision ou moteur occupé perdant une commande | Reprise bornée des refus explicites, identifiant de commande stable, actualisation de la révision | Aucune répétition automatique après une erreur réseau ambiguë |
| Pause IA qui se décoche pendant l’attente | L’état demandé n’est pas écrasé par le polling avant la réponse | À éprouver avec des latences de fournisseur réelles |
| Ancien résultat de dé masquant le prochain lancer | Priorité au jet demandé ; résultat fermé mémorisé par session et acteur | Animation/son et confort visuel non revérifiés sur un navigateur réel |
| Zone de texte étroite et commandes superposées | Largeur de lecture augmentée ; contrôles facultatifs dans le flux ; accès aux sauvegardes pour l’hôte | Pas de validation visuelle de cette version |
| Noms de PNJ générés mais ignorés | Noms appliqués avant la partie et références préparées synchronisées, identifiants stables | Les profils historiques sans génération gardent leurs amorces |
| Lanceur Linux qui ne rend pas la main après démarrage | Redirection du processus détaché et récupération de son véritable PID | Installation complète non essayée sur le matériel/Python 3.13 de l’utilisateur |

Le bloc de changements utilise la réponse du MJ déjà sollicitée : il n’ajoute pas un appel systématique à un autre grand modèle. Les reprises de réponse invalide restent bornées par les budgets existants. Les fournisseurs multiples, les modèles locaux et la séparation des rôles IA restent disponibles.

## Vérification

Résultat du 4 novembre : **38 suites, 366 tests Python et 76 tests JavaScript réussis**, soit 442. Les nouvelles suites du lot 12 comptent 34 tests Python et 4 JavaScript. Les autres vérifient les fonctions existantes concernées. Le test historique v108 n’est exécuté que pour son contrat d’avertissements de compatibilité ; le runner indique cette sélection. Il ne s’agit pas d’une exécution de tous les tests historiques du dépôt.

Environnement : Linux, Python 3.12.14, Node.js 24. Les avertissements de dépréciation Starlette/httpx sont consignés dans les journaux. Les fournisseurs sont simulés de façon déterministe dans ces tests : aucun résultat de qualité littéraire ou de performance d’un modèle réel ne doit en être déduit.

Preuves :

- `qa/artifacts/lot12/results.json` : chaque suite, sélection, code de sortie et compte de tests.
- `qa/artifacts/lot12/*.log` : sorties détaillées.
- `qa/artifacts/lot12/launcher-smoke.json` : vrai lancement Linux sur port isolé, dépendances déjà installées, SQLite temporaire neuf, réponses HTTP 200 de `/play` et `/openapi.json`.
- `TALEVYR_UI_LOT12_MANIFEST.json` : inventaire et empreintes des fichiers livrés, hors manifeste lui-même.

Rejouer les vérifications après installation des dépendances de test (`pytest`, `httpx`, `jsdom`) dans votre environnement de développement :

```bash
python -m pytest tests/test_talevyr_lot12.py -q
node --test qa/test_lot12_table_ui.cjs
python qa/run_lot12_checks.py
```

Le runner exécute chaque fichier dans un processus séparé : plusieurs tests historiques chargent une base globale à l’import. Node doit pouvoir résoudre `jsdom` et le Python utilisé doit disposer des dépendances applicatives. Les dépendances de test ne sont pas nécessaires pour jouer.

## Restant à éprouver ou à développer

- Recette visuelle du lot 12 sur grand et petit écran. L’ouverture de l’aperçu a été rejetée par la politique du navigateur ; les tests DOM ne remplacent pas une inspection visuelle.
- Nouvelle partie réelle avec le modèle choisi par l’utilisateur : respect du contrat de changements, rythme, variété des dialogues et des ouvertures, coût et latence.
- Campagnes longues : cohérence des objectifs, dialogues paraphrasés qui se répètent, fin de campagne et export/réutilisation des personnages.
- Scènes parallèles indépendantes : l’audience et les positions sont filtrées, mais tous les systèmes de scène ne sont pas encore distincts par groupe.
- Conséquences plus larges : portes, engagements, réputation et autres faits continuent d’utiliser les mécanismes canoniques existants ; ils n’ont pas tous la même validation obligatoire que les objets et déplacements ajoutée ici.
- Inventaire avec identifiants d’instances, quantité, provenance et objets homonymes.
- Essais réels Ollama/autres fournisseurs, embeddings distants et panne réseau prolongée. Les tests de mémoire vérifient l’isolation et la visibilité, pas la pertinence de tous les retrievers.
- Interprétation plus générale des intentions et des capacités : les garde-fous actuels ne constituent pas une protection complète contre toutes les reformulations. Une liste de changements vide permet une réponse sans mutation (refus, impossibilité) ; sa contradiction éventuelle avec une réussite racontée n’est pas encore détectée de façon générale. Le contrôle de magie vérifie l’accès à cette famille de pouvoirs, pas la légitimité de chaque sort imaginé.

Le lot est une correction substantielle fondée sur les défauts reproduits. Il ne certifie ni zéro bug ni l’originalité de chaque partie. Les comptes rendus et manifestes des anciens lots sont conservés comme historique et ne décrivent pas la validation de cette livraison.
