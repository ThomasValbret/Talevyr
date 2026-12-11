# Lot 95 — Banc d'équivalence ciblée après création libre

Base de travail : tête de la PR #94 0242ebbd870ec102e8e36d05bcb8aa212bf751f1. Cette PR descend de #94 et cible main pour la CI. Fusionner #94 avant #95 : le diff inclut temporairement les deux lots. Aucun changement de prompt auteur, ni du protocole v1/v2, ni du moteur de production.

Source : [rapport live](https://github.com/ThomasValbret/Talevyr/tree/283f88a9bf09072fc4fe2a1a52fa88ff5543dab5/docs/qa/rapport-qualif-2026-12-10/suite-prompts-live-20261211), traces/raw-rules.json. Le premier témoin reprend exactement des clauses de résolution et création, dans un extrait explicitement partiel. Les cas attendus ont été calculés manuellement à partir de ces clauses, pas générés par l'interpréteur.

| Clause | Contre-épreuve | Valeur attendue |
|---|---|---:|
| 10A+5T+M | A=4,T=3,M=-20 | 35 |
| Borne basse | A=1,T=0,M=-40 | 5 |
| Borne haute | A=5,T=3,M=50 | 95 |
| Sans talent | A=3,T=0,M=0 | 30 |

L'ancien calcul A+T+M donne 5 au lieu de 35. La prose fixe la réussite critique à 01–05 alors que les données portent critical_divisor=5. Ne pas résoudre cette contradiction sans l'auteur. Le plafond de bonus n'est pas testé ici. Les tests sont des contre-épreuves de traduction, non des tests de créativité. Une seconde règle synthétique sans D100 démontre l'indépendance de la famille de dés.

## Autorité

Auteur libre → traduction candidate (source exacte, périmètre, omissions) → oracle indépendant (même source, cas attendus) → comparaison pure → correction de la traduction ou question à l'auteur. Les expressions sont une capacité de traduction du banc, pas une contrainte de conception. Si le banc ne peut pas représenter un mécanisme, le statut unsupported ne juge pas la validité de ce jeu. Un résultat probes_passed signifie uniquement que les cas exercés concordent. Les sources ne sont jamais modifiées. Les assertions sont bornées et les opérateurs non reconnus refusés, même dans une branche non parcourue.

## Limites

Douze tests nouveaux hors ligne; tests de lot94 conservés. Pas d'appel indépendant nouveau, pas de validation globale des livres, pas d'exécution de fiches, inventaire, jauges, événements ou parole. L'oracle manuel des fixtures n'est pas une preuve de l'indépendance effective de deux LLM; leurs prompts sont séparés. Une traduction peut citer une clause sans être exhaustive ni sémantiquement fidèle; des cas supplémentaires et une revue de l'auteur restent nécessaires. Prochaine étape : exercer sur de nouveaux documents libres et étendre les opérateurs selon les besoins réellement observés, puis raccorder les effets canoniques.
