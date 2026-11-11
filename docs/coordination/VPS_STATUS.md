# État de reprise VPS Talevyr — 11 novembre 2026

## Cible et lancement

- Hôte confirmé : `srv2084640` (correspond à la cible Hostinger attendue).
- Processus avant intervention : Uvicorn manuel, PID `170900`, lancé depuis `/opt/Talevyr`, `127.0.0.1:8000`.
- Déploiement : worktree propre `/opt/Talevyr-release`, un seul worker Uvicorn, Python `/opt/Talevyr/.venv/bin/python`, port loopback 8000.
- La configuration fournisseur est conservée sous `/root/.config/talevyr/credentials.json` (mode 0600). Aucun secret n’est repris dans le dépôt.
- Données actives : `/opt/Talevyr/db/langgraph_builder.db`, pointée par `DB_PATH`. Le checkout original et ses modifications locales sont préservés.

## SHAs et sauvegarde

- SHA de départ du checkout en service : `1c39a10c6d9b4a3b0132a5bc5119f2af039578f3`.
- SHA testé : `0434dba996311086ff90f0fb7a684091fd037b09`.
- SHA déployé : `0434dba996311086ff90f0fb7a684091fd037b09`.
- SHA de première intégration du rapport : `727c4faf38ce0bc0dad0c3f364407a73e49b3184`. HEAD distant `main` vérifié ensuite : `6db18735e9778e4d247f2ea34dda118163334d4c` (documentation uniquement, sans changement applicatif).
- Sauvegarde cohérente finale : `/tmp/talevyr-predeploy-final.db`, mode 0600, `PRAGMA integrity_check = ok`, 32 927 744 octets. Une sauvegarde précédente existe aussi sous `/tmp/talevyr-predeploy-20261111.db`.
- Retour code : le checkout local original reste disponible. Retour base : la sauvegarde SQLite peut être restaurée après arrêt du seul processus Talevyr ; aucune restauration n’a été nécessaire.

## Validation et état après déploiement

- `python qa/run_lot13_checks.py` : 41 suites, 407 tests Python réussis et 79 tests JavaScript réussis, aucun échec. Dépendances de test installées dans `/tmp/talevyr-test-venv` et `/tmp/talevyr-test-node`, sans modification de l’environnement de production.
- Avant remplacement : `/healthz` et `/play` répondaient HTTP 200 sur le service existant.
- Après déploiement : `/healthz` répond HTTP 200 (`{"status":"ok","release":"lot13"}`), `/play` répond HTTP 200 ; le processus PID `641433` utilise le cwd `/opt/Talevyr-release`. L’intégrité de la base active est `ok`.
- Le premier lancement nohup s’est terminé avec son shell ; il n’est pas compté comme déploiement réussi. Le lancement persistant a ensuite été effectué et vérifié dans une session dédiée.

## Résultats fonctionnels et limites

- Les régressions couvertes incluent déplacement guidé par PNJ, absence de conséquence fictive après mutation refusée, changement de métier/scénario, sauvegardes hôte, erreurs de connexion fournisseur, compteurs et contrat de réponse du MJ. Elles sont vérifiées par tests automatisés avec fournisseurs simulés.
- Aucune partie réelle avec fournisseur IA n’a été jouée après le déploiement. Le solde fournisseur et la dépense déjà consommée sur le plafond de 10 € ne sont pas mesurables depuis l’environnement présent ; aucun appel facturable n’a été lancé. Les conséquences persistantes sur une campagne réelle, les PNJ/PJ en jeu et la qualité narrative ne sont donc pas certifiées.
- Aucune vérification visuelle navigateur/bureau/mobile n’a été effectuée durant cette reprise. Les tests DOM ne sont pas assimilés à une inspection visuelle.
- Aucun changement applicatif nouveau n’a été ajouté au correctif existant. Le dépôt était sale (plus de 1 500 entrées locales) ; aucune modification locale n’a été écrasée.

## État final

- Talevyr est actif sur `127.0.0.1:8000` depuis `/opt/Talevyr-release`, avec la base existante et les credentials fournisseur conservés.
- Tests automatisés : réussis. Déploiement et requêtes HTTP après redémarrage : réussis.
- Recette réelle IA/scénario, vérification visuelle et confirmation de la supervision après fermeture de la session de lancement : restent à faire. Ne pas annoncer une validation narrative complète avant ces contrôles.
