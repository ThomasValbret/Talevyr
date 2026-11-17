# Exploitation de la nouvelle bêta uniquement

Ne pas employer ces commandes contre talevyr.service ou les anciennes campagnes. Portail18130loopback, moteurs Unix privés, Caddy dédié. Pas de clé copiée, sorties moteurs bloquées. Dépendances Python3.14.4 : requirements-portal.lock pour le portail, requirements.lock dans l’image. Venv installé à sa place finale `/opt/talevyr-beta-env`, distinct de production.

## État qualifié

Release6636788bc567df5bce67db436a20ab1ec6a5e291 sous `/opt/talevyr-beta-releases/6636788bc567df5bce67db436a20ab1ec6a5e291`; image approuvée exacte dans `/etc/talevyr-beta/approved-image.json`, root-only directory. Contrôle d’accès `/var/lib/talevyr-beta/control.sqlite`; owner-id requis; code Quentin root-only séparé. Données `/var/lib/talevyr-beta-spaces/UUID/data`, socket `/run/engine.sock`, secret bridge privé distinct. Ne jamais servir ces répertoires en statique.

```sh
cd /opt/talevyr-beta-releases/6636788bc567df5bce67db436a20ab1ec6a5e291
sudo /opt/talevyr-beta-env/bin/python -m beta.preflight
curl --fail https://talevyr.intelmusic.tech/healthz
systemctl status talevyr-beta.service talevyr-beta-controller.timer
```

Préflight exige owner binding réel, DB intégrité, PID réellement systemd, cwd figé, empreintes des modules du processus, SHA et image approuvée. Un simple healthz n’est pas un contrôle suffisant. Le premier préflight a précédé Caddy; absence/invalidité du propriétaire bloque aussi chaque requête applicative. Le contrôleur refuse une image dérivante sans remplacement root explicite.

## Sauvegarde

Script root `deploy/beta/backup.py`, livré et essayé dans cette passe. Suspend uniquement contrôleur/portail/moteurs bêta étiquetés, prend les SQLite par API backup, copie les autres données sans suivre de symlinks, vérifie une restauration SQL distincte, reprend les services dans finally. Prévoir une courte indisponibilité de la bêta; aucune production historique touchée. Toute erreur garde les sources et doit être examinée avant restauration.

Jeu final : `/var/backups/talevyr/prompt13/sealed-20261116T185607Z`,36fichiers,184979547octets, manifeste SHA256 `455c13d9bb6c2e8cae2e2bbe63817287790cbe65b9c2fe84432a5a5d93329ddb`. Copie de vérification `/var/lib/talevyr-beta-restore-check/20261116T185607Z`, toutes les SQLite intégritéok. Arrêt/démarrage mesuré2,086s, pas une garantie de délai ni une sauvegarde hors hôte. Les lancements sur volumes conservés et restaurations fictionnelles ont été essayés; pas de simulation de perte complète d’hôte.

Le manifeste et les sauvegardes complets contiennent des accès : root-only, hors Git. Conserver les autorisations actuelles lors d’une reprise de fiction. Une restauration globale de control.sqlite pourrait réactiver d’anciens droits : ne jamais la confondre avec le bouton Reprendre ni l’exécuter automatiquement après retour de code.

## Mise à jour contrôlée

Depuis un worktree de lot propre et relu : créer une archive Git du SHA qualifié sous `/opt/talevyr-beta-releases/SHA`, écrire ce SHA dans `.release-sha`, construire depuis cette archive avec `deploy/beta/Dockerfile`, relever l’ID immuable avec `docker image inspect`. Ne pas construire depuis un checkout sale. Répertoires root-owned, non modifiables par le service. Construire le venv une seule fois à son emplacement final; ne pas déplacer un venv copié. Rejouer sauvegarde avant remplacement, puis utiliser `deploy/beta/install.py SHA sha256:IMAGE` depuis la release avec l’environnement final.

L’installateur vérifie le SHA embarqué dans l’image, garde l’ancien lancement sous `/var/backups/talevyr/prompt13/update-DATE`, ne touche que les unités bêta et les conteneurs portant nos UUID/labels et conserve leurs volumes. `--publish` est l’option d’ajout initial : préflight avant Caddy, validation du fichier candidat, aucune substitution d’hôte existant; ne pas employer cet indicateur pour écraser une configuration déjà changée. Contrôleur timer toutes3s, états queued/provisioning/ready/failed; Reprendre retente sans volume neuf. Toute erreur d’installateur interrompt la publication; vérifier l’état effectivement servi, ne pas annoncer la nouvelle version seulement à partir d’une variable.

## Retour

Un retour de code garde **les bases actuelles**, les appartenances et sessions actuelles. Repli qualifié22745c8e188c89fb41a8aa15991f6d66ad63fbfd, image `sha256:0bc72224820fbd33342a0d21f377812a10cd188a3766704acd91313a5d74c360` : mêmes schémas, jeu, autorisations et rendu de coûts, mais correction de récupération des comptes préparés absente. Il conserve l’accès par activation normale; ne pas l’utiliser pour prétendre réparer un défaut de ce chemin de récupération ou un défaut moteur commun.

Après sauvegarde et vérification du défaut, le retour de code seul emploie l’installateur de cette release, avec ces deux identifiants exacts. Les volumes et le contrôle d’accès courant sont conservés. Le remplacement de code/conteneur conservant ces données a été répété entre les versions de cette passe; pas de restauration ancienne automatique. Préférer la maintenance du seul hôte bêta si le défaut touche un backend commun. Les anciennes releases/images restent présentes; aucun retour vers l’ancienne production pour jouer.

Pour retirer la publication initiale, préserver le Caddyfile courant, retirer seulement le bloc `talevyr.intelmusic.tech` correspondant exactement à `Caddyfile.fragment`, puis `caddy validate` et `systemctl reload caddy`. Ne pas recopier aveuglément un ancien fichier complet si d’autres hôtes ont changé. Sauvegardes de configuration : `Caddyfile.before-beta` et `Caddyfile.before-security` dans `/var/backups/talevyr/prompt13`. La protection locale du propriétaire historique doit rester, même si le nouveau portail est retiré.

En cas de corruption nécessitant restauration de données : fermer uniquement la bêta, arrêter ses producteurs, sauvegarder l’état postérieur avant tout remplacement et décider explicitement des pertes de comptes/permissions/écritures postérieures. Les anciens snapshots ne sont jamais restaurés automatiquement. Conserver les secrets par canal privé; ne pas les coller dans un shell partagé, Git ou une URL.

## Lot16 — réception et consommation durables

Les contributions sont dans `control.sqlite`, hors sauvegardes de fiction. `talevyr-beta-contributions.service` consomme les entrées sous l’exclusion de partie existante; il ne possède ni socket Docker ni capacité de choisir une clé fournisseur. Une simple consultation ne déclenche aucun traitement. Son identité réelle (PID, cwd figé, modules) est contrôlée par le préflight; démarrer un processus n’atteste pas sa disponibilité.

L’outillage16 stoppe ce consommateur **avant** le transport et les moteurs pour la sauvegarde/bascule. Sauvegarde reprend moteurs/portail puis consommateur et timer, chaque reprise indépendamment. Installation démarre le consommateur sous maintenance : le marqueur empêche toute nouvelle admission à l’exécution. Seul le préflight strict permet la réouverture. Les slots fictionnels ne restaurent pas les contributions, appartenances ou engagements financiers.

Après crash, une contribution `received/waiting` sans engagement peut continuer. Une contribution `dispatching/uncertain` ne reçoit jamais une nouvelle enveloppe : le consommateur consulte le reçu natif en lecture seule. `completed` permet la réconciliation; `running/abandoned/not_recorded` reste incertain et conserve son attribution, sans réémission ni effacement de réserve. Le doute peut bloquer les mutations de la partie concernée selon13.1; les autres parties restent utilisables. Ne pas supprimer les lignes ni restaurer un ancien contrôle pour débloquer.

Le code de retour choisi doit comprendre ces intentions et les conserver; revenir à un lecteur15 ne constitue pas une consommation qualifiée des entrées16. Préférer maintenance + candidat correctif conservant les bases actuelles. Aucune restauration automatique d’anciens droits, fiction ou registre financier.
