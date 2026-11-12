# Relevés de coûts des recettes Talevyr

Le collecteur Chiasme reçoit un seul lot par `run_id`. Chaque appel réellement
effectué par l’adaptateur Talevyr produit une ligne avec `attempt_id` neuf,
modèle et mode retournés par le fournisseur, statut, identifiant de requête et
compteurs disponibles. Les réponses Batch doivent conserver leur `custom_id`.
Les prompts et réponses sont joints séparément sous `content.system_prompt`,
`content.user_prompt` et `content.response`; ils ne sont pas copiés dans
l’historique de la partie. Les clés et jetons usuels sont expurgés. Ne placez
pas de documents, pièces jointes ou données d’assistant de développement dans
le rapport ou le contexte d’une recette.

L’émission est inactive par défaut. Pour un runner de recette seulement,
configurer dans son environnement isolé :

```sh
export CHIASME_COSTS_RUNNER=1
export CHIASME_COSTS_RUN_ID='recette-talevyr-20261112-a'
export CHIASME_COSTS_RUNNER_ID='talevyr-qa'
export CHIASME_COSTS_SCENARIO='Nom court de la recette'
export CHIASME_COSTS_STEP_ID='partie-1-tour-03'
export CHIASME_COSTS_ENDPOINT='https://<endpoint-fourni-par-Chiasme>'
export CHIASME_COSTS_WRITE_TOKEN='<jeton-ecriture-projet>'
```

Le répertoire de file par défaut est
`~/.local/state/talevyr/qa-cost-outbox` (répertoire 0700, fichiers 0600,
écriture atomique et fsync avant envoi). Le run reste en `.pending.json` tant
qu’un accusé JSON n’indique pas le même `run_id` avec `accepted`,
`already_accepted` ou `acknowledged: true`. Les retries utilisent
`Idempotency-Key: Talevyr:<run_id>` et le même corps persisté. Un run déjà
finalisé ne peut pas être modifié. Au lancement d’une recette interrompue,
passer `--incomplete`.

À la fin, préparer un rapport Markdown expurgé puis finaliser/envoyer :

```sh
python -m qa.cost_telemetry --run-id "$CHIASME_COSTS_RUN_ID" \
  --runner-id "$CHIASME_COSTS_RUNNER_ID" --scenario "$CHIASME_COSTS_SCENARIO" \
  --report /chemin/rapport-expurge.md [--incomplete]
```

Si l’envoi échoue après finalisation, renvoyer les lots en file (sans réécrire
les rapports ni créer une nouvelle tentative fournisseur) :

```sh
python -m qa.cost_telemetry --flush-pending
```

Le programme refuse les endpoints non HTTPS. `usage` vaut `null` si aucun
compteur fournisseur n’est disponible. Il normalise les compteurs OpenAI et
Ollama sans estimer les tokens ou prix manquants. Aucun identifiant Chiasme
n’est embarqué dans le dépôt.
