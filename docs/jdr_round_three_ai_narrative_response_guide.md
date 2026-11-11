# Round 3 et réponses narratives des PJ IA

## Contrat v275

Le corridor solo de référence utilise un humain, deux PJ IA et un MJ IA.
Pendant deux rounds complets :

1. l'humain déclare une action narrative ;
2. chaque PJ IA reçoit explicitement le dernier apport humain et la dernière
   conséquence narrative publique ;
3. chaque PJ IA produit puis résout sa propre action ;
4. l'initiative revient à l'humain au début du round suivant.

Après le second cycle, l'état attendu est `round = 3`, `turnCursor = 0`, avec
l'humain redevenu acteur actif.

## Contexte de réponse

Chaque action automatisée porte un contexte `ai_player_narrative_response_v1` :

- `sourceRound` : round dans lequel le PJ IA répond ;
- `humanInput` : dernier texte/action humain visible par ce PJ ;
- `narrativeStimulus` : dernière conséquence MJ/PNJ publique ;
- `contextBound` : vrai lorsqu'au moins un stimulus concret existe.

Le prompt du `companion_director` reçoit les mêmes ancres sous les rubriques
`Human narrative/action to answer` et `Latest public narrative/world response`.
Les événements privés destinés à un autre acteur ne sont pas inclus.

## Actions et jets IA

Une sortie de PJ IA est envoyée comme `declared_intent`, donc elle constitue une
action de tour et non une simple réplique décorative. Si l'arbitrage demande un
jet public pour ce PJ IA, `advance_ai_table` le résout pour cet acteur avant de
rendre la main. Une fenêtre de réaction humaine réellement ouverte reste, elle,
un choix humain et n'est pas supprimée automatiquement.

## Visibilité

L'action principale est inscrite dans l'historique avec :

- `type = ai` ;
- `source = ai_turn_action` ;
- `details.messageClass = ai_turn_action`.

Elle apparaît ainsi comme `PJ IA` dans `tableNarrative`, au lieu d'être
incorrectement présentée comme une action de joueur humain.
