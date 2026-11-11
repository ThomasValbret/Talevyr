# v256 — Provider streaming preparation contract

## Résumé

Cette passe prépare le branchement streaming des appels provider de préparation, sans renoncer à la doctrine recovery-first. Le streaming est maintenant un contrat réel côté provider adapter, runtime state, endpoint SSE et salle d’attente.

## Changements principaux

- ajout de `call_chat_provider_stream(...)` ;
- support streaming pour Ollama, OpenAI, OpenAI-compatible, LM Studio, llama.cpp ;
- ajout de `state.preparationStream` ;
- journalisation des événements provider avec séquence `seq` ;
- ajout de `GET /api/play/sessions/{session_id}/preparation/stream` ;
- ajout d’une carte frontend `Flux provider préparation` dans la salle d’attente ;
- ajout de `providerStreamingMode` dans la requête de bootstrap ;
- mode par défaut `observe` pour éviter de forcer le streaming en production locale avant choix explicite ;
- mode explicite `enabled` ou `auto` pour activer le stream provider ;
- fallback sync uniquement si le handshake streaming échoue avant tout token ;
- conservation des échecs récupérables si le provider échoue réellement.

## Fichiers touchés

- `branch_demo/providers.py`
- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v256_provider_streaming_preparation_contract.py`
- `docs/jdr_provider_streaming_preparation_contract_guide.md`
- `docs/jdr_lab_notebook.md`

## Validation

```bash
python -m py_compile branch_demo/providers.py branch_demo/engine.py branch_demo/router.py main.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/memory-studio.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q \
  tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py \
  tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py \
  tests/test_v247_game_loop_creation_turns_end_and_wiring.py \
  tests/test_v249_poor_embedding_summary_grep_fallback.py \
  tests/test_v250_provider_stability_party_code_and_launch_ambience.py \
  tests/test_v251_launch_progress_real_generation_truth.py \
  tests/test_v252_async_preparation_launch_worker.py \
  tests/test_v253_async_preparation_connector_consolidation.py \
  tests/test_v254_provider_recovery_first_scenario_plan.py \
  tests/test_v255_provider_budgets_npc_opening_branching.py \
  tests/test_v256_provider_streaming_preparation_contract.py
```

Résultat :

```text
26 passed
```

## Limites

- pas encore de toggle UI de configuration streaming ;
- pas encore de streaming des tours de jeu ;
- pas de vraie queue distribuée ;
- pas de QA navigateur Playwright.

## Suite logique

Brancher le streaming actif sur un contrôle de lancement lisible : choix `observe / auto / enabled / disabled`, puis tester avec un provider local réel Ollama ou LM Studio.
