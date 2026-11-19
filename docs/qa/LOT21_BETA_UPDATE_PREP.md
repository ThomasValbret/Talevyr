# Lot 21 — Préparation bêta (hors déploiement)

**Statut :** documents et commandes prêts ; **aucun déploiement automatique**.  
**PR :** #35 fusionnée dans `main` (après contrôles).  
**LLM Flex 429 narratif :** `LLM_NOT_TESTED` (pas de campagne API pour ces correctifs).

## Préflight (à exécuter manuellement avant bascule)

Depuis la release figée (jamais un checkout sale) :

```sh
cd /opt/talevyr-beta-releases/<SHA_MAIN_APRES_FUSION>
sudo /opt/talevyr-beta-env/bin/python -m beta.preflight
curl --fail https://talevyr.intelmusic.tech/healthz
systemctl status talevyr-beta.service talevyr-beta-controller.timer talevyr-beta-contributions.service
```

Le préflight doit confirmer owner binding, intégrité DB, PID systemd, cwd figé, empreintes modules, SHA et image approuvée. Un `healthz` seul ne suffit pas.

## Sauvegarde (avant remplacement)

```sh
sudo /opt/talevyr-beta-env/bin/python /opt/talevyr-beta-releases/<SHA>/deploy/beta/backup.py
```

- Suspend uniquement contrôleur / portail / moteurs bêta étiquetés.
- SQLite via API backup + copie sans suivre de symlinks.
- Vérifier restauration SQL distincte ; examiner toute erreur avant reprise.
- Les contributions (`control.sqlite`) et engagements financiers ne sont pas restaurés par un slot fictionnel.

## Image immuable

```sh
SHA=$(git -C /chemin/release rev-parse HEAD)
ARCHIVE=/opt/talevyr-beta-releases/$SHA
git archive --format=tar $SHA | sudo mkdir -p "$ARCHIVE" && sudo tar -x -C "$ARCHIVE"
echo "$SHA" | sudo tee "$ARCHIVE/.release-sha"
cd "$ARCHIVE"
sudo docker build -f deploy/beta/Dockerfile -t talevyr-beta:$SHA .
IMAGE=$(sudo docker image inspect talevyr-beta:$SHA --format '{{.Id}}')
# Inscrire SHA + IMAGE dans la policy root-only (jamais depuis un worktree sale).
```

Ne pas construire depuis un checkout avec modifications locales non figées.

## Installation contrôlée (manuel)

```sh
# Après sauvegarde réussie :
sudo /opt/talevyr-beta-env/bin/python "$ARCHIVE/deploy/beta/install.py" "$SHA" "$IMAGE"
sudo /opt/talevyr-beta-env/bin/python -m beta.preflight
```

L’installateur conserve les volumes, n’écrase pas Caddy hors fragment bêta, et interrompt en cas d’écart d’image.

## Rollback code (bases actuelles conservées)

Repartir de la release / image **précédemment qualifiée** via le même installateur :

```sh
sudo /opt/talevyr-beta-env/bin/python /opt/talevyr-beta-releases/<SHA_PRECEDENT>/deploy/beta/install.py \
  <SHA_PRECEDENT> <IMAGE_ID_PRECEDENT>
sudo /opt/talevyr-beta-env/bin/python -m beta.preflight
```

- Conserve appartenances, sessions et registres financiers courants.
- Ne restaure pas automatiquement d’anciens snapshots de droits.
- Référence opératoire complète : `deploy/beta/RUNBOOK.md`.

## Hors périmètre de cette note

- Pas de campagne OpenAI pour rejouer le repli Flex sous 429.
- Pas de fusion de cette note avec un déploiement live.
