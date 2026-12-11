# Lot 90 — Autorité créative et non-contamination

Base : 958e28d4e26eefd8e981f22d273371898347bc14, fusion du rapport #89. La table veut des garanties reproductibles d'originalité et de cohérence, non une fiction imposée. L'originalité sémantique n'est pas prouvée par un test de chaîne de caractères.

## Inventaire initial et décisions

| Chemin | Décision |
|---|---|
| launch_game_generation._genre_specific_launch_scenario | Garder comme bootstrap/option procédurale explicite; ne pas en faire une autorité de création riche. Audit de matérialisation restant. |
| engine._world_foundry_prompt_bundle | Contexte mondial dédié, pas de scène ni de dossier GM. |
| engine._creative_critique_prompt_bundle / role_context | Système critique indépendant; proposition complète distincte des contraintes; révision libre des suggestions. |
| creation_handoff.generation_context | Projection world_only sans focus de scénario; projection normale inchangée. |
| narrative_focus.authoring_request | Retirer composant scénario et biographies/builds de prévisualisation; garder lieux et personnages auteur identifiés. |
| narrative_focus.generation_brief | Axes facultatifs, pas de noms d'intrigues même dans les interdictions. |
| deterministic_outcomes, régie et social | Lot ultérieur : découpler résultat mécanique, décision de prise de parole et formulation; ne pas changer les règles ici. |

## Recette

La recette riche 83 existante est étendue : injecter un marqueur fictif dans une copie de la scène, des données préparées et du prompt GM, vérifier son absence des véritables requêtes de fonderie/critique et la présence du brief auteur. La chaîne réelle continue jusqu'à ouverture, jeu et restauration avec les réponses scriptées existantes. Ajouter un contrôle du frame et de la non-mutation, avec mode bibliothèque préservé. Aucun test antérieur retiré.

## Limites

Ce lot ne prouve ni la diversité sémantique ni l'absence de contamination à travers tous les producteurs du canon. Les tests de sortie réelle et les comparaisons entre graines restent nécessaires. L'admission contextuelle générale (y compris les propositions de critique longues) est le lot 91; les plafonds financiers restent inchangés. Aucun appel payant ni déploiement. CI requise.

## Correctif de qualification navigateur

CI 48702944233 : audit-regressions et browser-rich-transport verts; browser-world-play échoue au sous-processus de vérification des quatre constructeurs (ligne 7), après publication, deux fiches et ouverture valides. L'assertion historique imposait une égalité complète des quatre projections. Le lot 90 introduit intentionnellement une projection world_only sans focus narratif, donc cette égalité n'est plus le contrat. La recette vérifie séparément l'égalité de la projection fonderie, l'identité de toutes les autres données (canon et règles), la provenance et les compteurs géographiques dans les deux projections, l'indépendance par rapport à une modification de scène et l'égalité inchangée des trois autres rôles. Le voyage, le jeu et la restauration restent exigés. Aucun changement fonctionnel de production dans ce correctif; requalification CI requise.
