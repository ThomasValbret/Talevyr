# Lot24 — Transmission du monde choisi jusqu’au scénario

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Base examinée avant passe :** `07db154`  
**Aucun appel payant. Aucun déploiement bêta.**

## Défaut reproduit (07db154)

Graine `2310`, `scenarioMode=generate`, `settingGenre=hard_science`, `era=far_future`, `gameTypes=["investigation"]` :

| Étape | Observation |
|---|---|
| Pack de lancement (`content.world.gameSnapshot.frame`) | `techLevel=hard_science`, `magicLevel=none`, `era=far_future` |
| `worldPrep.acceptedWorld` après `_world_doc_from_session_content` | `tech=iron`, `magic=medium`, géographie « medieval », `worldReady=true` |
| Même graine, seule `era=industrial` | Monde accepté identique hors horodatage |
| `normalize_launch_intent(realistic, romance)` | `gameTypes → ["adventure"]` (silencieux) |
| `_scenario_provider_prompt_bundle` | `world` réduit à `{id,title,summary}` — pas de contraintes/lieux du monde accepté |

Cause : `_world_doc_from_session_content` régénérait un cadre `generate_world_frame` avec seulement genre/étendue, en ignorant le pack World Studio déjà sélectionné.

## Correctif

1. **Source** — document monde construit depuis `content.world.gameSnapshot` + choix résolus ; complétion uniquement des champs manquants pour packs partiels ; conservation des ids de lieux auteurs.
2. **Activité ≠ cadre** — `romance` conservé dans `KNOWN_ACTIVITY_TYPES` ; fingerprint monde sans `gameTypes` ; fingerprint scénario inclut l’activité.
3. **Planificateur** — `_scenario_provider_prompt_bundle` transmet `constraints`, `places` (ids), géographie/technologies du monde accepté + `activityTypes`.

## Preuves

```bash
cd /tmp/Talevyr
PYTHONPATH=. /opt/talevyr-beta-env/bin/pytest \
  tests/test_lot22_world_prep_priority.py \
  tests/test_lot22_world_prep_normal_path.py \
  tests/test_lot23_creative_world_scenario.py \
  tests/test_lot24_world_choice_transmission.py -v
```

**Résultat :** 21 passed (lots 22 + 23 + 24), 0 failed.

### Extrait avant / après (graine 2310, hard_science, far_future)

**Choix initial (pack) :**
```text
era=far_future  techLevel=hard_science  magicLevel=none
```

**Avant (07db154, monde accepté) :**
```text
technologies: "Tech/magic posture: tech=iron, magic=medium."
geography:   "... hard science frame in a medieval context. Technology resolves at iron; magic resolves at medium ..."
```

**Après (monde stocké + reprise) :**
```text
constraints: era=far_future techLevel=hard_science magicLevel=none
technologies: "Tech/magic posture: tech=hard_science, magic=none, era=far_future."
geography:   "... hard science frame in a far future context. Technology resolves at hard_science; magic resolves at none ..."
```

**Planificateur (requête capturée au fournisseur simulé) :**
```text
world.constraints.era=far_future
world.constraints.techLevel=hard_science
world.constraints.magicLevel=none
world.places[0].id=place.world-les-routes-du-vide-…-orbite-basse.…
world.places[0].name=Orbite basse
world.geography.summary contient "far future" + hard_science / none
```

## Reste à vérifier avec un vrai LLM

- Qualité narrative du plan scénario sous contraintes hard science / romance (simulation seulement ici).
- Ancrage géographique réel des beats/fronts sur les `placeId` acceptés (le transport est prouvé ; la fidélité créative non).
- Recette créative payante inchangée : `docs/qa/LOT22_CREATIVE_RECIPE_PREP.md` — non lancée.
- Lot suivant : refonte schéma `world_foundry` + génération causale des régions (hors scope).
