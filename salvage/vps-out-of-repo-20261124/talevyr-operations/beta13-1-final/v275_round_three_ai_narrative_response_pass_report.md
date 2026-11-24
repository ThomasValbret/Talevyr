# v275 — Round 3 et actions narratives des PJ IA

## Objectif

Prouver le corridor `1 humain + 2 PJ IA + MJ IA` sur deux rotations complètes,
avec des actions IA produites en réponse à un texte/action narratif humain, puis
atteindre réellement le troisième round.

## Défaut de rotation corrigé

Le runtime traitait `turnCursor = 0` comme une valeur absente lors du bouclage.
Le compteur de round augmentait, mais le dernier PJ IA pouvait rester actif et
rejouer sans rendre la main aux autres acteurs.

Le cycle vérifié est désormais :

`humain → PJ IA 1 → PJ IA 2 → humain → PJ IA 1 → PJ IA 2 → humain (round 3)`

## Réponse narrative vérifiable

- Le contexte visible du PJ IA est filtré selon les règles de visibilité.
- Le dernier apport humain et la dernière conséquence narrative publique sont
  injectés explicitement dans le prompt.
- L'événement d'action conserve ce contexte sous
  `ai_player_narrative_response_v1`.
- Les actions sont typées `ai` et visibles comme `PJ IA` dans le fil de table.
- Un jet public demandé par une action automatisée est résolu par le PJ IA
  concerné afin de ne pas bloquer la rotation.

## Critères de validation

- ordre complet conservé sur deux rounds ;
- quatre actions IA, deux par PJ ;
- deux actions humaines différentes, chacune présente dans exactement deux
  prompts de PJ IA ;
- retour au premier siège avec `round = 3` et `turnCursor = 0` ;
- aucun jet IA public laissé en attente ;
- quatre actions `ai_turn_action` visibles dans `tableNarrative`.

## Limite conservée

Une réaction humaine ouverte par une conséquence mécanique reste un choix de
jeu. Le moteur ne la saute pas silencieusement pour accélérer le corridor.
