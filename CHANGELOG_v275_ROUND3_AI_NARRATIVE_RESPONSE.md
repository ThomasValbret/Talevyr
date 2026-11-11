# v275 — Round 3 et réponse narrative des PJ IA

Le corridor solo renforcé couvre désormais :

- un joueur humain ;
- deux PJ IA (`Bram`, `Sable`) ;
- un MJ IA fournisseur ;
- deux rotations complètes ;
- quatre actions de PJ IA reliées au texte/action humain du round courant ;
- retour réel à l'humain au début du troisième round.

Corrections principales :

- préservation de la valeur valide `turnCursor = 0` au bouclage ;
- choix d'une action IA compatible avec les actions légales de sa fiche ;
- contexte public et filtré injecté au `companion_director` ;
- typage des actions IA en `ai_turn_action` dans l'historique et
  `tableNarrative` ;
- résolution des demandes de jets publics appartenant au PJ IA automatisé ;
- maintien explicite du choix humain lorsqu'une fenêtre de réaction s'ouvre.

Validation réalisée dans l'environnement disponible :

- compilation Python du produit : succès ;
- test de régression v275 via runner léger : `2 passed` ;
- contrats statiques v274 : `2 passed` ;
- probe du bouclage d'initiative : succès ;
- corridor moteur : round 3, curseur 0, humain actif, quatre actions IA, aucun
  jet en attente, scène toujours active.

La porte pytest/FastAPI complète n'a pas été rejouée dans cet environnement
nettoyé, car ses dépendances n'y sont plus installées. Le test v275 est inclus
automatiquement dans `qa/run_jdr_release_gate.sh` dès exécution dans
l'environnement projet normal.
