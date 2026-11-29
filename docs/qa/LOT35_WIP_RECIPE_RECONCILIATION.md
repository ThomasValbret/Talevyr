# Réconciliation preuves lot35 + recettes WIP (2026-11-24)

## Références vérifiées (25–26 nov. 2026)

| Ref | SHA |
|---|---|
| `main` | `170363147dfa4a38db42c449b47dbe96973cca40` |
| PR #41 `feature/world-prep-priority-chain` (tête reprise) | `46f4bca7a26eee4c27b27f27f719dc41d4f44287` |
| SHA **exécuté** lot35 | `f7e771828fd47bbd88505d1a96177112fe4b10ce` |
| `wip/vps-qa-runtime-refresh-20261124` | `61ddc5b82571bf6fbb1ec9a73804b10102edb9f6` |
| `salvage/vps-out-of-repo-20261124` | `2f5f5af9ca261c927e05b89479e63a5aeac50396` (archive seule) |

`46f4bca` = reçu lot35 qui **enregistre** le SHA testé `f7e7718` (pas de code applicatif supplémentaire).

## Classification des six JSON WIP

Commit unique WIP : *Capture regenerated lot31–34 QA runtime excerpts from the VPS table.*

| Fichier | Nature | Détail |
|---|---|---|
| `lot31_player_excerpts.json` | **Recette régénérée** | Seul `actKey` change — même parcours sur code déjà corrigé. |
| `lot32_player_excerpts.json` | **Recette régénérée** (+ preuve historique d’arbitrage) | `accept`→`condition` ; texte pratique « liste des passages »→« registre d’allocation… » aligné lot35. |
| `lot33_player_excerpts.json` | **Recette régénérée** | Même reformulation ressource concrète. |
| `lot33_world_facts.json` | **Recette régénérée** portant des champs de la **correction applicative** lot35 | Ajoute `resourceSummary`, `accessMode`, `registerOpen`, jetons `eau`/`arroser`/… |
| `lot34_circulation.json` | **Preuve historique** / recette régénérée | `campaignRevision` 7→5 (run VPS distinct). |
| `lot34_player_excerpts.json` | **Recette régénérée** sur code corrigé | `already_in_force`, `resourceSummary`, fin de « liste des passages ». |

**Correction applicative** : code lot35 à `f7e7718` (`_concrete_practice_difference`, consultation vs réforme).  
**Pas de correctif code dans le WIP** — uniquement des JSON de runtime.

Traitement : les six fichiers sont **rapatriés** sur la branche de travail comme preuves alignées au wording post-lot35. `salvage/` reste archive ; toute récupération ultérieure doit citer le fichier et son diff avec le code courant.

## Portée exacte des tests lot35 (limites)

Le test lot35 :

- contrôle une **partie** de la préparation ;
- peut **ignorer** (`pytest.skip`) son parcours si la recherche initiale (`seek`) échoue ;
- peut **reprendre une capacité gestionnaire** après échec de reconnexion joueur (A2) ;
- utilise `forceComplete` / marquage `done` des tâches async dans `_open_table`.

Ces facilités **ne qualifient pas** une ouverture complète de table avec deux joueurs ordinaires sans forçage. Le lot36 ajoute un parcours public sans `forceComplete` et sans substitution manager→joueur pour l’action.
