La table et la console confondaient la position du PJ et le lieu de référence de la scène. Le web calculait les lieux côté client; la console n'affichait qu'un « Lieu ».

F expose view.locations avec la position canonique du siège, le lieu canonique de scène et le dernier passage inter-scène affichable (cadre lastTransition avec publicText non vide; pas le dernier déplacement). Null reste inconnu; recorded distingue passage absent et passage au lieu inconnu. Le champ historique state.scene reste compatible avec ses anciens consommateurs. Les autres sièges ne publient pas leur currentLocation privé dans les fiches projetées.

Les deux clients consomment ce contrat. Le web masque l'ancienne projection au changement d'identité et ignore les réponses tardives de l'ancien siège. Aucun changement du moteur de déplacement.

Reprise sélective de la PR #2, fa833b28362978e21e09b0a6db16b6fc0547b9d7 : séparation des libellés et styles; quatre cas de lieux adaptés au contrat partagé. Son ancien calcul client est remplacé; ses captures ne qualifient pas F et ne sont pas importées. Branche source préservée. Cette PR remplace #2 et cible main actuel A+B+D+E.

Contenu testé : 42213f09b1e9674fed22a0591823b62269d062b6; base 229307f4cd907816d56d25e4f5115563a8e35db7.

Validation : recette qa/lot_f_recipe.py sur serveur RPG HTTP isolé, console CLI réelle /voir, Chromium et DOM servis; trois lieux distincts, inconnus/absence, deux sièges/capacités, réponse Alice retenue pendant reconnexion Bob, déplacement accepté/refusé, simple mention narrative, sauvegarde/load-slot après nouveau processus. État SQLite idle strictement identique, aucun appel fournisseur de lecture. 21 tests JS liés aux lieux/brouillon/jets/double soumission; A ciblé 1 passé, B 5 passés. Origine des modules contrôlée et bases/credentials isolés avant import.

Commande VPS : `/tmp/talevyr-test-venv/bin/python qa/lot_f_recipe.py /tmp/talevyr-f-repertoire-neuf` (réutilise le Chromium/Playwright déjà installé sous /tmp, aucune installation).

Preuves : qa/artifacts/vps/lot-f/CONTRACT.md, result.json, avant/après console, captures bureau et logs. Contrôle visuel bureau court effectué; mobile non qualifié. Fournisseurs simulés, aucune qualité narrative réelle revendiquée.

Zéro appel payant, aucun déploiement, redémarrage du service ou migration de production. Prochaine priorité après fusion : qualification bornée de l'exploitation, puis fournisseur réel avec budget établi; hors de cette passe.
