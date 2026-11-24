# JDR v256 — Provider streaming preparation contract

## Intention

v256 prépare le branchement streaming sans changer la doctrine de récupération provider : le streaming est une couche de transport et d’observabilité, pas un fallback ni une garantie que la partie continue quand le provider échoue.

Le but est que les appels provider longs de préparation puissent bientôt être suivis en direct depuis la salle d’attente : début d’appel, tokens/fragments, warnings, fin, ou échec récupérable.

## Contrat backend

### Provider adapter

`branch_demo/providers.py` expose désormais :

```python
call_chat_provider_stream(...)
```

Providers couverts :

- `ollama` via `/api/chat` avec `stream: true` ;
- `openai` via `/chat/completions` SSE ;
- `openai_compat`, `lm_studio`, `llama_cpp` via `/chat/completions` SSE compatible.

Événements normalisés :

- `start` ;
- `token` ;
- `warning` ;
- `finish` ;
- `done`.

### Runtime state

`state.preparationStream` contient le journal borné :

```json
{
  "version": "preparation_provider_stream_v1",
  "status": "idle|streaming|error_recoverable",
  "seq": 0,
  "activeTaskId": "scenario_plan",
  "events": []
}
```

Chaque événement moteur contient notamment :

- `seq` ;
- `kind` ;
- `taskId` ;
- `provider` ;
- `model` ;
- `text` ;
- `detail`.

Types ajoutés côté moteur :

- `provider_stream_start` ;
- `provider_token` ;
- `provider_stream_warning` ;
- `provider_stream_done` ;
- `provider_stream_error` ;
- `provider_sync_fallback_start` ;
- `provider_sync_done` ;
- `provider_sync_error`.

### Mode par défaut

Par défaut :

```text
providerStreamingMode = observe
```

Donc le système expose la surface SSE et journalise les appels synchrones, mais ne force pas encore le streaming provider. Le streaming actif est enclenché explicitement par :

```text
providerStreamingMode = enabled
```

ou :

```text
providerStreamingMode = auto
```

`auto` est destiné aux providers supportés local/OpenAI-compatible/cloud, mais reste une décision explicite de configuration.

## Endpoint SSE

Nouveau endpoint :

```http
GET /api/play/sessions/{session_id}/preparation/stream?since=0
```

Il émet :

- `event: preparation` pour les événements provider ;
- `event: heartbeat` si rien ne bouge ;
- `event: status` quand la préparation est stable (`done` ou `blocked_recoverable`) et que le flux n’est plus actif.

Le client peut reprendre avec `since=<lastSeq>`.

## Frontend

La salle d’attente ajoute une carte :

```html
#launch-room-provider-stream
```

Elle affiche :

- tâche active ;
- provider/modèle ;
- aperçu des derniers tokens ;
- derniers événements de contrôle ;
- rappel que le flux n’annule pas la récupération provider.

Le frontend ouvre un `EventSource` tant que la salle d’attente est active et ferme le flux à l’entrée en jeu.

## Doctrine inchangée

Le streaming ne doit pas rendre le jeu “indestructible”.

Si le provider produit une sortie invalide, timeout, ou casse en cours de génération :

- la tâche reste `failed_recoverable` ;
- `asyncPreparation.status` devient `blocked_recoverable` ;
- la première scène reste bloquée ;
- l’hôte remplace le provider et relance les tâches bloquées.

## Limites

- Pas encore de streaming obligatoire dans l’UI de configuration.
- Pas de vraie queue distribuée.
- Pas de streaming des appels MJ pendant les tours.
- Le fallback sync après échec de handshake streaming est volontairement limité aux échecs avant token, pour ne pas masquer un stream partiellement cassé.
