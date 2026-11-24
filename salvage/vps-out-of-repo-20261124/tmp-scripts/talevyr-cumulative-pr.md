Cette PR réunit A+B+D+E sur le candidat E déjà qualifié, pour intégration dans main sans déploiement.

- A : une horloge d'acquisition pleine ne clôt plus favorablement l'objectif sans possession canonique établie; XP d'action conservée, prime de clôture refusée.
- B : séparation RPG/workbench au démarrage, retrait des routes GraphWrite génériques en RPG, capacités sur les lectures/écritures/flux/mémoires de campagne et autorité admin pour les bibliothèques partagées.
- D : checkpoints validés persistés avant les étapes suivantes et conservés lors de la récupération fournisseur; issue incertaine explicite pour un appel interrompu sans résultat enregistré.
- E : confiance canonique établie conservée face à guarded/strained; hostilité explicite et confiance négative prioritaires. Recette de fiche, vécu avec audience, prêt/don et consommation après reprise.

Provenance : main 4575aca → B/J b6536cb (correctif A d0dfb11 intégré comme 1ddd1f5) → D fef6c5de53b824015015ff0a523bad84d4cc0066 → E. PR sources : #3 (A), #4 (B), #5 (D); cette PR #6 est l'unique voie cumulative. La précision documentaire finale A est reprise. Les branches sources sont préservées.

Contenu qualifié : application et recettes identiques au SHA testé 0e77795d864062fa9c586899b4d6af7e2324884c. Le delta ea3646e → fef6c5d est documentaire/artefacts uniquement. Main n'a pas avancé, aucun conflit d'intégration. Relecture finale : 6bacb30, ajout de tests/documentation uniquement.

Validation réutilisée : A 1 test ciblé; B 5 tests; D recette trois processus; E six parcours et témoin de connaissance, chacun avec sauvegarde/reprise dans un nouveau processus. Nouveau contrôle issu de la revue : tests/test_integration_social_precedence.py, 5 passés (guarded/strained, hostilité de relation et du PNJ, confiance négative). Les bases/credentials sont isolés avant imports; les tests utilisent les capacités légitimes et fournisseurs simulés. Aucun nouveau parcours général nécessaire pour les ajouts documentaires et de test.

Preuves et commandes : docs/coordination/VPS_STATUS.md, qa/artifacts/vps/integration-2026-11-15/review.json, qa/artifacts/vps/lot-e/, qa/lot_d_recipe.py et qa/lot_e_recipe.py.

Contrôle avant changement de base : aucun workflow GitHub Actions ni webhook de dépôt déclaré. Main non protégé et aucun contexte requis selon l'API branches; les API protection/rulesets et check-runs ont des limites de plan/permission consignées. Fusion normale de PR uniquement, sans contournement de règle. Aucun fichier runtime, base ou secret ajouté dans le delta.

Limites : qualification synthétique ciblée; qualité fournisseur réelle, rendu navigateur et exploitation non qualifiés. Aucun déploiement, redémarrage, migration ou appel fournisseur payant. Fusion distante ne vaut pas mise en service. Prochain chantier éventuel F, hors de cette passe.
