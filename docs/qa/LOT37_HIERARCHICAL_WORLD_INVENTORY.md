# Lot37 — Inventaire des composants réutilisés

## Producteurs → consommateurs (existant)

| Domaine | Producteurs | Consommateurs |
|---|---|---|
| Lieux / régions | `world_studio.generate_world_frame`, `build_world_document_from_frame`, foundry | readiness, playable, inhabited, scénario, GM |
| Milieu physique | `milieu_sketch`, champs lieu, foundry | inhabited, pratiques, prompts |
| Routes | routes auteur/foundry, `build_playable_region`, `normalize_and_validate_place_routes` | travel effectif, state_changes, scénario |
| Populations | `build_inhabited_region`, individualisation | seek, actes, cast, overlays campagne |
| Institutions | factions frame → institutions | pratiques, témoins, cast |
| Chronologie | timeline studio, `presentState`, `eventLog` | milieu, GM |
| Personnages | frame NPCs, enrichissements, overlays cast | knowledge, NPC, scénario |
| Couches | `seal_reusable_world`, `ensure_campaign_continuity`, `bind_scenario_to_layers` | effective world, save, next scenario |

## Hiérarchie déjà exploitable

- `parentRegionId` (partiel, surtout starting locations)
- `places[].kind` region/location
- `playableRegion` (2 lieux + 1 lien)
- `inhabitedRegion` + `dependsOn`
- Couches reusable / campagne / scénario (temporelles, pas spatiales)
- Quotas `COMPLEXITY_BLUEPRINTS` = taille de préparation, pas échelle spatiale

## Limites arbitraires (non confondues avec le représentable)

Occupied ≤4, remaining ≤4, playable = 2 lieux / 1 lien, habitants 6–12, etc.  
Lot37 n’élève pas ces plafonds en « loi du monde » : ce sont des régimes de préparation locale.

## Adaptations lot37

| Composant | Rôle |
|---|---|
| `branch_demo/world_hierarchy.py` | Structure multi-échelle, expansion idempotente, bancs contrastés |
| `attach_playable_region_to_world` | Attache `worldHierarchy` si absente |
| `world_content_fingerprint` | Inclut la tranche hiérarchique scellée |
| Overlays `hierarchyExpansions` | Détours d’exploration par campagne |

Aucun second moteur de monde.
