#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "${BASH_SOURCE[0]}")"
command -v docker >/dev/null || { echo 'Docker avec le plugin Compose est requis.' >&2; exit 1; }
[[ -f .env ]] || { echo 'Créez .env à partir de env.example avant le premier lancement.' >&2; exit 1; }
docker compose version >/dev/null
if [[ -f .current-image ]]; then
  image=$(cat .current-image)
  [[ "$image" =~ ^[a-zA-Z0-9._:/@-]+$ ]] || { echo 'Identifiant image invalide.' >&2; exit 1; }
  export TALEVYR_IMAGE="$image"
fi
compose() { docker compose --env-file .env -f compose.yaml "$@"; }
backup() (
  mkdir -p backups
  running=$(compose ps -q --status running app)
  file="backups/talevyr-$(date -u +%Y%m%dT%H%M%S)-$$.tar.gz"
  trap 'if [[ -n "$running" ]]; then compose start app >/dev/null; fi' EXIT
  compose stop app >&2
  if ! compose run --rm --no-deps -T --entrypoint python app /app/deploy/server/backup.py create > "$file.part"; then
    rm -f "$file.part"; exit 1
  fi
  # Verification happens locally without loading game code or credentials.
  if ! python3 backup.py verify "$file.part" >&2; then rm -f "$file.part"; exit 1; fi
  mv "$file.part" "$file"
  printf '%s\n' "$file"
)
case "${1:-help}" in
  up)
    if [[ -f .current-image ]]; then compose up -d --no-build --wait --wait-timeout 120
    else compose up -d --build --wait --wait-timeout 120; fi ;;
  status) compose ps ;;
  logs) compose logs --tail 100 app ;;
  stop) compose stop ;;
  backup) backup ;;
  restore)
    [[ -n "${2:-}" && -f "$2" ]] || { echo 'Usage : manage.sh restore CHEMIN_SAUVEGARDE' >&2; exit 1; }
    archive=$(python3 - "$2" <<'PY'
import sys
from pathlib import Path
print(Path(sys.argv[1]).resolve())
PY
)
    python3 backup.py verify "$archive"
    backup
    compose stop app
    if compose run --rm --no-deps -T --volume "$archive:/restore/input.tar.gz:ro" \
        --volume /restore-work -e TMPDIR=/restore-work --entrypoint python app \
        /app/deploy/server/backup.py restore /restore/input.tar.gz --replace; then
      compose up -d --no-build --wait --wait-timeout 120 app
    else
      echo 'Restauration interrompue ; le service reste arrêté. Reprenez depuis une sauvegarde vérifiée.' >&2
      exit 1
    fi ;;
  deploy)
    tag="${2:-}"
    [[ "$tag" =~ ^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,80}$ ]] || { echo 'Usage : manage.sh deploy VERSION_UNIQUE' >&2; exit 1; }
    container=$(compose ps -q app)
    previous=''
    if [[ -n "$container" ]]; then previous=$(docker inspect --format '{{.Image}}' "$container"); fi
    next="talevyr-runtime:$tag"
    if docker image inspect "$next" >/dev/null 2>&1; then echo 'Cette version existe déjà ; utilisez un nouveau numéro.' >&2; exit 1; fi
    TALEVYR_IMAGE="$next" compose build app
    if [[ -n "$container" ]]; then backup; fi
    if TALEVYR_IMAGE="$next" compose up -d --no-build --wait --wait-timeout 120; then
      if [[ -n "$previous" ]]; then printf '%s\n' "$previous" > .last-good-image; fi
      printf '%s\n' "$next" > .current-image
    else
      echo 'Échec du contrôle de santé de la nouvelle version.' >&2
      if [[ -n "$previous" ]]; then
        echo 'Retour à l’image précédente (les données ne sont pas restaurées automatiquement).' >&2
        TALEVYR_IMAGE="$previous" compose up -d --no-build --wait --wait-timeout 120
        printf '%s\n' "$previous" > .current-image
      fi
      exit 1
    fi ;;
  rollback)
    [[ -s .last-good-image ]] || { echo 'Aucune image précédente enregistrée.' >&2; exit 1; }
    previous=$(cat .last-good-image)
    [[ "$previous" =~ ^sha256:[a-f0-9]{64}$ ]] || { echo 'Empreinte précédente invalide.' >&2; exit 1; }
    backup
    TALEVYR_IMAGE="$previous" compose up -d --no-build --wait --wait-timeout 120
    printf '%s\n' "$previous" > .current-image ;;
  *) echo 'Commandes : up | status | logs | stop | backup | restore ARCHIVE | deploy VERSION_UNIQUE | rollback' ;;
esac
