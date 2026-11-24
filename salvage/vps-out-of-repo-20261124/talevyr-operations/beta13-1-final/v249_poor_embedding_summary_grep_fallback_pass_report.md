# v249 — Poor embedding summary/grep fallback

## Intent

The previous memory/embedding work made the launch declaration visible, but a missing embedding provider still needed a practical degraded path. This pass adds a low-cost fallback memory mode suitable for poor/local setups:

```text
classified summaries + keyword index + grep-style retrieval
```

## Implemented

### 1. Explicit memory runtime contract

Added `normalize_memory_runtime()` in `branch_demo/memory_cluster.py`.

The runtime now exposes:

- `activeBackend = poor_embedding_summary_grep_v1`
- `vectorBackend = vector_adapter_not_configured`
- `adapterStatus`
- `effectiveTopK`
- `chunkSize`
- `poorFallback.enabled = true`

### 2. Classified fallback metadata on memory chunks

Every ingested chunk now stores:

- `metadata.embedding`
- `metadata.poorEmbeddingFallback`

The fallback metadata contains:

- category by collection;
- short summary;
- grep keywords;
- line/character counts;
- classified title.

### 3. Chunk size is now operational

The session `embeddingPlan.chunkSize` now governs memory ingestion.

### 4. Search exposes fallback traces

`search_memory()` now returns:

- `search.retrieval`
- `search.fallbackIndex`
- result-level `fallbackSummary`
- result-level `fallbackCategory`
- result-level `grepMatches`

### 5. Runtime exposure

The fallback appears in:

- `state.memoryRuntime`
- `state.memoryCluster.memoryRuntime`
- `GET /memory`
- `POST /memory/ingest`
- `POST /memory/search`
- `lastMemoryContext.memoryRuntime`
- `debug.memoryRuntime`
- `lobby.launchCorridor.memoryRuntime`

### 6. UI visibility

The launch room now displays:

- memory backend;
- effective topK;
- chunk size;
- whether the summary+grep fallback is active.

The Memory Studio shows runtime and grep lines for matched results.

## Files touched

- `branch_demo/memory_cluster.py`
- `branch_demo/engine.py`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/memory-studio.js`
- `tests/test_v249_poor_embedding_summary_grep_fallback.py`
- `docs/jdr_poor_embedding_summary_grep_fallback_guide.md`
- `docs/jdr_memory_connector_roadbook.md`
- `docs/jdr_lab_notebook.md`

## Validation

```bash
python3 -m py_compile branch_demo/providers.py branch_demo/ai_launch_plan.py branch_demo/router.py branch_demo/engine.py branch_demo/content.py branch_demo/memory_cluster.py main.py tests/test_v249_poor_embedding_summary_grep_fallback.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/memory-studio.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v249_poor_embedding_summary_grep_fallback.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py tests/test_v249_poor_embedding_summary_grep_fallback.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v247_game_loop_creation_turns_end_and_wiring.py
```

Results:

```text
static checks OK
v249: 2 passed
v245+v246+v249: 11 passed
v247: 1 passed
```

## Limits

- Still no real vector adapter.
- Still no external embedding call.
- Still no Playwright browser QA.
- This pass makes the memory system survivable and inspectable, not semantically optimal.
