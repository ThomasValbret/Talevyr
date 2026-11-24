# v293 — Guide de playtest multi-genre et utilisation du scénario

## Principe

La préparation automatique n'est pas une suite de scènes à dérouler. Elle constitue un **réservoir causal** que le MJ peut mobiliser lorsque les actions des joueurs le rendent pertinent.

## Trois corridors de référence

### Investigation + Horreur / Réaliste

À vérifier :

- plusieurs pistes réellement disponibles ;
- indices redondants ;
- témoins/archives/traces distingués ;
- vérité cachée seulement côté MJ ;
- échec = coût/pression, pas disparition du scénario ;
- possibilité de quitter la piste la plus évidente.

### Aventure / Fantastique

À vérifier :

- exploration et factions concurrentes ;
- plusieurs accès/approches ;
- ressources/temps/reputation ;
- coopération des PJ IA ;
- combat non obligatoire ;
- lieu ayant une logique cohérente.

### Cyberpunk

À vérifier :

- réseau, identités, logs, trace/heat ;
- accès techniques et sociaux ;
- intermédiaires/factions ;
- `Graphwrite Edge` en `structured_light` avec contrat d'action structuré pour les PJ IA ;
- mixed successes et pression de ressources sans vocabulaire fantasy parasite.

## Réservoir MJ

`_compact_live_scenario_reservoir()` fournit un frame backstage court :

- vérité cachée ;
- front actif ;
- front de réserve ;
- quelques handles player-facing.

Il ne doit jamais être envoyé aux PJ IA ou aux joueurs.

Le choix des handles dépend du geste courant :

- social → témoin/contact ;
- recherche → archive/trace/site ;
- déplacement/infiltration → route/site/accès.

À égalité, les handles tournent avec le tour. Cela limite la tendance à répéter une même piste simplement parce qu'elle est en tête d'une liste.

## Doctrine anti-railroad

Le MJ reçoit explicitement :

1. un handle préparé est une possibilité, pas une obligation ;
2. au plus un élément préparé est poussé par beat ;
3. la vérité cachée n'est révélée qu'après acquisition fictionnelle ;
4. aucun ordre des beats n'est obligatoire ;
5. une bifurcation est acceptée ; un acteur/front existant peut y réagir causalement ;
6. si aucun élément préparé n'est pertinent, le MJ peut simplement laisser la nouvelle branche devenir le jeu.

## PJ IA et systèmes structurés

`Graphwrite Adventure` (`structured`) et `Graphwrite Edge` (`structured_light`, système de référence) donnent aux PJ IA leur protocole :

```
ACTION: <id légal>
TARGET: <id ou vide>
TEXT: <déclaration RP courte>
```

Les systèmes freeform comme `Graphwrite Investigation` restent fiction-first.

Les anciens packs `structured_light` non promus ne changent pas automatiquement de comportement ; cette compatibilité est volontaire.

## Ce que le probe prouve

Le probe v293 utilise un provider scripté afin de rendre causalement attribuables les défauts au runtime. Il vérifie :

- >=10 tours sans blocage ;
- participation de chaque humain/PJ IA ;
- fronts/pistes/routes/vérité préparés ;
- réservoir dans chaque prompt MJ ;
- plusieurs frames de handles ;
- suivi d'une bifurcation humaine ;
- absence de fuite de vérité ;
- Edge structuré ;
- absence de contamination générique détectée.

Il ne constitue pas une évaluation de qualité d'un vrai LLM.

## Commandes

```bash
python -m pytest -q tests/test_v293_multi_genre_playtests_and_scenario_use.py
python qa/jdr_multi_genre_ten_turn_playtest_probe.py
```
