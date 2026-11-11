# v276 — Boucle de clarification pour destinataire IA

## Contrat de jeu

Lorsqu’un joueur courant humain ou IA adresse une parole/action à un PJ IA ou
au MJ IA, le runtime exécute une chaîne en deux prompts avant l’arbitrage :

1. `CLARITY_GATE_STAGE_1` juge uniquement si le destinataire peut identifier
   l’action, la demande et les référents sans les inventer ;
2. `CLARITY_GATE_STAGE_2`, exécuté seulement si le verdict est clair,
   reformule l’entrée pour le destinataire en ajoutant le contexte pertinent de
   la scène et du personnage, sans changer l’intention.

Le texte original reste la seule formulation publique. La reformulation est un
artefact interne destiné aux prompts du MJ/PJ IA et n’est pas projetée vers la
vue joueur.

## État `recipient_clarification_runtime_v1`

- `idle` / `accepted` : aucune répétition ne bloque le tour ;
- `awaiting_repeat` : le destinataire IA a demandé de répéter ;
- `skipped` : le tour a été passé par vote humain ou par épuisement des essais.

Pendant `awaiting_repeat` :

- aucune conséquence fictionnelle n’est appliquée ;
- aucun budget d’action n’est dépensé ;
- aucun jet lié à l’intention n’est créé ;
- la relance manuelle MJ/PNJ et le passage manuel du tour sont bloqués ;
- le même auteur peut reformuler pour le même destinataire ;
- les humains peuvent voter via
  `POST /api/play/sessions/{session_id}/clarification/vote-skip`.

Le vote est lié au `seatId` et au personnage humain contrôlé. Le seuil est une
majorité absolue ou l’unanimité selon les paramètres de partie. Avec un seul
humain, un vote suffit.

## Paramètres de partie

```json
{
  "clarificationPolicy": {
    "enabled": true,
    "maxAttempts": 3,
    "skipVoteMode": "majority",
    "onMaxAttempts": "skip_current_turn"
  }
}
```

`maxAttempts` est borné entre 1 et 8. Le dernier essai incompréhensible passe
automatiquement le tour du joueur courant. L’interface de création expose ces
paramètres sans JSON manuel.

## Destinataire cognitif

- acteur explicitement adressé de type `ai` : le PJ IA est destinataire ;
- PNJ ou table sans destinataire explicite en mode `ai_gm`/`all_ai_table` : le
  MJ IA est destinataire et peut médiatiser le PNJ ;
- humain explicitement adressé : pas de filtre IA ;
- parole de table/OOC : pas de filtre IA ;
- parole hors tour : elle ne peut pas ouvrir une attente bloquante et geler le
  détenteur actuel de l’initiative.

## Dégradation sans fournisseur

Si aucun fournisseur n’est disponible ou si la réponse structurée du premier
prompt est inutilisable, un juge déterministe conservateur détecte uniquement
les entrées vides ou purement déictiques (`ça`, `là`, `do it`, etc.). Une entrée
ordinaire est laissée passer afin d’éviter de transformer le système en
correcteur de style. Si le second prompt échoue, la reformulation interne ajoute
seulement le destinataire et le lieu avant de conserver intégralement le texte
original.

## Confidentialité

La projection `/view` supprime `clarificationRuntime`, `recipientContext` et
`contextualizedInput`, puis expose uniquement
`recipient_clarification_public_v1` : question, compteur d’essais, compteur de
votes et permissions du spectateur courant.

