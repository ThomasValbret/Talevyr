# v293 — Multi-Genre Playtests & Scenario Utilization

Version cible : **Graphwrite-RPG 0.2.93**.

## Objectif

Tester le générateur automatique v292 dans trois parties volontairement très différentes, avec **2 à 3 PJ IA**, pendant au moins une dizaine de tours, afin de vérifier non seulement que le dossier scénaristique est riche mais qu'il est réellement utilisable en jeu sans transformer la préparation en rail narratif.

Corridors :

1. Investigation + Horreur / Réaliste / XIXe — 1 humain + 2 PJ IA ;
2. Aventure / Fantastique / médiéval — 1 humain + 3 PJ IA ;
3. Aventure / Cyberpunk / proche futur — 1 humain + 2 PJ IA.

Le provider du probe est **scripté** pour isoler le comportement du runtime. Cette passe ne revendique donc pas une mesure de qualité littéraire d'un modèle réel.

## Défauts trouvés avant correction

Le premier run volontairement non corrigé a révélé plusieurs défauts que les tests structurels v292 ne voyaient pas :

- la structure générée était riche, mais des formulations génériques du Campaign Studio contaminaient parfois les genres : vocabulaire de rituel/foi ou `proof or plunder` dans un scénario Cyberpunk ;
- le prompt MJ live n'exposait pas suffisamment le réseau de pistes et la vérité backstage pour exploiter la richesse déjà générée ;
- un même premier handle pouvait être répété et donner l'impression que le MJ poussait toujours la même piste ;
- `Graphwrite Edge` est `structured_light`, mais le protocole d'action structuré des PJ IA n'était activé que pour `structured` : un PJ cyberpunk pouvait donc produire une action demandant une cible sans fournir de cible et bloquer la boucle ;
- l'inférence freeform française reconnaissait insuffisamment certaines déclarations d'enquête/sociales.

## Corrections

### Spécialisation de genre du lancement automatique

`branch_demo/launch_game_generation.py` conserve la richesse produite par le Campaign Studio, puis spécialise la surface causale du scénario de lancement selon l'intention minimale.

Cette couche n'est utilisée que pour le chemin de génération automatique minimal et ne remplace pas les scénarios de bibliothèque/auteur.

#### Investigation/Horreur réaliste

Le scénario est orienté vers :

- institution et effacement des preuves ;
- témoignages contradictoires ;
- archives et traces ;
- pression temporelle ;
- phénomène non expliqué ;
- réseau de pistes redondantes plutôt qu'indice unique.

#### Aventure fantastique

Le scénario est orienté vers :

- route, site et exploration ;
- factions rivales ;
- ressources et retour ;
- règles cohérentes du lieu ;
- pactes/dettes locales ;
- plusieurs modes d'approche sans combat obligatoire.

#### Cyberpunk

Le scénario est orienté vers :

- logs, identités et biométrie ;
- intermédiaires/brokers ;
- trace réseau et heat ;
- dette opérationnelle ;
- quartier et infrastructure ;
- accès techniques et sociaux alternatifs.

La spécialisation garde `fronts`, `leadWeb`, `revelationLadder`, `contingencyRoutes`, `narrativeBeats`, `entryFrames` et `hiddenArchitecture` comme structures causales, pas comme chapitres imposés.

### Réservoir scénaristique MJ live

Nouveau frame borné :

`_compact_live_scenario_reservoir(state, action_text)`.

Il est réservé au prompt MJ et contient :

- vérité cachée backstage ;
- front actif ;
- front de réserve ;
- au plus trois handles player-facing parmi les pistes préparées.

Le frame impose explicitement :

- préparation = réservoir, pas script ;
- au plus un handle/front préparé par beat lorsqu'il est pertinent ;
- aucune révélation de la vérité cachée avant qu'elle soit gagnée ;
- aucun ordre obligatoire des beats ;
- si les joueurs bifurquent, faire réagir causalement le monde existant ou laisser la bifurcation vivre au lieu de les ramener au plan.

Les handles sont sélectionnés selon l'action courante : social/témoins, recherche/archives/traces, déplacement/infiltration/sites. Les égalités tournent avec le numéro de tour pour éviter de pousser continuellement la même piste.

### PJ IA Edge

Le protocole d'actions structurées v288 couvre désormais `structured_light` **uniquement pour les systèmes de référence modernes**. Ainsi `graphwrite_edge` reçoit :

- actions légales ;
- coûts ;
- cibles ;
- `ACTION/TARGET/TEXT` dans le même appel.

Les anciens packs `structured_light` comme `d20_light` gardent leur comportement historique ; cette restriction a été ajoutée après qu'un run complet v277–v293 a détecté une régression de compatibilité.

### Français freeform

L'inférence d'action reconnaît davantage de formulations françaises : attaque, fouille/recherche/analyse, furtivité, négociation/interrogatoire, résistance.

Cela améliore notamment `Graphwrite Investigation`, qui reste fiction-first et n'est pas transformé en menu d'actions.

## Résultats du playtest final

### Investigation + Horreur / Réaliste

- 11 tours ;
- 0 blocage ;
- participation : PJ IA 4 + 4, humain 3 ;
- 3 fronts, 4 pistes, 3 routes ;
- vérité cachée présente ;
- 11/11 prompts MJ contiennent le réservoir et l'instruction anti-railroad ;
- 7 cadres de handles distincts ;
- 4 pistes préparées exercées par le provider scripté ;
- bifurcation humaine suivie ;
- aucune fuite de vérité cachée ;
- aucune contamination générique détectée.

### Aventure / Fantastique

- 11 tours ;
- 0 blocage ;
- 1 humain + 3 PJ IA, chacun intervient au moins deux fois ;
- 3 fronts, 4 pistes, 3 routes ;
- 11/11 prompts MJ avec réservoir + anti-railroad ;
- 6 cadres de handles distincts ;
- 8 prompts PJ IA structurés ;
- vérité cachée non divulguée.

### Cyberpunk

- 11 tours ;
- 0 blocage ;
- participation : PJ IA 4 + 3, humain 4 ;
- 3 fronts, 4 pistes, 3 routes ;
- 11/11 prompts MJ avec réservoir + anti-railroad ;
- 4 cadres de handles distincts ;
- 7 prompts PJ IA structurés `Graphwrite Edge` ;
- aucune fuite de vérité ;
- aucune contamination fantasy/gothique générique détectée.

### Agrégat

- **33 tours cumulés** ;
- **0 blocage** ;
- **7 PJ IA** répartis sur les trois tables ;
- réservoir MJ présent sur **33/33 beats narratifs** ;
- bifurcation volontaire testée dans chaque scénario ;
- vérité cachée jamais exposée dans le texte public du probe.

## Interprétation

Cette preuve établit que la richesse produite par v292 peut maintenant atteindre le MJ live sous une forme bornée et contextuelle, que les trois genres ne reposent plus sur la même couche lexicale générique, et que les PJ IA Edge participent sans casser la boucle.

Elle ne démontre pas encore :

- qu'un modèle réel choisira spontanément les meilleurs handles ;
- que la narration sera littérairement riche ;
- qu'une heure de jeu donnera une sensation subjective de non-railroading ;
- que tous les fronts/pistes seront utilisés naturellement plutôt que parce que le probe les sollicite.

Le probe scripté vérifie le **corridor et les affordances**, pas la qualité cognitive/ludique d'un LLM donné.

## QA

- `tests/test_v293_multi_genre_playtests_and_scenario_use.py` : **7/7** ;
- bloc directement concerné v288–v293 : **57/57** ;
- noyau moderne v277–v293 : **173/173** ;
- gate historique supporté : **102 passed, 1 deselected** (helper v271 déjà quarantiné) ;
- `qa/jdr_multi_genre_ten_turn_playtest_probe.py` : `status=ok` ;
- smoke HTTP réel : 5 tours, scène résolue, sauvegarde OK ; API **0.2.93**.

## Limites et suite

La prochaine preuve de valeur ne devrait plus être un provider scripté. Il devient pertinent de tester ces mêmes trois corridors avec au moins un vrai modèle de qualité et un provider local/cloud, en gardant les mêmes métriques structurelles mais en ajoutant des annotations humaines : agency, diversité des PJ IA, qualité des amorces, sentiment de railroading, cohérence des révélations et envie de poursuivre la partie.
