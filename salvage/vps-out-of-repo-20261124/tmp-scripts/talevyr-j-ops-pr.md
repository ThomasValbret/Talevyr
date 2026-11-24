Prépare la bascule du VPS sans remplacer le service actif. La release applicative reste épinglée sur a01c4d9140fff3d9e6b718f477be28db13cf4400; le repli identifié est 229307f4cd907816d56d25e4f5115563a8e35db7. Aucun moteur ni contrat applicatif A–F modifié.

Les outils produisent une sauvegarde SQLite en ligne et les copies annexes privées, vérifient/restaurent un jeu neuf, construisent une release + venv final depuis des roues/version verrouillées, et démarrent le vrai main.app via une factory contrôlée. Le processus servant atteste ses fichiers et modules en privé. Profil RPG, un worker, code RO, chemins de données séparés et fournisseurs/sorties bloqués.

Procédure systemd répétée sur données restaurées : stage sur port loopback séparé; validation des accès, données, ressources et identité; publication de recette; repli de code sur données post-candidat; puis préservation postérieure et restauration vers un nouveau répertoire. Contrôle 75→120, repli 120, restauration 75. Aucun retour sans perte promis par la restauration. Les 85 capacités originales restent inchangées. Administration active non initialisée : bootstrap/login normaux et idempotents testés sur copie, aucun reset production.

Validation : tests/test_vps_release_tools.py, 3 passés (WAL engagé sans checkpoint source, intégrité immuable sans sidecars, altération rejetée, faux quiescent refusé). Recettes réelles HTTP/systemd sur copie : campagne restaurée, identifiants/biographies/positions/tour conservés, view.locations, accès hôte et joueur légitimes, refus visiteur/inter-campagne, commande idempotente, sauvegarde/restart/load-slot, repli et restauration. Schéma SQL identique avant/après. Aucun replay général A–F.

Scripts fonctionnels testés au SHA 941158e7c4a30158d46ea3432b701476f0ccb660; changements suivants documentation/preuves uniquement. Originaux du service vivant restent non attestables, sans injection ni restart; les deux releases neuves ont des identités de processus vérifiées. Le service actif est inchangé (PID 2944223, NRestarts=0), 11 campagnes/85 capacités, zéro commande J dans sa DB.

Runbook : deploy/vps/RUNBOOK.md. Plan et outils privés préparés sur VPS : /var/lib/talevyr-j-20261115/production-plan.json et /opt/talevyr-operations/j20261115-qualified/. Les données, secrets et manifestes complets restent hors Git. Preuves expurgées : qa/artifacts/vps/lot-j-ops/.

Limites : code backend vivant exact inconnu, aucun raccordement public indirect à Talevyr attesté (listener local inchangé et tunnel qualifié), sauvegarde locale sans protection contre perte du VPS, fournisseurs réels non qualifiés. Estimation d'interruption 30–90 s + validation humaine, mesures de copie distinctes.

Fusion de ces outils ne déclenche aucune bascule : aucune modification de talevyr.service, proxy, administration ou données de production, aucun fournisseur payant. La bascule et le budget fournisseur restent des décisions ultérieures.
