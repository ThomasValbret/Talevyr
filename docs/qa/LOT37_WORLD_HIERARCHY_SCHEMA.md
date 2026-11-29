# Lot37 — Schéma de hiérarchie mondiale

```text
world_scope                    detail: global_structure
 └─ major_region               detail: global → regional_structure
     ├─ settlement|district|volume|site   detail: global → regional → playable_detail
     └─ …
```

## Champs par nœud

| Champ | Sens |
|---|---|
| `id` | Identifiant hiérarchique stable |
| `entityId` | Lien vers `places[]` / worldId |
| `parentSpatialId` / `spatialMembership` | Appartenance spatiale |
| `politicalMembership` | Institutions / pouvoirs (≠ spatial) |
| `culturalMembership` | Tags / affiliations culturelles |
| `links[]` | Déplacement : `status` = `existing` \| `proposed` \| `validated` ; `practicable` seulement pour existing/validated ; synthétique = `proposed` (≠ trajet praticable) |
| `physicalConstraints` | Environnement / accès physiques |
| `granularity` | world_scope · major_region · settlement · district · site · volume |
| `detailLevel` | `global_structure` · `regional_structure` · `playable_detail` |
| `localSeed` | Graine dérivée de (worldId, nodeId, seed) |
| `producerVersion` | `world_hierarchy_v1` |
| `provenance` / `validationStatus` / `conservation` | Traçabilité |

## Régimes de préparation (pas des plafonds définitifs)

1. **Structure globale** — portée, grandes régions, lois de cadre, réseaux structurants, faits majeurs.
2. **Structure régionale** — établissements, accès, populations agrégées, institutions, dépendances.
3. **Détail jouable** — lieux précis, habitants/pratiques déjà présents, éléments manipulables.

Un lieu peu détaillé conserve assez de contraintes pour une expansion ultérieure sans contradiction.

## Organisations de banc (pas des modèles universels)

- `linked_settlements` — région fantastique à plusieurs établissements reliés
- `urban_districts` — métropole contemporaine en quartiers
- `habitat_volumes` — habitats spatiaux aux accès / physiques distincts
