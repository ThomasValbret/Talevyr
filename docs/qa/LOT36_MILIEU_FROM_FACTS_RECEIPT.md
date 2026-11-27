# Lot36 — Reçu : milieu gouverné par les faits de lieu (passe cumulative)

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Candidat d’intégration :** `25a6f15f7028bc102966a1a0857544008de3617c`  
**SHA exécuté (suite 22–36) :** `25a6f15f7028bc102966a1a0857544008de3617c`  
**Tête de reprise :** `0418d1c` (code testé précédent `7264604`)  
**Aucun appel payant. Aucun déploiement. Pas de fusion.**  
**Fournisseur :** simulation explicite (`sim` / `sim-lot36` / `local_smoke`).

## Première cause (avant cette passe)

1. **Milieu** — un id physique explicite (`terrestrial_breathable` / `orbital_habitat`) pouvait perdre face aux indices lexicaux du nom (« Habitat… », « Anneau… ») ; l’intimité basculait la physique ; un `requiresResourceController=false` provisoire studio bloquait un fait accepté fonderie.
2. **Casting lot23** — `npc_and_cast` enrichissait seulement `worldPrep.acceptedWorld` ; `accepted_world_document` lisait `reusable+campaign` → PNJ / enrichissements absents de la vue effective ; l’ouverture validait une autre copie.
3. **Parcours public** — le test marquait les tâches `done`, neutralisait le tick et substituait la scène ; formulations de reçu trop fortes sur un « parcours public » réel.

## Corrections

| Zone | Changement |
|---|---|
| `milieu_sketch.py` | Faits physiques explicites > lexical ; intimité → social ; tiers `author` / `accepted_foundry` / `provisional_studio` ; `fold_foundry` écrase le provisoire studio |
| `world_studio.py` / `world_prep_contract.py` | Provenance studio provisoire ; champs auteur transmis via `build_world_document_from_frame` + `fieldProvenance` |
| `world_campaign_layers.py` | Empreinte inclut `milieuFacts` / environnement de lieu ; overlays cast campagne ; `persist_npc_cast_enrichment` |
| `engine.py` | `npc_and_cast` → couche lue (overlays campagne / baseline) ; sync scénario sur la vue effective |
| `world_prep_opening_blockers` | Valide `accepted_world_document` (même vue que le jeu) |
| `inhabited_region.py` | « Je lui demande quand… » = `ask_info` ; engagement explicite = `request_commitment` |
| Tests lot36 | Contre-exemples 3610 ; casting ; négations ; parcours production sans `forceComplete` ni scène forgée |

## Contre-exemples milieu (graine 3610)

| Entrée | Résultat |
|---|---|
| « Habitat de l’Anneau des Spires » + `terrestrial_breathable` | `physicalEnvironment=terrestrial_breathable` (explicit) |
| « Atelier » + `terrestrial_breathable` | terrestre inchangé |
| Café familial / intime / musical + `orbital_habitat` | physique `orbital_habitat` ; social `intimate_or_customary` |
| Studio `requiresResourceController=false` provisoire → fonderie `true` | fonderie gagne (`accepted_foundry`) |

## Casting (lot23)

- Nouveau PNJ et enrichissement d’un existant → overlays campagne (pas le monde scellé).
- `accepted_world_document` / ouverture / scénario voient le même ensemble de personnages.
- Monde réutilisable inchangé → isolation B préservée.
- `test_llm_productions_enrich_accepted_world_and_scenario` : **passed**.

## Parcours public (portée exacte)

- Ticks production uniquement (`forceComplete` absent).
- Première rupture observée puis corrigée : plan scénario aux lieux du monde accepté ; ouverture avec `locationRef` + `initialPositions` du cadre.
- Deux joueurs ordinaires agissent (seek P1, observation P2).
- Effet milieu observé : `orbital_habitat`, livelihood cycle d’air/pression, `requiresResourceController=true` ; contexte MJ expose `Milieu:` / `orbital_habitat`.
- Reprise joueur après save/load (`consult_or_exercise`) ; `campaign/next-scenario` A2 réel.
- B même `worldId`/empreinte ; overlays A absents de B.
- **Limite formulée** : ce test qualifie le parcours avec fournisseur simulé à la frontière d’appel ; pas une recette créative payante.

## Négations (décision canonique)

| Phrase | kind |
|---|---|
| Je vais voir quand je peux arroser. | `consult_or_exercise` |
| Je lui demande quand je peux arroser. | `ask_info` |
| Je ne veux pas arroser. | `refusal_or_abstention` |
| Je lui demande un engagement privé : me promettre… | `request_commitment` |

## Commandes et résultats

```text
SHA exécuté / candidat : 25a6f15f7028bc102966a1a0857544008de3617c
SHA reprise            : 0418d1c59edb92d0ce2c19605a8d1768d0770c5f
Code testé précédent   : 7264604cd00ad92586445252dedec07ef3f9ec18

pytest tests/test_lot36_milieu_from_facts.py \
       tests/test_lot23_creative_world_scenario.py::test_llm_productions_enrich_accepted_world_and_scenario -q
# 15 passed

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
# 133 passed, 0 failed, 0 skipped
```

Preuves JSON : `qa/runtime/v282/lot36_case_{a,b,c,d}.json`, `lot36_negations.json`, `lot36_public_path.json`.

## Limites restantes

- Qualification déterministe + fournisseur simulé uniquement.
- Lot35 conserve ses facilités documentées (`forceComplete` dans `_open_table`, etc.) — hors portée de cette passe.
- Pas de recette créative payante ; paramètres pour une future exécution : plafond, max tentatives, modèle à autoriser séparément.
- Désaccords entre faits physiques explicites de même tier restent signalés (`explicit_conflict`) mais le premier kind est encore retenu pour le sketch.
