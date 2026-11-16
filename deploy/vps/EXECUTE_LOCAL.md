# Exécution locale du 16 novembre

`execute_local.py` enveloppe le switch figé du lot J sans modifier l'application ni ses scripts. Il vérifie le manifeste, prend un verrou exclusif non bloquant dans le répertoire work du plan et ajoute `PrivateNetwork=yes` à la seule unité transitoire de stage. Le contrôleur entre dans cet espace pour l'ensemble du probe, y compris configure/login, puis revient au réseau hôte. La publication reste sur le listener préparé 127.0.0.1:8000. Aucune modification du proxy ou du pare-feu.

Le PID systemd peut être visible avant la création de son réseau privé : le contrôleur attend un inode réseau distinct avant toute connexion. Validation sur copie : stage complet, hôte incapable de joindre le stage, namespaces distincts, bootstrap normal, publication et refus d'un second contrôleur concurrent. Deux échecs de développement conservés dans le rapport : appel admin initialement hors namespace, puis course sur création du namespace; tous deux avant toute suspension production.

Commande de production : même plan et mêmes opérations du runbook, en invoquant ce contrôleur à la place de switch.py. Pas de `--control` en production. Le port de stage privé ne peut pas être visé par le tunnel hôte durant le bootstrap. Après publication, le tunnel vise 8000.

Le contrôleur refuse aussi une sauvegarde quiescente si un des fichiers sources persistants est encore ouvert par un processus. Ce contrôle complète l'arrêt du service exigé par l'outil figé; aucun producteur annexe Talevyr n'a été identifié. Les services des autres applications restent inchangés.

## État réellement publié

Le 16 novembre à 12:13 UTC, `stage --execute --production` puis `publish --execute --production` ont réussi avec le plan privé préparé. Release a01c4d9, profil RPG, offline=true, un worker root; aucun ancien checkout utilisé pour les modules. Administrateur propriétaire initialisé normalement une seule fois dans le stage privé; connexions suivantes sans bootstrap. L'identité propriétaire du produit est fondée sur le mot de passe, sans nouveau nom de compte inventé.

Outils exécutés : contrôleur et vérificateur au commit `5c41cb907b25d5b35c90f1b984fb122a062beaaf`, script figé d'origine au commit `28474accae8a061fd1812a8610d120c00ebcadfb`. Main documentaire de départ `6644ded22ecd165f1ee07b6a4cd2ae54228ab124`. Application inchangée a01c4d9.

Sauvegarde fraîche : `/var/backups/talevyr/j-20261115/final-cutover`, créée le 16 novembre à 12:13:11.460701 UTC, 22 fichiers; restauration/intégrité/empreintes vérifiées. Les sources antérieures sont conservées. Les données servies sont désormais `/var/lib/talevyr/production-v2/`; configuration `/etc/talevyr/release.json`; surcharge `/etc/systemd/system/talevyr.service.d/90-qualified-release.conf`. L'unité de base antérieure reste byte-identique à sa sauvegarde. Stage arrêté.

Indisponibilité HTTP observée (sondage 50 ms, incertitude liée aux requêtes) : 12:13:09.389081 → 12:13:18.846181 UTC, soit 9.457100 s. Contrôles complets terminés à 12:13:19.754657. Observation ensuite jusqu'à 12:14:20.639401 : même PID 235259, aucun redémarrage, aucune erreur pertinente ni trace de tentative fournisseur dans les journaux. Ce relevé ne prétend pas mesurer la facturation externe; les adaptateurs et connexions sortantes sont bloqués dans le processus servant.

Les 11 campagnes ont gardé leurs états JSON (aucune clé changée), acteurs, biographies, positions, tours et révisions. Les 85 capacités d'origine sont conservées; leur last_used_at peut être actualisé par l'authentification. Cinq capacités opérateur normales ont été émises par les probes. Les 90 commandes métier préexistantes sont byte-identiques en lecture SQL; aucune commande métier ajoutée, aucun réglage de contrôle joué. Le token joueur utilisé avait été réellement émis avant la bascule, retrouvé dans l'historique opérateur privé, puis vérifié contre son hash et sa revendication de siège; aucune émission interne ni usurpation de siège.

## Accès de Quentin

Depuis son poste ayant l'accès SSH root au VPS :

```bash
ssh -N -L 8765:127.0.0.1:8000 root@srv2084640.hstgr.cloud
```

Ouvrir `http://127.0.0.1:8765/play`. Pour récupérer le mot de passe propriétaire sans le mettre dans une URL ou le rapport, transférer le fichier privé depuis son poste :

```bash
umask 077
scp root@srv2084640.hstgr.cloud:/etc/talevyr/admin-password ./talevyr-admin-password
chmod 600 ./talevyr-admin-password
```

Le fichier serveur reste root:root 0600. Le login propriétaire normal a été testé; aucun délégué créé. Le chemin Internet indirect reste non qualifié, aucune modification DNS/proxy/pare-feu effectuée. La publication locale ne vaut pas qualification publique.

## Repli ultérieur

Le code b01783d et ses dépendances restent disponibles, ainsi que le plan et le jeu final. Le repli conservant les données récentes utilise :

```bash
python3 /opt/talevyr-operations/prompt10-20261116/execute_local.py /var/lib/talevyr-j-20261115/production-plan.json rollback-code --execute --production
```

Cette commande n'a pas été nécessaire en production. Le backend commun ne serait pas réparé par ce repli. Une restauration ancienne après réouverture exige une décision explicite sur les écritures légitimes postérieures; aucune restauration automatique n'est programmée. Les tâches et fournisseurs restent bloqués; ne pas enlever offline dans cette passe.
