# JDR v270 — Relances tampon MJ et micro-événements à faible charge

## Principe

La table ne doit pas seulement recevoir un indicateur d’attente pendant que le MJ IA ou la régie cachée génèrent. Le MJ peut aussi produire de vrais petits battements de jeu qui donnent du temps au système :

- une **relance de parole** qui pousse les joueurs à discuter, confronter leurs hypothèses, décider qui parle ou préciser ce qu’ils cachent ;
- un **micro-événement simple** que le MJ peut gérer sans résolution lourde : bruit, regard, objet, silence, changement d’ambiance.

Ces sorties ne sont pas des barres de chargement déguisées. Elles doivent être jouables à la table.

## Contrat runtime

Le manifeste `table_buffer_events_v1` expose :

```text
table_talk_buffer      = relance qui fait parler la table
low_load_scene_event   = micro-événement simple, faible charge MJ
quiet_regie_only       = retenu car résolution bloquante en cours
```

Le résumé `turnComputation` expose maintenant :

```text
turnComputation.tableBufferEvents.manifest
turnComputation.tableBufferEvents.lastBufferEventKind
turnComputation.tableBufferEvents.lastBufferEventTurn
```

La politique est incluse dans :

```text
turnComputation.policy.liveTurnComputation.tableBufferEvents
```

## Règles de sécurité de jeu

Une relance tampon :

- ne résout aucune action ;
- ne fait pas avancer le tour par elle-même ;
- ne prétend pas que le modèle “charge” ou “progresse” ;
- ne révèle pas la cause technique de l’attente ;
- ne remplace pas une demande de jet ou une fenêtre de réaction ;
- laisse la régie PNJ cachée hors du récit principal.

## Relation avec le calcul amorti

La v268 a introduit `turnComputation` pour répartir les travaux cachés. La v270 ajoute une couche plus conviviale : quand un calcul est encore en file, la tranche visible peut être une relance qui produit de la conversation réelle.

Le flux cible devient :

```text
préparation longue acceptée
+ calcul de tour amorti
+ streaming MJ/PNJ/PJ IA si disponible
+ relance tampon quand la table peut parler
+ micro-événement simple quand le MJ doit gagner un battement facile
```

## Surface table

Dans `/table`, les relances tampon apparaissent dans le récit de table comme `Relance MJ`. Le détail technique reste dans le panneau replié de régie, avec l’état :

```text
Relances tampon MJ : actives · parole de table / micro-événement simple
```

