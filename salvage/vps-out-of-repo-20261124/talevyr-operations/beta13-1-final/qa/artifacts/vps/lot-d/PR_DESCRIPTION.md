La reprise de préparation invalidait des étapes déjà réussies lors du remplacement du fournisseur. Chaque résultat validé est désormais persisté avant la prochaine étape; la récupération conserve ces checkpoints. Un appel interrompu sans résultat enregistré garde une issue incertaine et peut être répété explicitement.

Base PR : codex/lot-j-integration-2026-11-15 (dépendance A+B, aucune fusion main).

Recette reproductible : `/tmp/talevyr-test-venv/bin/python qa/lot_d_recipe.py /tmp/talevyr-d-nouveau-repertoire`

Trois processus utilisent la même base isolée : panne distribution, récupération puis interruption dans l'ouverture, reprise puis première action, rejeu idempotent, sauvegarde/reprise. Capacités émises par les handlers RPG; seul le fournisseur externe est simulé. A ciblé : 1 passé; B : 5 passés. Aucun déploiement ou appel fournisseur payant.

Limites : recette console/API en français; aucune validation visuelle navigateur ou qualité fournisseur réelle. Pas de garantie exactement une fois pour un appel dont le résultat n'a pas été enregistré. Les capacités synthétiques restent dans le répertoire privé de recette, hors Git.
