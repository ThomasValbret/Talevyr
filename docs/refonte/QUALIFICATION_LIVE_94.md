# Analyse corrective de la qualification live — lot 94

Source figée : [journal du 11 décembre](https://github.com/ThomasValbret/Talevyr/blob/283f88a9bf09072fc4fe2a1a52fa88ff5543dab5/docs/qa/rapport-qualif-2026-12-10/suite-prompts-live-20261211/JOURNAL-AGENTE.md), même dossier pour les traces. PR #93 fusionnée sur c8a7d4a2c148c64f4da2272ca5f239bb3cbceb58.

## Constats

- Les requêtes v1 de monde et suivantes suggèrent une enveloppe de propositions puis exigent des champs à la racine. Les modèles suivent des interprétations différentes. Ne pas déduire une hiérarchie créative de ces refus.
- Les quatre scénarios Luna refusés utilisent des catégories narratives originales au lieu de l'énum non annoncée. Deux utilisent les noms au lieu des identifiants, deux ont les références exactes. Ne pas confondre l'identité d'une entité et une taxonomie narrative imposée.
- Les documents assemblés Luna et MiMo ne sont pas des parcours stricts complets. Luna dispose de trois reçus acceptés dans run-live. MiMo utilise des enveloppes divergentes. Les fixtures A/B sont synthétiques.
- Luna propose des échelles 1–5 et 0–3, un seuil A×10+T×5+M, plafonnement des bonus, et des critiques fixes dans sa prose, contrairement à certains champs v1. Le pilote exécute A+T+M, bonus additifs sans plafond et critique proportionnelle. La classification de 9 100 jets qualifie le pilote, pas l'intégralité des règles conçues. Il faut demander à l'auteur de clarifier les éventuelles contradictions, non choisir la règle à sa place.
- Les sorties vides et les dépassements de budget de réflexion relèvent du transport et de la configuration du modèle. Les nouvelles commandes restent hors réseau; aucune dépense ni rééchantillonnage automatique.

## Décision de Quentin

Le LLM est auteur du système. Le testeur en vérifie la validité, il ne doit pas imposer des règles. Ne pas remplacer le catalogue historique par quatre nouveaux paramètres figés ou une famille de dés obligatoire. Préserver la liberté de représentation; la compilation et les tests dérivent du document de l'auteur.

## Correctif et limites

Nouveau parcours v2 séparé, cinq prompts sans enveloppe JSON obligatoire, reçus de texte brut, revue indépendante liée exactement au livre de règles. Une revue ne vaut pas exécution ou adoption canonique. Les anciennes commandes v1 et leurs empreintes sont conservées. Pas de réparation sémantique automatique, pas de compilateur générique dans ce lot, pas de nouvelle qualification live. Prochaine épreuve : une génération libre et sa revue; inventorier les opérateurs réellement nécessaires, puis traduire et comparer leur exécution aux règles source. Le testeur doit pouvoir signaler une incompatibilité sans remplacer le contenu.

Les dix nouveaux tests du protocole concernent uniquement l'absence de contrainte mécanique prédéfinie, la capture, la distinction de statuts, la revue, la reprise et l'intégrité locale. Les dix-sept anciens tests restent inchangés. Aucun code historique de production réintroduit.

## Précision du propriétaire et correction du prompt auteur

Quentin rappelle que son prompt initial ne laissait pas les règles indéterminées : il imposait des contraintes de construction et de consistance, pas un mécanisme de résolution particulier. La PR intègre cette distinction dans le premier prompt : famille libre dans D20/D100/D6 (choix explicites prioritaires), simplicité/reproductibilité, utilisation générale active/passive, relations formelles et ordre, un choix par liste de création, somme initiale fixée des caractéristiques non nulles, talents initialisés à zéro et réserve facultative. Les structures sont retenues selon leur pertinence. Les formules, seuils, valeurs, capacités, mécanismes et univers sont inventés par l'auteur. Aucun de ces principes ne donne au validateur le droit de fabriquer une autre règle. Le test vérifie la présence des contraintes et l'absence de formule D100 imposée, non l'adoption d'une mécanique particulière. Les documents libres ne sont jamais présentés comme une mécanique qualifiée.
