# Passe v269 — Live turn streaming MJ / PNJ / PJ IA

## Objectif

La v268 répartissait déjà du calcul en arrière-plan, mais les voix de table restaient trop peu présentes pendant les tours : le joueur attendait souvent la réponse complète avant d’entendre le MJ ou un PNJ.

La v269 branche un flux incrémental côté tour pour que les sorties MJ / PNJ / PJ IA soient visibles au fil de la génération provider, puis consolidées dans le récit de table final.

## Changements backend

- Ajout de `state.turnStream` :
  - version `live_turn_provider_stream_v1` ;
  - statut `idle / streaming / error_recoverable` ;
  - événements séquencés ;
  - rôle actif ;
  - speaker actif ;
  - texte tokenisé.
- Ajout de `get_turn_stream_bundle(session_id, since_seq=...)`.
- Ajout endpoint SSE :
  - `GET /api/play/sessions/{session_id}/turn/stream`
- Branchement streaming dans `_call_provider_with_runtime_cfg` pour les rôles :
  - `gm_presenter` ;
  - `npc_director` ;
  - `companion_director` ;
  - `narrator`.
- Ajout de `turnProviderStreamingMode` / `liveTurnStreamingMode` :
  - `auto` par défaut ;
  - `enabled` ;
  - `disabled` ;
  - `observe`.
- Ajout de budgets de tour dédiés :
  - `live_turn_provider_budget_v1` ;
  - timeout local plus long, mais streamé ;
  - limites tokens selon rôle.
- En cas d’échec tardif après tokens :
  - commit partiel possible ;
  - événement `turn_partial_committed` ;
  - le récit final reste prioritaire.

## Changements frontend table

- Ajout du bloc :
  - `#table-live-turn-stream`
- La table ouvre un `EventSource` vers :
  - `/api/play/sessions/{session_id}/turn/stream`
- Le flux affiche une réponse provisoire :
  - “MJ écrit maintenant” ;
  - “PNJ écrit maintenant” ;
  - “PJ IA écrit maintenant”.
- À la fin, le texte final reste dans `Récit de table` via `tableNarrative`.
- La régie technique reste repliée.

## Régie cachée

La v269 ne supprime pas les événements cachés de v268. Les rumeurs, propagations PNJ et recalculs de crédibilité restent actifs dans `hidden_regie_ledger_v1`. Ils ne reviennent pas dans le récit principal.

## Validation

```bash
python3 -m py_compile branch_demo/engine.py branch_demo/router.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/memory-studio.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q \
  tests/test_v260_living_conversation_reaction_loop.py \
  tests/test_v261_spontaneous_mj_reply_after_message_submit.py \
  tests/test_v267_table_first_narrative_feed.py \
  tests/test_v268_turn_compute_amortization_and_hidden_regie.py \
  tests/test_v269_live_turn_streaming_mj_pnj.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v245...tests/test_v269...
```

Résultats :

- focused v260-v269 : `12 passed`
- targeted v245-v269 : `63 passed`

## Limites

- Pas encore de QA navigateur Playwright réelle.
- Le flux live est un flux d’événements/tokens, pas encore une orchestration multi-worker distribuée.
- Le mode `auto` dépend encore du provider configuré et de sa capacité à streamer.
