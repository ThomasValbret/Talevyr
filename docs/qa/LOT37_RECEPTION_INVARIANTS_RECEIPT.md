# Lot37 — Reçu de réception corrective (invariants hiérarchie)

**PR :** https://github.com/ThomasValbret/Talevyr/pull/42  
**Branche :** `feature/lot37-hierarchical-world`  
**Base Phase A :** PR #41 `121e309` (ouverte, non fusionnée)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## SHA

| Rôle | SHA |
|---|---|
| Candidat lot37 initial | `17736ed` |
| Code réception (invariants) | `67f295a03419665bfd524e3b5495b53dc3cd1481` |
| Candidat / tête PR #42 | `fc5c5884130177c3bb5c3d470db6098a8fad69e3` |
| SHA exécuté (25 passed) | `67f295a03419665bfd524e3b5495b53dc3cd1481` |

## Invariants établis

| # | Invariant | Preuve |
|---|---|---|
| 1 | Faits physiques explicites > profil / genre (hard_science ≠ orbital) | `test_genre_alone_does_not_force_orbital` |
| 2 | Liaisons `existing` / `proposed` / `validated` ; synthétique ⇒ `proposed`, non praticable | recettes comparatives + `practicable_links` |
| 3 | Pas de cycles parent/enfant, refs invalides, membership contradictoire | `validate_hierarchy` → `ok` |
| 4 | Expansion campagne A hors baseline scellé ; B sans contenu effectif A | `test_campaign_expansion_not_in_baseline_nor_in_b_content` + JSON preuve |
| 5 | Empreinte exacte conservée sur expand idempotent / sceau | `assert fingerprint == fp0` (plus de `or` faible) |
| 6 | Changement de contrainte → descendants et détails playable `stale` / `validForPlay=false` | `test_constraint_change_stales_descendants_and_playable` |
| 7 | Mondes legacy sans `worldHierarchy` restent lisibles ; préparation additive | `test_legacy_world_without_hierarchy_remains_readable` |

## Résultats bruts

```text
pytest tests/test_lot37_hierarchical_world.py \
       tests/test_integration_41_seal_resume.py \
       tests/test_lot36_milieu_from_facts.py -q
# 25 passed
```

Fichiers : `qa/runtime/v282/lot37_reception_pytest.txt`, `qa/runtime/v282/lot37_reception_invariants.json`.

## Décision

**Candidat PR #42 prêt pour revue humaine** après cette réception.  
**Ne pas ouvrir d’implémentation lot38** tant que cette note et le SHA candidat ne sont pas acceptés. Le cadrage lot38 (architecture seulement) est joint séparément et n’introduit pas de moteur.
