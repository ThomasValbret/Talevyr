# JDR v269 — Live turn streaming MJ / PNJ / PJ IA

## Principe

Pendant les tours, le joueur ne doit pas attendre en silence que le provider ait fini toute la réponse. La table doit entendre le MJ, les PNJ ou les PJ IA apparaître progressivement.

La v269 ajoute donc un flux distinct de celui de préparation :

```text
preparationStream = génération avant partie
turnStream       = voix vivantes pendant les tours
```

## Contrat runtime

`state.turnStream` expose :

```text
version: live_turn_provider_stream_v1
status: idle | streaming | error_recoverable
seq: numéro d’événement
activeRole: gm_presenter | npc_director | companion_director | narrator
activeSpeaker: MJ | PNJ | PJ IA
activeTaskId: identifiant de l’appel courant
events: événements récents
```

Événements principaux :

```text
turn_stream_start
turn_token
turn_stream_done
turn_stream_warning
turn_stream_error
turn_sync_done
turn_sync_error
turn_partial_committed
```

## Endpoint SSE

```http
GET /api/play/sessions/{session_id}/turn/stream?since=0
```

Le frontend `/table` ouvre cet endpoint avec `EventSource`.

## Comportement frontend

La table affiche un bloc provisoire :

```text
MJ écrit maintenant
PNJ écrit maintenant
PJ IA écrit maintenant
```

Ce bloc montre les tokens reçus. Quand la réponse est terminée, le récit validé apparaît dans :

```text
Récit de table
```

Le bloc provisoire disparaît ensuite doucement.

## Modes de streaming

Le moteur accepte :

```text
turnProviderStreamingMode = auto | enabled | disabled | observe
liveTurnStreamingMode     = auto | enabled | disabled | observe
```

Par défaut :

```text
auto
```

Le mode `auto` active le streaming pour les rôles de voix de table quand le provider semble compatible.

## Relation avec la régie cachée

La v269 ne supprime pas la régie cachée. Les événements PNJ, rumeurs et crédibilité continuent d’être calculés dans :

```text
hidden_regie_ledger_v1
turnComputation
```

Ils ne sont simplement pas rendus dans le récit principal.

## Relation avec le calcul amorti

La v268 répartit le calcul sous le capot. La v269 ajoute la couche perceptive : pendant que le calcul/LLM travaille, la table reçoit des morceaux de voix et des pulses utiles.

La logique cible devient :

```text
préparation longue acceptée avant partie
+ calcul live amorti par tranches
+ streaming MJ/PNJ/PJ IA pendant les réponses
+ récit final consolidé dans tableNarrative
```
