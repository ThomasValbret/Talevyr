# Lot 21 — Préparation bêta (hors bascule)

**Statut :** préparation uniquement ; **aucune bascule** sans accord explicite.  
**Base fusionnée lot 21 :** `90e1790…`  
**SHA de publication :** *celui du commit qui contient le correctif NAMESPACE* (pas `90e1790` seul).  
**LLM Flex 429 narratif :** `LLM_NOT_TESTED`.

## Correctif NAMESPACE (prérequis de publication)

Cause de l’incident 2026-11-19 : `InaccessiblePaths=/opt/Talevyr` (chemin archivé absent) → `226/NAMESPACE`.

La release de publication **doit** inclure :

- templates `deploy/beta/talevyr-beta{,-provider,-contributions}.service` avec préfixe `-` sur les arbres historiques ;
- drop-ins `deploy/beta/systemd-dropins/10-optional-inaccessible.conf` ;
- `install.py` qui réinstalle ces drop-ins (sans supprimer les `.d/` existants).

Ne construisez **pas** l’archive finale depuis `90e1790` si ce SHA ne contient pas encore ce correctif.

## Distinctions obligatoires

| Objet | Rôle |
|---|---|
| Release **servie** (`38e5ea5…` tant que non basculé) | Préflight / healthz **production actuelle** |
| Release **candidate** (`<SHA_PUBLICATION>`) | Préflight **candidat** sous maintenance pendant l’install — pas avant la bascule |
| Image Docker candidate | Provenance : `/app/.release-sha` == SHA archive |

## Construction de l’archive immuable (ordre correct)

Depuis un clone **propre** au SHA de publication (après fusion du correctif) :

```sh
SHA=<sha40_publication>   # git rev-parse HEAD sur le commit de publication
ARCHIVE=/opt/talevyr-beta-releases/$SHA
sudo mkdir -p "$ARCHIVE"
git -C /chemin/clone/propre archive --format=tar "$SHA" | sudo tar -x -C "$ARCHIVE"
printf '%s\n' "$SHA" | sudo tee "$ARCHIVE/.release-sha"
sudo chown -R root:root "$ARCHIVE"
sudo find "$ARCHIVE" -type d -exec chmod 0755 {} \;
sudo find "$ARCHIVE" -type f -exec chmod 0644 {} \;
# Vérifications de provenance
test "$(sudo cat "$ARCHIVE/.release-sha")" = "$SHA"
test -f "$ARCHIVE/deploy/beta/systemd-dropins/10-optional-inaccessible.conf"
grep -q '\-/opt/Talevyr' "$ARCHIVE/deploy/beta/talevyr-beta.service"
```

Puis image (toujours depuis l’archive, jamais depuis un worktree sale) :

```sh
cd "$ARCHIVE"
sudo docker build -f deploy/beta/Dockerfile -t "talevyr-beta:$SHA" .
# Injecter / vérifier .release-sha dans l’image selon Dockerfile / COPY
IMAGE=$(sudo docker image inspect "talevyr-beta:$SHA" --format '{{.Id}}')
sudo docker run --rm --network none --entrypoint cat "$IMAGE" /app/.release-sha
# doit afficher exactement $SHA
```

## Contrôles **avant** accord de bascule (lecture seule — pas d’arrêt)

Sur l’hôte, **sans** stopper les services :

```sh
# Production actuellement servie
curl -fsS https://talevyr.intelmusic.tech/healthz
cd /opt/talevyr-beta-releases/38e5ea565969f5750fedfb1408c4ddc2a5628a04
sudo /opt/talevyr-beta-env/bin/python -m beta.preflight

systemctl is-active caddy talevyr-beta.service talevyr-beta-provider.service \
  talevyr-beta-contributions.service talevyr-beta-controller.timer
test ! -e /opt/Talevyr   # chemins archivés absents OK avec templates corrigés / drop-ins
systemctl cat talevyr-beta.service | grep InaccessiblePaths

# Candidat préparé (fichiers seulement)
test -d /opt/talevyr-beta-releases/$SHA
test -f /opt/talevyr-beta-releases/$SHA/.release-sha
docker image inspect "$IMAGE" --format '{{.Id}}'
```

Ne lancez **pas** le préflight du candidat comme s’il était déjà servi : il n’est pas sur le port 18130 tant que l’install n’a pas basculé.

## Opérations qui **interrompent** le service (accord explicite requis)

1. `deploy/beta/backup.py` — suspend portail / provider / contributions / moteurs étiquetés.
2. `deploy/beta/install.py SHA IMAGE` — maintenance marker, stop, réécriture unités + drop-ins, replace moteurs, start, préflight candidat, retrait maintenance.
3. Rollback via `install.py` vers `38e5ea5…` + ancienne image — même fenêtre d’interruption ; les drop-ins empêchent NAMESPACE 226 même si les templates 38e5ea5 sont stricts.

## Sauvegarde (uniquement après accord)

```sh
sudo /opt/talevyr-beta-env/bin/python /opt/talevyr-beta-releases/$SHA/deploy/beta/backup.py
```

## Installation contrôlée (uniquement après accord + sauvegarde OK)

```sh
sudo /opt/talevyr-beta-env/bin/python /opt/talevyr-beta-releases/$SHA/deploy/beta/install.py "$SHA" "$IMAGE"
# Préflight de la release **alors servie** :
cd /opt/talevyr-beta-releases/$SHA
sudo /opt/talevyr-beta-env/bin/python -m beta.preflight
curl -fsS https://talevyr.intelmusic.tech/healthz   # SHA attendu = $SHA
```

Sans `--publish` : Caddy existant inchangé (hôte déjà publié).

## Rollback (bases courantes conservées)

Les drop-ins `/etc/systemd/system/talevyr-beta*.service.d/10-optional-inaccessible.conf` restent en place lorsque `install.py` réécrit les unités depuis `38e5ea5`.

```sh
sudo /opt/talevyr-beta-env/bin/python /opt/talevyr-beta-releases/38e5ea565969f5750fedfb1408c4ddc2a5628a04/deploy/beta/install.py \
  38e5ea565969f5750fedfb1408c4ddc2a5628a04 \
  sha256:35c2e934eae3ed6a7b1042cd981975ef0713033e04845042508e5caa36730ed0
```

Si le rollback part d’une release **sans** drop-ins dans l’archive, les drop-ins déjà présents sur l’hôte (installés par une publication ultérieure ou manuellement) doivent être **conservés** — `install.py` ne les efface pas.

## Hors périmètre

- Pas d’inférence payante.
- Pas de bascule dans ce document seul.
- Référence opératoire longue : `deploy/beta/RUNBOOK.md`.
