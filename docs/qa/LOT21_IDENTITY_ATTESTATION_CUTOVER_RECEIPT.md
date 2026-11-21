# Lot 21 — Reçu d’intervention : attestation portail

**Verdict : candidat déployé et vérifié.**

| Champ | Valeur |
|---|---|
| Début (UTC) | 2026-11-21T16:36:36Z |
| Fin (UTC) | 2026-11-21T16:38:03Z |
| Durée observée | ~87 s (backup ~11 s + install ~10 s + vérifs) |
| SHA servi | `778d6d431f412b1c7b293e63694c1c644a022864` |
| Image servie | `sha256:5c4cee0656214dddba0694feaa35fc9f93a01be62e9e2d2eb562b46cdf69f86e` |
| SHA précédent | `1a0be34f9fbdbd75572b327c5c65493542bc552e` |
| PR | #38 |
| Périmètre | bêta uniquement |

## Sauvegarde

| Champ | Valeur |
|---|---|
| Chemin | `/var/backups/talevyr/prompt13/sealed-20261121T163647Z-e5c01366` |
| `backupComplete` | true |
| `allSqliteIntegrity` | ok |
| `manifestSha256` | `aa64116855f4ecf5620b893efe8196703c183839381ee84ced9833e7bb4bd719` |
| `errors` / `recoveryRequired` | `[]` / `[]` |
| `status` | ok |

Launch backup install : `/var/backups/talevyr/prompt13/update-20261121T163700Z-2e600795`.

## Installation

`install.py` → `stage=published`, `status=ok`, `writesReopened=true`, préflight prêt à la 2ᵉ tentative (0,758 s), drop-ins NAMESPACE réinstallés. Aucune erreur.

## Préflight réel

Exécuté depuis `/opt/talevyr-beta-releases/778d6d4…` :

```json
{"ready": true, "sha": "778d6d431f412b1c7b293e63694c1c644a022864", "portalPid": 890068, "transportPid": 889803, "contributionWorkerPid": 890070, "image": "sha256:5c4cee0656214dddba0694feaa35fc9f93a01be62e9e2d2eb562b46cdf69f86e", "ownerBinding": true, "productionModified": false}
```

Identités portal / transport / worker : PID fichier = MainPID systemd, cwd = archive `778d6d4…`.  
`TALEVYR_BETA_PUBLISH_IDENTITY=1` présent sur portail et provider uniquement.

## Contrôle public et joueur (QA, sans LLM)

| Contrôle | Résultat |
|---|---|
| `/healthz` public | SHA `778d6d4…` |
| Login `qa13_a` / `qa13_b` | ok |
| Partie `RECETTE SYNTHÉTIQUE a` | playable, organize+participant |
| `/view` | 200, acteur `player_human_1` Edda Fen, historique 16 |
| `/canonical-consequences` sans `actorId` client | 200 (acteur lié injecté), 0 records publics |
| `actorId=npc_1` (autre) | 403 « Autre personnage interdit. » |
| Joueur A → `/gm-assist` sur partie B | 403 cockpit MJ |
| Owner B → `/gm-assist` | 200 |
| Marqueurs privés dans CC | aucun |

## État comparatif préservé

| Objet | Avant | Après |
|---|---|---|
| Espaces | 3 | 3 |
| Parties | 7 (mêmes id / statuts) | 7 inchangé |
| Attempts | 2 × `uncertain` (19/11) | 2 × `uncertain` inchangés ; 0 nouveau pendant l’intervention |
| Stage `talevyr-beta-fd2f0cda-b251-4efe-bddf-b6bef2307e02` | running depuis 19/11, image `47d533cf…` | inchangé (non remplacé) |
| Moteurs des 3 espaces | image `9342ef1d…` | image `5c4cee06…` / SHA `778d6d4…` |

## Interruptions

Arrêts/redémarrages prévus : provider, portail, contributions, trois moteurs d’espace (backup puis install). Timer controller repris. Stage lot21 non arrêté.

## Appels fournisseur

**0** déclenchés par cette intervention. Source : aucun nouvel `attempts` pendant la fenêtre ; journal provider limité aux stop/start systemd ; pas de probe / infer / contribution.

## Anomalies restantes / clôture

- Correctif d’attestation **clôturé** en production bêta.
- Prochain scénario court MJ préparé séparément : cohérence du canon, conséquences des choix, reprise (sans appel payant dans la préparation).

## Rollback documenté (non utilisé)

```sh
sudo /opt/talevyr-beta-env/bin/python \
  /opt/talevyr-beta-releases/1a0be34f9fbdbd75572b327c5c65493542bc552e/deploy/beta/install.py \
  1a0be34f9fbdbd75572b327c5c65493542bc552e \
  sha256:9342ef1d37f38d43b29f2f8f2179f7b9959fbf9195cee11971b07113eede1d67
```
