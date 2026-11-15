Contrat défini avant modification du rendu — profil RPG.

- Position du PJ : currentLocation du personnage lié à la capacité/au siège autorisé, sans repli sur la scène. Valeur absente = null / « Position inconnue ».
- Lieu de la scène : scene.location canonique avant l'adaptation historique de state.scene à l'acteur. La projection de continuité est construite sur cet état canonique. Le champ historique actor-scoped state.scene.location est conservé pour ses anciens consommateurs.
- Dernier passage inter-scène : dernier cadre enregistré dans worldContinuityRuntime.lastTransition avec publicText non vide, affichable à ce siège. Ce cadre est créé par une transition de scène; ni le dernier déplacement, ni le dernier texte de narration. Son locationName est un instantané historique. recorded=false signifie aucun passage affichable; recorded=true et location=null signifie passage enregistré, lieu inconnu.

Nouveau contrat commun view.locations : playerLocation, sceneLocation et lastPassage {recorded, location, text}. Web et console consomment exclusivement ces trois champs pour leurs libellés de lieux, sans analyse narrative ni repli implicite. Les positions d'autres sièges ne font pas partie de ce contrat et ne sont pas publiées dans leurs fiches projetées.

Recette : trois lieux distincts; position absente; passage absent/inconnu; mouvement canonique accepté et refusé; narration sans effet; deux capacités de sièges avec positions privées distinctes; réponse tardive au changement de siège; sauvegarde/load-slot puis nouveau processus. Une lecture idle ne doit changer ni position, ni tour, ni état persistant et ne doit appeler aucun fournisseur.

Provenance PR #2 fa833b28362978e21e09b0a6db16b6fc0547b9d7 : séparation des libellés table.js/table-ui.js et style des lieux réutilisés/adaptés; extraction locale des lieux remplacée par view.locations. Captures historiques non reprises comme preuve de F. La PR #2 source reste préservée jusqu'à absorption du lot F.
