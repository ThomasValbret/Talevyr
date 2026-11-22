# Lot25 — Première région jouable

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Base examinée :** `d87b280`  
**Aucun appel payant. Aucun déploiement bêta.**

## Défauts reproduits

1. **Bootstrap public voidfront** — `POST /api/play/bootstrap` avec seul `worldId=voidfront_transhuman` (sans `settingGenre` / `era`). Le schéma injectait `settingGenre='fantasy'`, lu comme choix explicite → station médiévale fantasy. Le test HTTP lot24bis forçait déjà `science_fiction` / `far_future`.
2. **Foundry** — le prompt demandait parfois `aim` alors que l’intégration lit `agenda` ; une route vers un lieu inexistant pouvait rester « valide » sans statut.

## Correctifs

1. **Entrée publique** — `_explicitFields` (`model_fields_set`) distingue défaut de schéma et choix de table. Sans `settingGenre` explicite, inférence via métadonnées pack (`setting_genre_from_pack` : frame / themeHints / sceneTags / titre), sans table par `worldId`. Hybride volontaire (`fantasy` + voidfront) reste `explicit`.
2. **Région jouable** — deux lieux acceptés, trajet conditionné (durée + accès), usage ordinaire, habitant dépendant, fait témoin vérifiable ; templates par genre, noms issus du monde.
3. **Alignement** — représentation commune `playableRegion` ; foundry enrichit les mêmes lieux ; `aim`→`agenda` ; `destinationStatus` ∈ {resolved, unexplored, broken} ; échec de validation nomme `placeId` / destination sans régénérer le monde accepté.
4. **Branchement** — scénario / MJ / PNJ reçoivent la liaison via prompts et `role_context` ; seul le témoin a le fait.

## Preuve de jeu (simulée)

Sur Voidfront (pressurisation / airlock) vs Sunfall (gué / demi-quart) : la différence de déplacement et de connaissance subsiste après masquage des noms propres.

Sur Voidfront, un PJ scelle le passage pendant la fenêtre d’accès — action absente des `openApproaches`. Le MJ consulte le lien région dans `gm_presenter` ; `location_state` `sealed_during_cycle` est enregistré ; après sauvegarde / reprise, le sceau et la routine du lien restent observables.

**Réponses simulées :** provider `sim` / `local_smoke` pour `scenario_plan` (fixture `simulate_llm_scenario_plan_response`) ; pas d’appel payant ; conséquence appliquée via le registre canonique (pas de MJ LLM live).

## Commandes

```bash
PYTHONPATH=. /opt/talevyr-beta-env/bin/pytest \
  tests/test_lot25_playable_region.py \
  tests/test_lot24bis_library_world_playable.py \
  tests/test_lot24_world_choice_transmission.py \
  tests/test_lot22_world_prep_*.py \
  tests/test_lot23_creative_world_scenario.py -q
```

**Résultat :** 49 passed.

### Avant / après (voidfront, sans settingGenre)

| | Avant (d87b280) | Après |
|---|---|---|
| `settingGenreSource` | explicit (défaut schéma) | pack_compat |
| cadre | fantasy / medieval | science_fiction / far_future / posthuman |
| trajet région | gué / demi-quart | fenêtre de pressurisation / cycle airlock |
