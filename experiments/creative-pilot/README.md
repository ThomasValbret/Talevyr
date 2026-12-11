# Pilote indépendant de Talevyr : cinq prompts

Prototype de qualification, 11 décembre 2026. Python 3, bibliothèque standard, aucun appel réseau. Les dossiers A et B sont des propositions illustratives rédigées par ChatGPT dans une même intervention, structurées en cinq productions. Ils ne constituent pas une trace de dix appels indépendants. Le moteur historique n'est pas importé.

## Exécution

    cd experiments/creative-pilot
    python make_cases.py
    python pilot.py prompt 1 case_a.json --seed essai-1
    python pilot.py validate case_a.json
    python pilot.py validate case_b.json
    python -m unittest -v

Pour une vraie recette, créer un fichier JSON contenant seulement choices, produire le prompt 1, envoyer à un LLM, placer le résultat JSON sous rules, puis continuer avec les clés world, depth, scenario, gm. Conserver sorties brutes, identités des modèles et paramètres, puis renseigner players et checks avant validate. Pas de transmission automatique. La graine réordonne les choix et ajoute un nonce opaque, sans garantie de variation sémantique ni de reproduction du fournisseur.

Contrat exécutable volontairement D100 sous seuil, tables de caractéristiques/talents, liste ordonnée à choix unique, bonus et prérequis. Contrôle de références, sommes et invariants. Effets extraordinaires, jauges, objets, simulation, persistance de partie et dialogue ne sont pas exécutés. Pas de preuve de faisabilité de toutes les combinaisons de listes ni d'originalité littéraire. D20/D6 et autres schémas à comparer après preuve initiale. Les deux exemples sont des uchronies fictives, pas des sources historiques.
