# Lot 21 — Plan d’intervention : attestation portail (sans bascule)

**Statut :** **déployé et vérifié** le 2026-11-21 (voir `LOT21_IDENTITY_ATTESTATION_CUTOVER_RECEIPT.md`).  
**Base :** correctif `TALEVYR_BETA_PUBLISH_IDENTITY` + publication hors import module.  
**Release servie :** `778d6d431f412b1c7b293e63694c1c644a022864`.  
**Rollback documenté :** `1a0be34…` + image `9342ef1d…`.

## Objectif

Retrouver un préflight strict fiable après contamination de `/var/lib/talevyr-beta/identity.json` par un import Python hors service.

## Prérequis

- SHA de publication = tip `main` après fusion du correctif
- Archive immuable sous `/opt/talevyr-beta-releases/<SHA>/` avec `.release-sha`
- Image Docker dont `/app/.release-sha` == SHA
- Templates unités avec `Environment=TALEVYR_BETA_PUBLISH_IDENTITY=1` (portail + provider)
- Drop-ins NAMESPACE toujours présents

## Séquence d’interruption (accord explicite requis)

1. `backup.py` depuis l’archive candidate  
2. `install.py <SHA> <IMAGE>` (maintenance → replace → préflight candidat → ouverture)  
3. Préflight strict servi : `python -m beta.preflight` depuis l’archive  
4. `curl -fsS https://talevyr.intelmusic.tech/healthz` → SHA attendu  
5. Contrôle rapide login QA + `/view` (sans API payante)

## Rollback

```sh
sudo /opt/talevyr-beta-env/bin/python \
  /opt/talevyr-beta-releases/1a0be34f9fbdbd75572b327c5c65493542bc552e/deploy/beta/install.py \
  1a0be34f9fbdbd75572b327c5c65493542bc552e \
  sha256:9342ef1d37f38d43b29f2f8f2179f7b9959fbf9195cee11971b07113eede1d67
```

Conserver les drop-ins `10-optional-inaccessible.conf`. Ne pas toucher aux sept parties, aux attempts `uncertain`, ni au stage `fd2f0cda…`.

## Hors périmètre

- Réécriture manuelle de `identity.json` pour « faire passer » le préflight  
- Modification des fichiers sous la release actuellement servie  
- Appels API payants / requalification financière  
- Arrêt du conteneur de stage lot21
