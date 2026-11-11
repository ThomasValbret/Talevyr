# v292 — Automatic Rich Game Generation & Setup Separation

Version cible : **Graphwrite-RPG 0.2.92**.

## Objectif

Faire de la création automatique de partie le parcours principal : l'utilisateur choisit seulement le type de jeu, l'univers/ambiance, l'époque lorsque pertinente, et la composition de la table. Le moteur doit produire un horizon de monde et un scénario riche en réutilisant les générateurs existants. La configuration provider/LLM reste un domaine technique séparé sur la même page.

## Implémentation

### Intention minimale

Nouveau contrat `minimal_launch_intent_v1` :

- `gameTypes`: aventure / investigation / horreur, combinables ;
- `settingGenre`: réaliste / fantastique / cyberpunk / steampunk / hard science / science-fiction ;
- `era`: conditionnelle ;
- `scenarioMode`: `generate` ou `library` ;
- composition humains/PJ IA ;
- profil de génération.

L'UI v292 envoie explicitement `scenarioMode=generate`. L'API/backend conserve `library` comme défaut lorsqu'un ancien client ne fournit pas le champ, afin de préserver les corridors historiques.

### Génération automatique

Nouveau module `branch_demo/launch_game_generation.py` :

1. normalise l'intention minimale ;
2. choisit un système de règles de référence lorsque `rulesetId` est vide ;
3. appelle le `world_studio` existant pour créer un horizon jouable ;
4. appelle le `campaign_studio` existant pour créer une situation riche ;
5. lie une doctrine de scénario au système de règles ;
6. intègre ensuite la composition réelle de la table au scénario préparé.

La profondeur (`economy`, `balanced`, `rich`) augmente la largeur du monde/scénario sans supprimer le minimum structurel jouable.

### Nouveaux horizons de monde

Le `world_studio` possède désormais des blueprints explicites pour :

- realistic ;
- cyberpunk ;
- steampunk ;
- hard_science ;
- science_fiction.

Ils ne retombent plus silencieusement sur le blueprint fantasy.

### Doctrine par règles

Les scénarios générés enregistrent `ruleDoctrineBinding.scenarioDoctrine`.

Exemple Investigation :

- vérité cachée ;
- lead web ;
- revelation ladder ;
- routes redondantes ;
- interdiction d'une enquête dépendant d'un indice unique derrière un jet.

### Intégration du groupe

Après création/import des PJ :

- taille de groupe ;
- ordre de spotlight ;
- pistes initiales distribuables côté planification MJ ;
- échelle de pression.

Cette couche ne change pas la vérité cachée pour flatter la composition du groupe.

### Provider scenario plan

Le résultat provider ne reste plus un overlay mort :

- fronts provider uniques ajoutés à `preparedScenario.fronts` ;
- beats provider uniques ajoutés à `preparedScenario.narrativeBeats` ;
- résumé/openingPressure enregistrés ;
- `providerOverlay` apparaît dans `_summarize_generation_plan()` et donc dans le contexte live.

`npc_and_cast` dépend maintenant de `scenario_plan`, éliminant la course où le casting pouvait être généré avant le scénario enrichi.

### UI

`/play` sépare maintenant clairement :

**Choix de jeu**
- types combinables ;
- univers/ambiance ;
- époque filtrée selon l'univers ;
- nombre d'humains/PJ IA/MJ ;
- génération automatique ou scénario préparé.

**IA & génération**
- provider ;
- modèle ;
- streaming ;
- coût ;
- arbitrage ;
- diagnostics et rôles IA.

Les sélecteurs bibliothèque/règles/cast/scénario deviennent facultatifs en génération automatique.

## Validation

- `tests/test_v292_automatic_rich_game_generation.py`: **8/8**.
- sous-ensemble règles/playtest/provider v287–v292: **63/63**.
- noyau moderne v277–v292: **166/166**.
- gate historique supporté: **102 passed, 1 deselected** (v271 déjà quarantiné en v291).
- probe `qa/jdr_automatic_game_generation_probe.py`: `status=ok`, `providerCalls=0`.
- Python compile : OK.
- JS `node --check`: OK.
- smoke uvicorn réel : 5 tours, scène résolue, sauvegarde OK, API `0.2.92`.

Probe balanced :

- Investigation+Horreur/Réaliste : 5 régions, 5 factions, 4 fronts, 5 beats, 3 routes, 5 leads, 5 entries ;
- Aventure/Fantasy : même minimum de richesse ;
- Cyberpunk : règles `graphwrite_edge`, horizon/scénario complets.

## Limites assumées

- Le minimum riche est aujourd'hui déterministe et réutilise les générateurs existants ; la qualité littéraire d'un provider réel n'est pas revendiquée par ce probe.
- Les contenus structurels internes restent principalement anglophones ; le rendu table français est ensuite pris en charge par les couches d'ouverture/narration. Une localisation complète des artefacts internes peut venir plus tard.
- Le Campaign Studio n'est pas refondu : il reste secondaire et devra ultérieurement piloter les mêmes services plutôt que devenir un moteur distinct.
- La génération durable multi-checkpoint longue reste un chantier ultérieur ; v292 consolide d'abord la qualité et l'unité du pipeline de création immédiat.
