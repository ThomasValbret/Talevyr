# Lot 96 — Relations et transitions d'état après création libre

Base main 8718b7ed144605a411537b438f7798b6b3d1626c, lots 94 et 95 fusionnés, CI #95 verte.
Source Luna : [raw-rules.json](https://github.com/ThomasValbret/Talevyr/blob/283f88a9bf09072fc4fe2a1a52fa88ff5543dab5/docs/qa/rapport-qualif-2026-12-10/suite-prompts-live-20261211/traces/raw-rules.json). Les clauses et données de l'extrait sont transcrites dans le test. Le périmètre couvre uniquement Atelier et Terrain, pas toutes les formations; le témoin utilise des talents denses initialisés explicitement à zéro. Le choix de représentation des arguments appartient à la traduction, pas au prompt auteur.

| Témoin | Attendu |
|---|---|
| Attribut Esprit déjà 5, talent Mécanique déjà 3, formation Atelier | restent à 5 et 3, points excédentaires perdus |
| Formation Terrain, Adresse 2, Discrétion 0 | deviennent 3 et 1 |
| Allocation initiale incorrecte | aucun changement d'état |
| Objet synthétique : prérequis, charges, jauge | application ou refus conforme à sa source |
| Refus tardif après deux écritures | retour intégral à l'état initial |

Le cas d'objet est synthétique. Ne pas attribuer ces règles à Luna: sa proposition d'objets laisse des décisions au MJ. Ses jauges et ambiguïtés critiques ne sont pas tranchées ici. Aucun modèle réel n'a été appelé.

## Engrenages

Le lot ajoute une capacité technique de traduction : données structurées, opérateurs purs, transitions ordonnées, garde, retour atomique et oracle complet. Réutilise les opérateurs scalaires, empreintes et contrôles du lot 95. Pas de nouveau système de règles par défaut, pas de modification des prompts libres. La politique de commit d'un effet est une frontière technique, pas une décision fictionnelle. Les éventuels mécanismes non représentables restent des omissions/limites du banc.

Le raccordement à character_rules.py, runtime_kernel.py, canonical_consequences.py, temporal_memory.py et aux droits de table reste à instruire, conformément au catalogue #92. Ce banc ne valide ni une partie complète, ni une allocation quelconque pour tous les systèmes, ni une équivalence sémantique globale. Les oracles sont manuels; leur provenance n'est pas une attestation indépendante de fournisseur. Douze tests nouveaux hors ligne; CI normale inchangée. Aucun test de récupération réactivé.
