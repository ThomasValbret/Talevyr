# Graphwrite-RPG — Génération automatique riche au lancement (v292)

## Parcours principal

L'utilisateur choisit :

1. type(s) de jeu : Aventure, Investigation, Horreur ;
2. univers/ambiance ;
3. époque si pertinente ;
4. composition humains/PJ IA/MJ ;
5. éventuellement un système de règles, sinon Auto.

Il peut alternativement sélectionner `Utiliser un scénario préparé`.

## Contrat de sortie

La génération automatique doit fournir avant ouverture :

- un horizon de monde avec plusieurs régions et factions ;
- une situation visible et une vérité cachée ;
- plusieurs fronts ;
- plusieurs routes de contingence ;
- des entrées de scène ;
- un réseau de pistes lorsque pertinent ;
- des beats/pressions non obligatoires ;
- une architecture cachée ;
- une doctrine liée aux règles ;
- une intégration des personnages ;
- une première scène dérivée de cette structure.

Économie, Équilibré et Riche changent la profondeur, pas ce minimum.

## Séparation UI

`Choix de jeu` répond à « à quoi joue-t-on ? ».

`IA & génération` répond à « avec quel provider/modèle et quel budget le système va-t-il le produire ? ».

Les deux domaines communiquent pour estimer/limiter la génération mais leurs contrats sont séparés.

## Compatibilité

Le nouveau navigateur envoie `scenarioMode=generate`. Les anciens clients qui ne connaissent pas ce champ restent en comportement historique de bibliothèque/affinité afin de ne pas modifier rétroactivement leurs campagnes.

## Campaign Studio

Il reste secondaire. Il devra plus tard exposer finement ces mêmes primitives (fronts, routes, révélations, acteurs, pressions) sans posséder son propre moteur concurrent.
