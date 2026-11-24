# Talevyr — lot 13 : console et serveurs dédiés

Commencez par **[LIRE_D_ABORD_LOT13.md](LIRE_D_ABORD_LOT13.md)**. Cette livraison complète conserve le jeu du lot 12 et ajoute un client console et une configuration de serveurs Linux dédiés. Le déploiement distant n’a pas encore été exécuté.

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

- [Exploitation des serveurs dédiés](deploy/server/README.md)
- [Client console](docs/console_lot13.md)
- [Historique : corrections, vérifications et limites du lot 12](TALEVYR_UI_LOT12.md)
- [Historique : scénario, dialogue et personnages du lot 11](TALEVYR_UI_LOT11.md)
- [Historique : jeu, table et connaissances du lot 10](TALEVYR_UI_LOT10.md)
- [Historique : connexion IA et mode simple du lot 9](TALEVYR_UI_LOT9.md)
- [Fonctionnalités de table conservées du lot 8](TALEVYR_UI_LOT8.md)
- [Audit des mécanismes du MJ déjà présents](docs/lot5_audit_mj_et_roles_ia.md)
- [Contrat des fiches de personnages](docs/lot5_character_templates.md)
- Vérifications actuelles : `qa/artifacts/lot13/results.json` et `qa/artifacts/lot13/deployment-checks.json`. Les comptes rendus des autres dossiers concernent les lots antérieurs.

Application complète fondée sur le lot 12 livré / Graphwrite-RPG v297. Aucun patch ni ancienne sauvegarde requis. Les dépendances Python restent à installer au premier lancement. Le lanceur local reste disponible ; les serveurs dédiés utilisent le dossier deploy/server. Les documents des lots précédents décrivent leur état historique.
