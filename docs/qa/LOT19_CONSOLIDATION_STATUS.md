# Lot19 — Consolidation, restauration UX et candidat bêta

Date : 2026-11-19 UTC. Clone propre : `/srv/talevyr-consolidation/Talevyr-canonical` (hors chemins de service). Base `origin/main` vérifiée : `5e008221283b102f24aa8f1183042d5df7ad9253`. Bêta encore servie : `45d605ff4d2b5d29ac189970cf4d305be4876add`.

## Décision de publication

**Non publiée.** Correctifs et preuves locaux prêts ; bascule bloquée par :

1. absence d’authentification GitHub pour pousser les branches/PR depuis ce VPS ;
2. pas encore de sauvegarde + préflight + `deploy/beta/install.py` sur une release immuable candidate ;
3. observation navigateur **authentifiée** sur instance isolée du nouveau rendu (reçus historiques) non rejouée ;
4. qualification fournisseur post-erreur du rappel (429 historiques) toujours ouverte — aucun nouvel appel payant dans cette mission.

La bêta publique reste `45d605ff…` sur `https://talevyr.intelmusic.tech` → `127.0.0.1:18130`.

## SHA intégrés (branche locale `codex/lot19-canonical-consolidation-20261119`)

Cherry-picks lot18 (rappel + reçus + fixtures) puis correctifs UX lot19 :

| Origine | Rôle |
|---|---|
| `84163ad` / `326c567` | Rappel canonique (sélection + question) |
| `8d00724` / `5b4d481` | Projection reçus historiques + test inbox |
| `eebe1fe` | Huit fixtures temporelles requalifiées |
| `06d49e3` / `49cbe17` | Docs qualification rappel |
| `a530381`…`bd05722` | Docs audit lot18 |
| commits lot19 (à venir sur cette branche) | Portail 3 parcours, PJ IA 0–6, fiches, providers, UI |

PR distantes : **non créées** (pas d’auth `gh`/push).

## Fonctionnalités restaurées (candidat)

- Création bêta : parcours **Rapide / Guidé / Avancé**, brouillons locaux, vérité des automatismes.
- Compagnons : `aiPlayers` **0–6** (plafond portail relevé de 1).
- Modes MJ étendus côté bootstrap : humain, facilité, IA, co-MJ, équipe IA, table IA.
- Modes de fiche : biographie libre, règles explicites, préconstruits, imposés, MJ humain, assistance IA.
- Financement : `companion_director` exigé si PJ IA > 0 ; rôles MJ IA inchangés quand le mode le demande.
- Providers : dépôt ≠ authentification ; probe `GET /v1/models` avec états `untested|verified|auth_refused|rate_limited|quota_exhausted|model_unavailable|unavailable|format_invalid`.
- Identité graphique portail/finance alignée sur le carnet (IBM Plex, encre/or) ; play.html : onglets Rapide/Guidé/Avancé.

## Cartographie ops (conservée, rien arrêté)

| Environnement | URL / port | Code |
|---|---|---|
| Bêta | `talevyr.intelmusic.tech` → `:18130` | release `45d605ff…` |
| Historique | `:8000` (lot13) | `a01c4d9-j20261115` |
| Recette prompt12 | `talevyr-recette.intelmusic.tech` → `:18032` | recipe figée |
| Controller | timer `OnUnitActiveSec=3`, `Type=oneshot` | **normal** (pas un crash) |

Conteneurs `talevyr-beta-*` : 3 sur `/var/lib/talevyr-beta-spaces/`, autres sur recettes isolées (lot14/17, autonomous, faithful, ordinary, world). Données campagnes **non touchées**.

Services de recette encore actifs (dépendances/loopback) : lot14 portal/provider/real, lot17, autonomous, faithful, ordinary, world, prompt12. **Aucun arrêt** dans cette passe.

## Tests

| Suite | Résultat | Nature |
|---|---|---|
| fixtures v260+v281 + rappel + reçu lot16 + lot17 brief + lot19 creation/probe | **24 passed** | simulé / API |
| navigateur offline Chromium 390 & 1280 (portal/play/finance) | **ok**, 0 pageerror, pas de débordement | navigateur local, sans auth live |
| v243 / lobby characters | échecs **préexistants** sur `5e00822` | hors périmètre lot19 |

Artefacts : `qa/artifacts/vps/lot19/` (captures + `browser-proof.json`).

## /opt — pas d’archivage destructeur

Critères de sortie publication non atteints → **aucune** bascule `/opt/Talevyr`, aucun stop de services historiques/recettes, aucun `git worktree remove`. Clone de travail : `/srv/talevyr-consolidation/`. `/opt/Talevyr` (SHA ancien + 1508 chemins modifiés) **préservé**.

## Restant à développer / qualifier

- Push GitHub + PR rappel / reçus / fixtures / UX.
- Release immuable + backup + préflight + install candidat.
- Navigateur authentifié isolé (reçus historiques, salon multi-compagnons, génération fiche MJ).
- Appel fournisseur réel post-429 (autorisation financière distincte).
- Compatibilité campagnes historiques après bascule.
- Plan d’archivage `/opt/Talevyr-*` et worktrees hors `/opt` **après** bascule validée.
