"""Small persistent embedding adapter over existing SQLite memory metadata."""
from __future__ import annotations

import hashlib
import json
import math

from branch_demo.providers import call_embedding_provider, ProviderCallError
from db.database import get_db


def enabled(runtime: dict) -> bool:
    return bool(runtime.get('vectorEnabled') and runtime.get('provider') and runtime.get('model'))


def embed(runtime: dict, texts: list[str]) -> list[list[float]]:
    return call_embedding_provider(provider=runtime['provider'], model=runtime['model'], texts=texts,
                                   base_url=runtime.get('baseUrl', ''), api_key_env=runtime.get('apiKeyEnv', ''))


def identity(runtime: dict, body: str) -> str:
    source = json.dumps([runtime.get(k, '') for k in ('provider', 'baseUrl', 'model')] + [body], ensure_ascii=False)
    return hashlib.sha256(source.encode()).hexdigest()


def cached_vector(runtime: dict, body: str, vector: list) -> dict:
    return {'fingerprint': identity(runtime, body), 'values': vector}


def cosine(a: list, b: list) -> float:
    if len(a) != len(b):
        raise ValueError('Dimensions embeddings incohérentes.')
    denominator = math.sqrt(sum(x*x for x in a) * sum(x*x for x in b))
    return sum(x*y for x, y in zip(a, b)) / denominator if denominator else 0.0


def score_records(runtime: dict, query: str, records: list[dict]) -> tuple[dict, dict]:
    """Bound each retrieval to a query + at most 64 unindexed chunks.

    Scope is filtered by the caller *before* sending text to the provider.
    Existing vectors survive restart; content/provider/model changes invalidate them.
    On failure the caller continues with its complete lexical index.
    """
    if not enabled(runtime) or not query.strip() or not records:
        return {}, {}
    try:
        query_vector = embed(runtime, [query[:8000]])[0]
        vectors, missing = {}, []
        for row in records:
            metadata = json.loads(row.get('metadata_json') or '{}')
            cached = metadata.get('talevyrVector', {})
            if cached.get('fingerprint') == identity(runtime, row['body']) and isinstance(cached.get('values'), list):
                vectors[row['id']] = cached['values']
            elif len(missing) < 64:
                missing.append(row)
        if missing:
            new_vectors = embed(runtime, [row['body'] for row in missing])
            conn = get_db()
            try:
                for row, vector in zip(missing, new_vectors):
                    vectors[row['id']] = vector
                    # Read the current metadata, so an unrelated concurrent update is retained.
                    current = conn.execute('SELECT metadata_json FROM memory_entries WHERE id = ?', (row['id'],)).fetchone()
                    if current is not None:
                        metadata = json.loads(current[0] or '{}')
                        metadata['talevyrVector'] = cached_vector(runtime, row['body'], vector)
                        conn.execute('UPDATE memory_entries SET metadata_json = ? WHERE id = ?', (json.dumps(metadata), row['id']))
                conn.commit()
            finally:
                conn.close()
        scores = {entry_id: cosine(query_vector, vector) for entry_id, vector in vectors.items()}
        return scores, {'backend': 'provider_vectors_hybrid_v1', 'adapterStatus': 'provider_responded', 'indexedEntries': len(vectors), 'totalEntries': len(records), 'degraded': len(vectors) < len(records)}
    except (ProviderCallError, ValueError, OSError, TypeError):
        return {}, {'backend': 'poor_embedding_summary_grep_v1', 'adapterStatus': 'provider_failed_using_lexical_fallback', 'degraded': True}
