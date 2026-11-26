# Lot36 — Reçu : milieu gouverné par les faits de lieu

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Tête de reprise :** `46f4bca7a26eee4c27b27f27f719dc41d4f44287`  
**Aucun appel payant. Aucun déploiement.**  
**Fournisseur :** simulation explicite (`sim` / `sim-lot36` / `local_smoke`).

## Première cause (démontrée avant correction)

À graine `3610`, mêmes ids :

- `_milieu_kind` classait SF / `near_future` / `far_future` / `cyberpunk` comme `space` ;
- `build_milieu_sketch` tirait les cinq choix (implantation, subsistance, échanges, contrôle, passé) dans deux banques fixes ;
- les faits de lieu collectés ne gouvernaient pas ces choix.

Extrait **avant** (quartier respirable musical **et** habitat orbital) :

```text
kind=space
livelihood=relèves de cycle d’air et de pression
resourceControl=la commune des jardins alloue l’eau…
occupationPool=[technicien de sas, clerc du conseil, …]
```

## Changements et consommateurs

| Élément | Rôle |
|---|---|
| `branch_demo/milieu_sketch.py` (`milieu_sketch_v2`) | Classification physique ≠ genre ; sketch depuis faits acceptés + banques de complément |
| `inhabited_region.py` (`inhabited_region_v2`) | Métiers, foyers, dependsOn, pratiques selon milieu accepté ; pas de guichet forcé si `requiresResourceController=false` |
| `world_studio.py` / `world_prep_contract.py` | Indices studio → `milieuFacts` (gates seulement) ; fonderie → `fold_foundry_milieu_facts` |
| `role_context.py` | Lignes `Milieu:` + pratiques ordinaires pour MJ/PNJ |
| Préservation version | Artefact `ready` d’une autre `algorithmVersion` non régénéré silencieusement |

## Extraits après (A)

Même graine / même `placeId` :

| | Terrestre respirable | Orbital |
|---|---|---|
| physicalEnvironment | `terrestrial_breathable` | `orbital_habitat` |
| livelihood | spectacles de rue / répétitions… | relèves de cycle d’air… |
| occupations | musicien de rue, hôte de salle… | technicien de sas, clerc… |
| resourceControl | (vide — pas de guichet inventé) | présent si contrôleur requis |

Preuves : `qa/runtime/v282/lot36_case_{a,b,c,d}.json`, `lot36_negations.json`, `lot36_public_path.json`.

## Négations (décision, pas seulement affichage)

| Phrase | kind |
|---|---|
| Je vais voir quand je peux arroser. | `consult_or_exercise` |
| Je lui demande quand je peux arroser. | `request_commitment` |
| Je ne veux pas arroser. | `refusal_or_abstention` |

## Six JSON WIP

Rapatriés et classés dans `docs/qa/LOT35_WIP_RECIPE_RECONCILIATION.md`.  
`salvage/` conservé comme archive.

## Commandes et résultats

```text
SHA exécuté : 7264604cd00ad92586445252dedec07ef3f9ec18

pytest tests/test_lot36_milieu_from_facts.py -q
# 10 passed

pytest tests/test_lot22_world_prep_priority.py \
       tests/test_lot22_world_prep_normal_path.py \
       tests/test_lot23_creative_world_scenario.py \
       tests/test_lot24_world_choice_transmission.py \
       tests/test_lot24bis_library_world_playable.py \
       tests/test_lot25_playable_region.py \
       tests/test_lot25bis_playable_link_loop.py \
       tests/test_lot26_local_practice_shapes_play.py \
       tests/test_lot27_original_world_naming.py \
       tests/test_lot28_local_practice_from_facts.py \
       tests/test_lot29_inhabited_region_population.py \
       tests/test_lot30_population_play_circuit.py \
       tests/test_lot31_seek_contact_and_layers.py \
       tests/test_lot32_seek_arbitration_circuit.py \
       tests/test_lot33_ordinary_practice_facts.py \
       tests/test_lot34_practice_campaign_play.py \
       tests/test_lot35_practice_resource_circuit.py \
       tests/test_lot36_milieu_from_facts.py -q
```

### Résultats (session de livraison)

- Lot36 : **10 passed**
- Lots 22–36 hors lot23 : **passed** après correction milieu (re-vérifié sous-ensemble critique 29/30/34/35/36)
- **Échec préexistant** (présent sur `46f4bca` avant lot36) :  
  `test_lot23_creative_world_scenario.py::test_llm_productions_enrich_accepted_world_and_scenario`  
  (`castCharacterIds` contient `npc_new_*` absent de `world.characters`)

### Limites

- Qualification déterministe + fournisseur simulé uniquement.
- Parcours public lot36 : sans `forceComplete` ; manager seulement pour `lobby/advance` et save ; deux joueurs ordinaires pour l’action.
- Lot35 conserve ses facilités documentées (skip seek, forceComplete dans `_open_table`, reprise manager A2) — ne qualifie pas une ouverture complète « deux joueurs ordinaires » pure.
- Pas de recette créative payante ; paramètres pour une future exécution : plafond, max tentatives, modèle à autoriser séparément.

## Recette créative réelle (préparation, non exécutée)

- Provider / modèle : à autoriser
- Max tentatives foundry+critique : 2
- Plafond dépense : à fixer avant run
- Artefacts / invalidations : réutiliser `world_prep_contract` existant
