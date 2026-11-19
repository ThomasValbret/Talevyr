# Lot19 — Qualification finale (statut opérationnel)

Date : 2026-11-19 UTC. Clone : `/srv/talevyr-consolidation/Talevyr-canonical`. Branche : `codex/lot19-canonical-consolidation-20261119`. Base GitHub vérifiée : `5e008221283b102f24aa8f1183042d5df7ad9253`. Candidat lot19 d’origine : `43bceecd0a9732ff3b3c88ef9dfa1f267f6a207f`.

## Décision de publication

**Non publiée.** La bêta publique reste `45d605ff4d2b5d29ac189970cf4d305be4876add` sur `https://talevyr.intelmusic.tech` → `127.0.0.1:18130`.

Critères critiques de recette authentifiée : **satisfaits** sur stage isolé.

Blocages restants pour fusion / bascule :

1. **GitHub** : `gh` absent ; remote `origin` sans authentification push — aucune PR créée depuis ce VPS.
2. **Bascule live** : volontairement non exécutée tant que (1) n’est pas résolu ; restauration préflight prête mais non appliquée sur la bêta servie.
3. Qualification fournisseur **post-429** : hors périmètre — aucun retry payant.

## SHA candidat qualifié

| Rôle | SHA |
|---|---|
| Tip local qualifié | *(voir `git rev-parse HEAD` après le commit de qualification)* |
| Tip précédent stage | `8e4ad8a13a6b16591f6dde67a0e430e422b99a74` (hotfixes appliqués puis recommités) |
| Candidat UX lot19 | `43bceecd0a9732ff3b3c88ef9dfa1f267f6a207f` |
| Base `main` | `5e008221283b102f24aa8f1183042d5df7ad9253` |
| Bêta live | `45d605ff4d2b5d29ac189970cf4d305be4876add` |

## Recette authentifiée (stage isolé)

Instance : `/var/lib/talevyr-lot19/stage` — HTTPS loopback `:18443`, image `talevyr-beta:lot19-qual`, fournisseur **simulé** AF_UNIX uniquement (`TALEVYR_LOT19_SIMULATION=1`). Aucun appel payant. Espaces live / campagnes historiques **non touchés**. `/opt/Talevyr` **non modifié**.

Preuve : `/var/lib/talevyr-lot19/stage/artifacts/authenticated-recipe.json` — **43 checks, 0 failure**.

Couvert :

- Création rapide / guidée / avancée avec persistance des paramètres.
- Deux sièges humains + **deux compagnons IA distincts** (Sera Holt / Grail-9) actifs en jeu.
- Biographie libre + fiche à règles (preview/save) + confirmation ready.
- Mode `gm_curated` : édition joueur refusée (imposée), confirmation ready.
- Parole humaine, décision collective, agency préservée à l’ouverture.
- Reçu privé visible à l’auteur, inaccessible à l’autre siège (404 / liste propre).
- Sauvegarde + restauration + compagnons conservés.
- Diagnostics finance : dépôt non authentifié, `auth_refused`, `unavailable`, sans appel payant.

## Correctifs complémentaires de cette passe

- `beta/finance.py` : `write_probe` reprend l’UID/GID du répertoire (recettes root → lecture service).
- `qa/lot19_provider_fixture.py` : `leadWeb` + `initialPositions` pour passer validateurs scénario/ouverture.
- `beta/app.py` : `generationCostPolicy.profile=rich` pour parties IA ; authorship `player_authored_only` / `ai_assisted_partial`.
- `qa/lot19_authenticated_recipe.py` : parcours HTTP portail réels (engine proxy, contributions, save/restore).

## Régressions

| Suite | Résultat |
|---|---|
| `test_lot19_party_creation_paths` + lobby characters | **passed** |
| `test_v243_…` + lobby characters | **16 passed** — n’empêche pas création/partie sur candidat |
| Navigateur offline 390/1280 (`qa/lot19_portal_browser.cjs`) | **ok** (parcours, max compagnons 6, pas de pageerror) |

## Release / sauvegarde / archivage

- Bundle de récupération : `/srv/talevyr-consolidation/recovery/` (hors checkout), empreinte SHA-256.
- Préparation `deploy/beta/install.py` documentée ; **pas** de `--publish` sur la bêta live.
- Archivage des anciennes installations : **non démarré** (publication non validée). Contenu unique conservé.

## Actions propriétaire (GitHub uniquement)

Sans coller de token dans un prompt :

1. Sur une machine déjà authentifiée (`gh auth login` ou credential helper) :
   - `git push -u origin codex/lot19-canonical-consolidation-20261119`
   - `gh pr create --base main --head codex/lot19-canonical-consolidation-20261119 --title "Lot19: consolidation canonique bêta" --body "…"`
2. Après merge : bascule via `python deploy/beta/install.py <SHA> sha256:<IMAGE> --publish` **seulement** après backup + préflight + contrôle stage.

## Non-objectifs respectés

- Pas de nouvel inventaire `/opt`.
- Pas de refonte des fonctionnalités déjà livrées hors correctifs bloquants de recette.
- Pas d’archivage destructeur.
- Pas de retry fournisseur post-429.
