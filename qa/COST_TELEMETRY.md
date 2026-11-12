# Relevés de recettes Talevyr vers Chiasme

L’émetteur est désactivé par défaut hors des runners de recette opt-in. Il
enregistre une tentative par appel fournisseur, conserve les compteurs
disponibles et associe chaque tentative à `run_id` et `step_id`. Les prompts et
réponses peuvent être joints séparément sous `prompt` et `response`; n’ajoutez
pas de clé, jeton, code de partie ou données d’assistant de développement.
Chiasme applique les tarifs datés et ne reçoit aucun coût estimé.

Configuration (jeton d’écriture propre au projet, fichier d’environnement en
permissions 0600) :

```sh
export CHIASME_AI_COST_INGEST_URL='https://api.chiasme.art/api/ai-costs/ingest'
export CHIASME_AI_COST_WRITE_TOKEN='<jeton écriture Talevyr>'
export CHIASME_AI_COST_QUEUE_PATH=/var/lib/talevyr/ai_cost_queue.jsonl
export CHIASME_AI_COST_SERVER_ID=<nom-vps>
```

La file est en JSONL, répertoire 0700 et fichier 0600. Chaque ligne est un
lot `run_batch` schema v2. L’écriture est synchronisée avant HTTPS. La ligne
reste sur disque si le service échoue, si l’accusé est perdu ou s’il n’a pas
le `run_id` attendu. Un retry réutilise le même corps, rapport et identifiants;
Chiasme déduplique le lot et les `attempt_id`.

Mettre en file un lot (rapport expurgé et relevés inclus dans le JSON) puis
vider la file :

```sh
python scripts/ai_cost_queue_runner.py enqueue-batch --project talevyr --file lot.json
python scripts/ai_cost_queue_runner.py flush --project talevyr
```

Les runs actifs enregistrent d’abord leurs tentatives dans la boîte de recette
privée. Finaliser et envoyer un rapport complet ou interrompu :

```sh
python -m qa.cost_telemetry --run-id "$CHIASME_COSTS_RUN_ID" \
  --runner-id "$CHIASME_COSTS_RUNNER_ID" --scenario "$CHIASME_COSTS_SCENARIO" \
  --report /chemin/rapport-expurge.md [--incomplete]
```

Le vidage explicite de la file du runner est aussi disponible :

```sh
python -m qa.cost_telemetry --flush-pending
```

Le protocole utilise HTTPS et un Bearer token d’écriture. Un ack n’est accepté
que pour `ok=true`, `kind=run_batch` et le même `run_id`; `duplicated=true` est
un ack valide d’un renvoi idempotent. `usage_unknown=true` est envoyé quand le
fournisseur n’a pas fourni de compteurs. Les identifiants de requête et
`custom_id` Batch sont conservés lorsque disponibles.
