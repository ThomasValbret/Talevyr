# Lot24 bis — Mondes de bibliothèque jouables

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Base examinée :** `549c8c3`  
**Aucun appel payant. Aucun déploiement bêta.**

## Régression reproduite

À la graine `2310`, les huit packs de `branch_demo_content/worlds` passaient `world_readiness` sur `07db154` (régénération complète). Sur `549c8c3`, les huit échouaient avec `institutions` + `places_below_extent`.

**Étape bloquante :** `world_context` → `materialize_world_artifacts_for_session` → `world_prep_not_ready` (`effectApplied=false`). Cause : `_frame_result_from_selected_pack` traitait un `summary` / des `startingLocations` comme pack structuré et ne générait ni régions ni factions.

Exemple `voidfront_transhuman` (bootstrap + tick) : lieux de départ présents, mais 3 places / 0 institutions → ouverture bloquée.

## Correctif

1. **Sections** — un pack n’est « complet » que s’il fournit assez de géographie *et* au moins une société. Sinon, `generate_world_frame` complète uniquement les sections absentes sous les contraintes pack/table, en conservant lieux de départ, PNJ, résumé et contexte auteur.
2. **PNJ** — `_resolve_entity_place_id` : un `placeId` d’auteur valide survit à `build_world_document_from_frame`, `enrich_world_from_session_actors` et la reprise ; défaut seulement si le lieu est inconnu ; référence cassée marquée (`placeRefUnresolved` / `broken_place_ref`).

## Preuves

```bash
PYTHONPATH=. /opt/talevyr-beta-env/bin/pytest \
  tests/test_lot24bis_library_world_playable.py \
  tests/test_lot24_world_choice_transmission.py \
  tests/test_lot22_world_prep_*.py \
  tests/test_lot23_creative_world_scenario.py -v
```

**Résultat :** 31 passed.

### Avant / après (voidfront_transhuman, graine 2310)

| | Avant (549c8c3) | Après |
|---|---|---|
| `worldReady` | false | true |
| missing | `institutions`, `places_below_extent` | ∅ |
| Conservé | — | `Ganymede Dock Nine`, `The Mirrorglass Habitat`, `Burn Scar Relay` ; PNJ `Dr. Ilex Mora`, `Kite-17` ; lois `science_fiction` / `posthuman` / `magic=none` |
| Généré | — | régions (`Core orbit`…) + factions (`Transit Combine`…) ancrées au pack |

### PNJ témoin

Pack complet à 4 lieux, `placeId=place.d` → reste `place.d` après materialize, enrichissement et reprise.
