# Talevyr VPS — release qualifiée et bascule différée

**État au 16 novembre 2026 : bascule locale exécutée et contrôlée.** Le service
sert a01c4d9 depuis `/var/lib/talevyr/production-v2`, PID 235259 au relevé final.
La sauvegarde finale est `final-cutover/`. Ne pas rejouer `stage` sur ces
répertoires existants. Les sections ci-dessous conservent la préparation
historique; voir `EXECUTE_LOCAL.md` et la preuve `prompt10-20261116/result.json`.
Pour tout repli ultérieur, invoquer
`/opt/talevyr-operations/prompt10-20261116/execute_local.py` à la place du
`switch.py` ci-dessous, avec le même plan et les mêmes options : le stage est
désormais dans un espace réseau privé, accessible aux seuls probes du contrôleur.
Après réouverture, aucune restauration ancienne automatique : préserver les
données postérieures et décider explicitement de toute perte d'écritures.

Cette procédure est préparée et répétée sur copies. **Ne pas exécuter les opérations production durant la passe de préparation.** La release applicative est `a01c4d9140fff3d9e6b718f477be28db13cf4400`; le repli est `b01783db6bcdd07b6d3d269c9b5e7764325eddb1` (A+B+D+E et backend F, avant le dernier libellé web d’absence de passage). Ce repli est reconstructible et essayé : il ne prétend pas reproduire le backend encore en mémoire depuis le 12 novembre.

## Emplacements effectifs

- Candidat : `/opt/talevyr-releases/a01c4d9-j20261115/{app,venv,manifest.json,source.tar}`.
- Repli : `/opt/talevyr-releases/b01783d-j20261115/{app,venv,manifest.json,source.tar}`.
- Scripts figés : `/opt/talevyr-operations/j20261115-f-safe/` (manifestes de scripts et SHA Git associés).
- Roues : `/opt/talevyr-releases/wheels-20261115/`; versions résolues dans `requirements-20261115.lock` et chaque `resolved.lock`. Python 3.14.4, versions du venv actif reproduites dans les **nouveaux** environnements à leur emplacement final, aucun déplacement/copier-coller de venv.
- Plan production privé : `/var/lib/talevyr-j-20261115/production-plan.json`.
- Sources actives : `/opt/Talevyr/db/langgraph_builder.db`, fichiers voisins `_play_*.json` lorsqu'ils existent, `/root/.config/talevyr/`, bibliothèque utilisateur du checkout release lorsqu'elle existe, `/opt/Talevyr-release/artifact_registry/`.
- Sauvegardes : `/var/backups/talevyr/j-20261115/`. Jeu initial cohérent SQLite : `online-preparation-sealed/`. Le premier jeu `online-preparation/` reste conservé avec ses fichiers auxiliaires de lecture ; il n'est pas le jeu scellé de restauration.
- Données après future bascule : `/var/lib/talevyr/production-v2/`. Configuration future : `/etc/talevyr/release.json`. Aucun de ces chemins n'est sélectionné par le service actif durant cette passe.

Les ensembles incluent DB (mémoire, commandes, capacités, campagnes), administration et état serveur voisins de la DB, clés/réglages hôte, contenus personnalisés et registre. Le code provient de Git. L'unité active et Caddyfile sont préservés séparément sous `active-launch/`; le routage/certificats ne sont pas remplacés. La sauvegarde sur ce VPS ne couvre pas sa perte : copie hors hôte protégée reste une responsabilité distincte.

## Identité et confinement

`release_runtime:create_app` vérifie les empreintes du code attendu via son manifeste, du lanceur et les versions des dépendances; l’archive source est empreintée et contrôlée séparément pendant la préparation; importe ensuite le vrai `main.app` et atteste les modules dans **le processus Uvicorn qui sert**. Un worker, profil RPG obligatoire, données configurées avant imports. Les racines de bibliothèque/rosters/registre sont configurées avant main, sans modifier le moteur ou les contrôles B. Aucun module applicatif ne renvoie vers les checkouts modifiables.

L'identité complète est écrite en mode privé dans `<data>/identity.json`, pas publiée par HTTP; son PID doit correspondre à `systemctl show ... -p MainPID`. Le manifeste contient `application_sha`, arbre Git, SHA256 de `source.tar`, lanceur et fichiers. L'unité protège le système et le code en lecture seule, limite les écritures à la copie, masque les anciens checkouts et `/root`, sans privilèges supplémentaires. UID/GID root conservés comme sur l'unité actuelle.

Le plan reste `offline=true` : adaptateurs fournisseurs bloqués avant main et connexions sortantes IPv4/IPv6 refusées dans ce processus. Aucun export/synchronisation réseau ne peut partir. Aucun timer Talevyr n'est créé. Les tâches déclenchées par lecture restent confinées à la copie et leurs appels sont bloqués. La recette fournisseur avec budget établi doit faire l'objet d'une décision ultérieure : **ne pas enlever offline pour cette bascule**.

## Avant la future bascule (lecture seule)

Depuis root sur `srv2084640.hstgr.cloud` :

```bash
python3 /opt/talevyr-operations/j20261115-f-safe/switch.py /var/lib/talevyr-j-20261115/production-plan.json preflight
systemctl show talevyr.service -p MainPID -p ExecStart -p WorkingDirectory -p ExecMainStartTimestamp -p DropInPaths
ss -ltnp '( sport = :8000 )'
```

Vérifier aussi les archives sources avant d’arrêter le service :

```bash
sha256sum --check <<'HASHES'
030492cb544dc3111bd228158d50f2b087590250e2b597db5cf382d25cabf9c7 /opt/talevyr-releases/a01c4d9-j20261115/source.tar
a04fea37740509995de4a82fbe62ee64e3d3ceb46e9e3182d17b1f01db6df028 /opt/talevyr-releases/b01783d-j20261115/source.tar
HASHES
```

Comparer aux observations privées et à la preuve expurgée. Si les sources, fichiers, unité, writers, droits ou ports ont changé, arrêter avant suspension et réconcilier ce delta précis. Prévoir au moins 2 Gio libres (jeu observé ~228 Mo; copies et préservation postérieure exigent plusieurs jeux). Ne lancer aucune opération de bibliothèque/settings/édition directe concurrente pendant la sauvegarde finale. La copie SQLite en ligne est cohérente pour SQLite ; les copies de fichiers séparées ne sont un ensemble global qu'après arrêt de son unique writer et suspension des autres éditeurs éventuels.

Administration : active observée **non initialisée**. `admin_access.py` emploie uniquement configure puis login normaux. Sur un serveur déjà configuré, il ne crée aucun admin, ne réinitialise rien et exige le mot de passe existant dans `/etc/talevyr/admin-password` (0600, fourni via canal SSH/SFTP protégé). Le préflight vérifie sa correspondance au hash si une config existe. Si l'admin est encore non initialisée, le stage peut générer un secret fort dans ce fichier et faire le bootstrap normal; aucun secret/token n'est imprimé. Fournir préalablement le fichier par canal protégé est aussi possible. Ne pas versionner ce fichier. Un login vérifié sur copie ne prouve pas un accès production déjà initialisé.

Proxy : le service actuel écoute seulement `127.0.0.1:8000`; Caddy a été lu via sa configuration runtime et aucun upstream direct 8000 n'est configuré. Les upstreams observés vont vers 8797/8777/8630. Aucun parcours public indirect vers Talevyr n'est attesté. Cette procédure conserve exactement le listener 8000, ne crée pas d'exposition ni ne modifie Caddy. Le parcours opérateur de validation est le loopback/tunnel SSH :

```bash
ssh -N -L 8765:127.0.0.1:18020 root@srv2084640.hstgr.cloud
```

Pendant le stage, ouvrir `http://127.0.0.1:8765/play`; après publication, le même tunnel peut viser 8000. Ne pas publier de codes/capacités dans les URL ou journaux. Une validation d'un éventuel chemin public reste distincte de la bascule locale conservant ce port.

## Séquence exécutable, à décider ultérieurement

**Les commandes ci-dessous arrêtent/sélectionnent le service production. Elles n'ont pas été exécutées dans cette passe.** Le plan fixe tous les chemins et ports non secrets. Chaque opération exige `--execute --production`; le préflight ne le requiert pas.

1. Suspendre les écritures : l'opération stage arrête `talevyr.service`, garde le listener public/local 8000 fermé, produit le jeu final cohérent dans `final-cutover/`, puis restaure dans un **nouveau** répertoire `production-v2`. Les sources actives antérieures restent intactes.

```bash
python3 /opt/talevyr-operations/j20261115-f-safe/switch.py /var/lib/talevyr-j-20261115/production-plan.json stage --execute --production
```

2. Le stage démarre uniquement `talevyr-stage.service` à `127.0.0.1:18020`. Il vérifie PID/identité/manifestes, profil, racines de données, accès admin normal, campagne restaurée (identifiants, biographies, positions, tour), `view.locations`, refus visiteur et absence des API GraphWrite. La configuration de lancement de production n'est pas changée par stage. L'état privé de reprise est dans `production-switch/switch-state.json`.

3. Vérifier le résultat et, si souhaité, le rendu via tunnel. En cas de réussite seulement, publier : arrêt du stage, installation de **la seule surcharge** `/etc/systemd/system/talevyr.service.d/90-qualified-release.conf`, configuration `/etc/talevyr/release.json`, daemon-reload puis démarrage de la release qualifiée au port 8000. C'est l'étape de réouverture des écritures, après validation sur le port de stage. Nouveau contrôle PID/identité et accès après démarrage.

```bash
python3 /opt/talevyr-operations/j20261115-f-safe/switch.py /var/lib/talevyr-j-20261115/production-plan.json publish --execute --production
```

4. Vérifier `systemctl show`, `<data>/identity.json` et la sortie de probe. Identité attendue : SHA a01c4d9 complet, profil RPG, chemins sous production-v2, un seul PID/worker. `/healthz` seul ne suffit pas. Les accès joueurs originaux et leurs capacités ne sont pas supprimés; la copie de recette a vérifié 85 enregistrements originaux inchangés. Ne pas confondre l'accès hôte testé à la campagne restaurée et le siège joueur synthétique créé uniquement dans la copie de qualification.

## Critères d'échec et retour

Ne pas publier si identité/empreinte/profil/PID/racines divergent, intégrité invalide, login/refus incorrect, biographie/identifiant/position/tour altérés, ou route générique réexposée. Un appel fournisseur reste bloqué par construction. Un échec de sauvegarde ou de restauration laisse les sources intactes et aucun nouveau listener 8000 n'est ouvert : diagnostiquer le fichier/accès/espace manquant, ne pas supprimer un jeu partiel ni forcer son écrasement. Les répertoires existants sont refusés; reprendre par publish uniquement si le stage est validé, sinon utiliser le repli. Après restauration réussie, l'état est enregistré avant le démarrage stage pour permettre ce retour même si le probe échoue.

### Repli de code, sans restauration

```bash
python3 /opt/talevyr-operations/j20261115-f-safe/switch.py /var/lib/talevyr-j-20261115/production-plan.json rollback-code --execute --production
```

Arrête le service et tout stage, préserve les données postérieures dans `production-switch/preserved-rollback-code/`, démarre et vérifie le repli à 18020 sur **les mêmes données**, puis le publie à 8000. Le repli conserve A/B/D/E, le backend F, ses protections d’audience et le contrat de lieux partagé. Seules trois lignes du dernier retour web pour un passage absent diffèrent du candidat. Il ne réutilise pas l'ancien venv ou un ancien processus opaque. La reprise des données post-candidat a été démontrée; aucune différence de schéma SQL observée (17 objets, user_version=0).

### Retour par restauration, avec perte explicitée

```bash
python3 /opt/talevyr-operations/j20261115-f-safe/switch.py /var/lib/talevyr-j-20261115/production-plan.json restore --execute --production
```

Arrête service et stage, conserve d'abord l'état postérieur dans `production-switch/preserved-restore/`, vérifie et restaure `final-cutover/` vers `/var/lib/talevyr/recovered-pre-a01c4d9/`, puis qualifie/publie le repli. Ne remplace pas les données postérieures en place. Toutes les écritures depuis la sauvegarde finale sont perdues dans l'état réouvert : lors de la répétition, rythme 75 → contrôle 120 → repli 120 → restauration 75. Le jeu postérieur reste disponible pour investigation/récupération séparée; aucune fusion automatique de bases n'est promise. Un admin créé après la sauvegarde doit être rebootstrapé normalement avant ouverture; le script le fait uniquement si non initialisé, avec le même fichier secret protégé.

## Preuves et durées

La séquence complète stage/publish/rollback-code/restore a été exécutée sur unités de recette distinctes et données restaurées, jamais sur `talevyr.service`. Voir `qa/artifacts/vps/lot-j-ops/result.json` et le suivi VPS. La recette supplémentaire `qualify.py` a testé commande appliquée une fois, joueur synthétique légitime, refus inter-campagne, sauvegarde et redémarrage puis load-slot. L'appel fournisseur est bloqué, pas simulé comme une réponse réelle.

Mesures sur cette machine : sauvegarde initiale 3,09 s; jeux chauds 0,25–0,42 s; stage 2,98 s; publication 2,08 s; repli 5,54 s; restauration et repli 9,56 s; redémarrage → health 1,11 s. Ce sont des mesures de copie/rehearsal, pas un downtime production mesuré. Prévoir **30–90 s** pour une bascule rapide (grâce d'arrêt actuelle jusqu'à 30 s, sauvegarde/copie, deux démarrages et probes), plus la durée non bornée de validation humaine entre stage et publish. Le port 8000 reste fermé pendant cette validation. Ne pas promettre de retour sans perte en cas de restauration.

## Reconstruction

Les artefacts ont été créés par `release_tool.py build` avec archive Git du SHA exact et roues locales dont les empreintes sont conservées. Un nouveau répertoire de release est obligatoire; ne pas déplacer le venv ni modifier l'artefact qualifié.

```bash
TALEVYR_SOURCE_REPO=/opt/Talevyr-lot-j-ops python3 /opt/talevyr-operations/j20261115-f-safe/release_tool.py build a01c4d9140fff3d9e6b718f477be28db13cf4400 /opt/talevyr-releases/a01c4d9-rebuild /opt/talevyr-operations/j20261115-f-safe/requirements-20261115.lock /opt/talevyr-releases/wheels-20261115
```

Pour le repli, utiliser le SHA b01783db6bcdd07b6d3d269c9b5e7764325eddb1 et un nouveau répertoire. La liste des roues, les empreintes des scripts figés et les manifestes de release sont conservés sur le VPS. Le stockage durable local ne dispense pas d'une politique hors hôte, non installée ici.

Limite du repli final : son backend est identique à celui du candidat. Il constitue un repli d'artefact/environnement et du dernier rendu web; il ne résout pas un défaut backend commun aux deux. En cas d'échec persistant, conserver le service fermé et les états préservés, puis diagnostiquer; ne pas revenir automatiquement au 229307f antérieur à la protection F. Les essais 229307f restent seulement archivés comme étude de compatibilité.
