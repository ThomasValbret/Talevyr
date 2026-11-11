# Table Vivante poor embedding fallback guide

## Purpose

This pass makes memory retrieval useful even when no embedding provider is configured, reachable, or implemented.

The game must not stop because embeddings are absent. The runtime now treats missing embeddings as a degraded but valid memory mode:

```text
classified chunk summaries + keyword index + grep-style lexical retrieval
```

This is intentionally not presented as vector search.

## Runtime contract

The session state now carries:

```json
state.memoryRuntime
```

Important fields:

- `role`: `runtime_context_bridge`
- `activeBackend`: `poor_embedding_summary_grep_v1`
- `vectorBackend`: `vector_adapter_not_configured`
- `adapterStatus`: either `embedding_absent_using_poor_fallback` or `declared_provider_not_called_vector_fallback`
- `effectiveTopK`: retrieval budget used when the caller does not override `topK`
- `chunkSize`: chunk size used by memory ingestion
- `poorFallback.enabled`: `true`
- `poorFallback.mode`: `classified_summary_plus_grep`

## Ingestion behavior

When memory text is ingested, each chunk receives metadata:

```json
metadata.embedding
metadata.poorEmbeddingFallback
```

`metadata.embedding` records the honest adapter status. It does not claim a vector exists.

`metadata.poorEmbeddingFallback` records:

- a collection-derived category, such as `gm_context`, `world_context`, `rules_context`, `npc_context`;
- a short summary extracted from the chunk;
- grep keywords;
- line count;
- character count;
- a classified title.

The launch `chunkSize` now matters for ingestion. If a session declares `chunkSize: 256`, memory ingestion uses that size instead of the previous fixed default.

## Search behavior

`POST /api/play/sessions/{session_id}/memory/search` now returns retrieval metadata:

```json
search.retrieval.backend
search.fallbackIndex
```

Each result may include:

- `fallbackSummary`
- `fallbackCategory`
- `grepMatches`

This makes the fallback inspectable. The UI can show not only “something matched”, but also why and where.

## GM context behavior

The GM memory bridge uses the same fallback-derived summaries in `lastMemoryContext.summaryText`.

Instead of injecting raw chunks only, the context now includes classified lines such as:

```text
[gm_notes · gm_context] Note title: short summary...
```

This is deliberately simple and robust. It is a troubleshooting-grade memory layer for poor/local setups.

## What remains false / not done

This pass does not implement:

- real vector embeddings;
- a vector database;
- external embedding provider calls;
- semantic reranking;
- long-term persistence beyond the current SQLite memory entries already used by the project.

It makes the absence of embeddings survivable and debuggable.
