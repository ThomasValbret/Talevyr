from __future__ import annotations

import json
import re
import uuid
from collections import defaultdict
from typing import Any

from db.database import get_db
from branch_demo import memory_vectors

TOKEN_RE = re.compile(r"[a-zA-Z0-9_\-']+")

POOR_EMBEDDING_BACKEND = 'poor_embedding_summary_grep_v1'
VECTOR_BACKEND_PLACEHOLDER = 'vector_adapter_not_configured'
MEMORY_STOPWORDS = {
    'avec', 'dans', 'pour', 'sans', 'mais', 'donc', 'ainsi', 'alors', 'plus', 'moins', 'tout', 'tous', 'toute', 'toutes',
    'the', 'and', 'for', 'with', 'that', 'this', 'from', 'into', 'onto', 'their', 'they', 'them', 'then', 'than',
    'les', 'des', 'une', 'aux', 'sur', 'est', 'sont', 'être', 'comme', 'qui', 'que', 'quoi', 'dont', 'elle', 'lui',
}
COLLECTION_CATEGORY_LABELS = {
    'player_biography': 'actor_biography',
    'world_lore': 'world_context',
    'campaign_frame': 'scenario_context',
    'rules_reference': 'rules_context',
    'npc_notes': 'npc_context',
    'source_material': 'source_context',
    'gm_notes': 'gm_context',
}

DEFAULT_COLLECTION_BLUEPRINTS: list[dict[str, Any]] = [
    {
        'key': 'player_biography',
        'title': 'Player biographies',
        'kind': 'player_bio',
        'labels': ['character', 'biography', 'player'],
        'description': 'Player biographies, motives, and private notes that should not be mixed with world lore.',
    },
    {
        'key': 'world_lore',
        'title': 'World lore',
        'kind': 'world_lore',
        'labels': ['world', 'cosmology', 'setting'],
        'description': 'World foundations, cosmology, social constraints, species, factions, and era truths.',
    },
    {
        'key': 'campaign_frame',
        'title': 'Campaign frame',
        'kind': 'campaign_frame',
        'labels': ['campaign', 'arc', 'scenario'],
        'description': 'Campaign skeleton, fronts, secrets, objectives, danger, and opening pressure.',
    },
    {
        'key': 'rules_reference',
        'title': 'Rules reference',
        'kind': 'rules_reference',
        'labels': ['rules', 'mechanics', 'resolution'],
        'description': 'Rules summaries, house rules, consequences, harm model, clocks, and procedures.',
    },
    {
        'key': 'npc_notes',
        'title': 'NPC notes',
        'kind': 'npc_notes',
        'labels': ['npc', 'agenda', 'faction'],
        'description': 'NPC dossiers, agendas, faction notes, and character voices managed by the GM or AI director.',
    },
    {
        'key': 'source_material',
        'title': 'Source material',
        'kind': 'source_material',
        'labels': ['book', 'reference', 'inspiration'],
        'description': 'Imported excerpts, owned sourcebooks, design notes, and external inspiration chunks.',
    },
    {
        'key': 'gm_notes',
        'title': 'GM notes',
        'kind': 'gm_notes',
        'labels': ['gm', 'prep', 'notes'],
        'description': 'Human GM notes, AI prep notes, bridge notes, and curation comments.',
    },
]

MEMORY_CONNECTOR_BLUEPRINTS: list[dict[str, Any]] = [
    {
        'name': 'session_memory_bundle',
        'kind': 'http_read',
        'surface': 'GET /api/play/sessions/{session_id}/memory',
        'direction': 'read',
        'purpose': 'Return cluster summary, collection counts, and last retrieved memory context for a running session.',
    },
    {
        'name': 'session_memory_ingest',
        'kind': 'http_write',
        'surface': 'POST /api/play/sessions/{session_id}/memory/ingest',
        'direction': 'write',
        'purpose': 'Chunk and ingest tagged text into a named project collection.',
    },
    {
        'name': 'session_memory_search',
        'kind': 'http_query',
        'surface': 'POST /api/play/sessions/{session_id}/memory/search',
        'direction': 'read',
        'purpose': 'Lexical plus tag retrieval over one or more collections.',
    },
    {
        'name': 'ensure_default_memory_collections',
        'kind': 'python_provision',
        'surface': 'branch_demo.memory_cluster.ensure_default_memory_collections(project_id)',
        'direction': 'provision',
        'purpose': 'Provision the default labeled collection cluster for a campaign project.',
    },
    {
        'name': 'ingest_memory_text',
        'kind': 'python_ingest',
        'surface': 'branch_demo.memory_cluster.ingest_memory_text(...)',
        'direction': 'write',
        'purpose': 'Chunked text ingest with tags, source kind, and source label.',
    },
    {
        'name': 'search_memory',
        'kind': 'python_search',
        'surface': 'branch_demo.memory_cluster.search_memory(...)',
        'direction': 'read',
        'purpose': 'Project-local retrieval across selected collections and tags.',
    },
    {
        'name': 'build_memory_context',
        'kind': 'python_context',
        'surface': 'branch_demo.memory_cluster.build_memory_context(...)',
        'direction': 'bridge',
        'purpose': 'Build a compact context payload for GM or director prompts.',
    },
    {
        'name': 'poor_embedding_summary_grep_fallback',
        'kind': 'python_fallback',
        'surface': 'branch_demo.memory_cluster.normalize_memory_runtime(...) + search_memory(...).fallback',
        'direction': 'bridge',
        'purpose': 'Keep memory usable without embeddings through classified summaries, keyword index, and grep-style lexical retrieval.',
    },
    {
        'name': 'seed_project_memory',
        'kind': 'python_seed',
        'surface': 'branch_demo.memory_cluster.seed_project_memory(...)',
        'direction': 'bootstrap',
        'purpose': 'Seed world, campaign, rules, cast, prompt, and actor data into the memory cluster at session creation.',
    },
    {
        'name': 'upsert_actor_biography',
        'kind': 'python_upsert',
        'surface': 'branch_demo.memory_cluster.upsert_actor_biography(...)',
        'direction': 'write',
        'purpose': 'Upsert a biography entry keyed by actor id into player_biography for PCs or npc_notes for NPCs.',
    },
]



def _clamp_int(value: Any, *, default: int, lower: int, upper: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    return max(lower, min(upper, parsed))


def normalize_memory_runtime(embedding_plan: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return the actual memory backend contract for the running JDR session.

    The current branch deliberately does not pretend to have a vector adapter when no
    embedding provider is reachable. The safe runtime is a poor-man fallback:
    classified summaries + lexical/grep retrieval over SQLite chunks.
    """
    row = embedding_plan if isinstance(embedding_plan, dict) else {}
    provider = str(row.get('provider') or row.get('embeddingProvider') or '').strip()
    model = str(row.get('model') or row.get('embeddingModel') or '').strip()
    declared = bool(row['enabled']) if 'enabled' in row else bool(provider or model)
    vectors_enabled = declared and bool(provider and model) and row.get('instantiation') == 'provider_vectors_v1'
    retrieval_mode = str(row.get('retrievalMode') or ('hybrid' if declared else 'poor_grep')).strip() or 'poor_grep'
    top_k = _clamp_int(row.get('topK', row.get('top_k', 6)), default=6, lower=0, upper=20)
    chunk_size = _clamp_int(row.get('chunkSize', row.get('chunk_size', 900)), default=900, lower=128, upper=6000)
    adapter_status = 'declared_provider_not_called_vector_fallback' if declared else 'embedding_absent_using_poor_fallback'
    return {
        'version': 'memory_runtime_v1',
        'role': 'runtime_context_bridge',
        'embeddingDeclared': declared,
        'vectorEnabled': vectors_enabled,
        'baseUrl': str(row.get('baseUrl') or ''),
        'apiKeyEnv': str(row.get('apiKeyEnv') or ''),
        'enabled': True,
        'provider': provider,
        'model': model,
        'retrievalMode': retrieval_mode,
        'effectiveTopK': top_k,
        'chunkSize': chunk_size,
        'vectorBackend': 'provider_vectors_v1' if vectors_enabled else VECTOR_BACKEND_PLACEHOLDER,
        'activeBackend': POOR_EMBEDDING_BACKEND,
        'adapterStatus': 'configured_awaiting_call' if vectors_enabled else adapter_status,
        'degraded': True,
        'poorFallback': {
            'enabled': True,
            'mode': 'classified_summary_plus_grep',
            'summary': 'Embedding provider absent or not wired; memory remains usable through classified chunk summaries and lexical grep-style retrieval.',
            'grepStrategy': 'token overlap + tag/category boost + line excerpts',
            'requiresProvider': False,
        },
    }


def _sentence_summary(text: str, *, max_chars: int = 360) -> str:
    text = re.sub(r'\s+', ' ', str(text or '')).strip()
    if not text:
        return ''
    sentences = re.split(r'(?<=[.!?…])\s+', text)
    summary = ''
    for sentence in sentences:
        candidate = f'{summary} {sentence}'.strip() if summary else sentence.strip()
        if len(candidate) > max_chars:
            break
        summary = candidate
        if len(summary) >= max_chars * 0.65:
            break
    if not summary:
        summary = text[:max_chars]
    return summary[:max_chars].rstrip() + ('…' if len(summary) > max_chars else '')


def _keyword_index(text: str, *, tags: list[str] | None = None, limit: int = 18) -> list[str]:
    counts: dict[str, int] = defaultdict(int)
    for token in _tokenize(text):
        if len(token) < 3 or token in MEMORY_STOPWORDS:
            continue
        counts[token] += 1
    for tag in tags or []:
        token = str(tag).strip().lower()
        if token and token not in MEMORY_STOPWORDS:
            counts[token] += 4
    return [token for token, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]]


def build_poor_embedding_fallback_metadata(
    *,
    collection_key: str,
    title: str,
    body: str,
    tags: list[str] | None = None,
    memory_runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    runtime = memory_runtime if isinstance(memory_runtime, dict) else normalize_memory_runtime({})
    category = COLLECTION_CATEGORY_LABELS.get(collection_key, 'unclassified_context')
    keywords = _keyword_index(f'{title}\n{body}', tags=tags)
    return {
        'embedding': {
            'provider': runtime.get('provider') or '',
            'model': runtime.get('model') or '',
            'backend': runtime.get('activeBackend') or POOR_EMBEDDING_BACKEND,
            'adapterStatus': runtime.get('adapterStatus') or 'embedding_absent_using_poor_fallback',
            'chunkSize': int(runtime.get('chunkSize') or 900),
            'vectorReady': False,
        },
        'poorEmbeddingFallback': {
            'version': POOR_EMBEDDING_BACKEND,
            'category': category,
            'summary': _sentence_summary(body),
            'grepKeywords': keywords,
            'grepText': ' '.join(keywords),
            'lineCount': len(str(body or '').splitlines()),
            'charCount': len(str(body or '')),
            'classifiedTitle': f'[{category}] {title}',
        },
    }


def _line_grep_matches(body: str, tokens: list[str], *, limit: int = 3) -> list[dict[str, Any]]:
    if not tokens:
        return []
    matches: list[dict[str, Any]] = []
    for idx, line in enumerate(str(body or '').splitlines(), start=1):
        clean = line.strip()
        if not clean:
            continue
        lowered = clean.lower()
        found = [token for token in tokens if token in lowered]
        if not found:
            continue
        matches.append({'line': idx, 'tokens': found[:6], 'text': clean[:240] + ('…' if len(clean) > 240 else '')})
        if len(matches) >= limit:
            break
    return matches


def memory_connector_manifest() -> dict[str, Any]:
    connectors = [dict(row) for row in MEMORY_CONNECTOR_BLUEPRINTS]
    type_counts: dict[str, int] = defaultdict(int)
    for row in connectors:
        type_counts[str(row.get('kind') or 'unknown')] += 1
    return {
        'connectorCount': len(connectors),
        'connectorTypeCounts': dict(sorted(type_counts.items())),
        'connectors': connectors,
        'roadbook': {
            'memoryConnectorRoadbook': 'docs/jdr_memory_connector_roadbook.md',
            'worldScenarioLogicGuide': 'docs/jdr_world_and_scenario_generation_guide.md',
            'generationMechanismReference': 'docs/jdr_generation_mechanism_reference.md',
            'generatorExtractionRoadmap': 'docs/jdr_generator_extraction_roadmap.md',
        },
        'collections': [
            {
                'key': row['key'],
                'kind': row['kind'],
                'labels': list(row['labels']),
                'description': row['description'],
            }
            for row in DEFAULT_COLLECTION_BLUEPRINTS
        ],
    }



def _dump(value: Any) -> str:
    return json.dumps(value or {}, ensure_ascii=False)


def _load(value: Any, default: Any) -> Any:
    if not value:
        return default
    try:
        parsed = json.loads(value)
    except Exception:
        return default
    return parsed if parsed is not None else default


def _now_update(conn, table: str, row_id: str) -> None:
    conn.execute(f"UPDATE {table} SET updated_at = datetime('now') WHERE id = ?", (row_id,))


def list_memory_collections(*, project_id: str) -> list[dict[str, Any]]:
    conn = get_db()
    rows = conn.execute(
        """
        SELECT c.*, COUNT(e.id) AS entry_count
        FROM memory_collections c
        LEFT JOIN memory_entries e ON e.collection_id = c.id
        WHERE c.scope_type = 'project' AND c.scope_id = ?
        GROUP BY c.id
        ORDER BY c.kind, c.title
        """,
        (project_id,),
    ).fetchall()
    conn.close()
    items: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item['labels'] = _load(item.get('labels_json'), [])
        item['metadata'] = _load(item.get('metadata_json'), {})
        item['entryCount'] = int(item.get('entry_count') or 0)
        item.pop('labels_json', None)
        item.pop('metadata_json', None)
        item.pop('entry_count', None)
        items.append(item)
    return items


def ensure_default_memory_collections(*, project_id: str) -> list[dict[str, Any]]:
    conn = get_db()
    for blueprint in DEFAULT_COLLECTION_BLUEPRINTS:
        existing = conn.execute(
            "SELECT id FROM memory_collections WHERE scope_type = 'project' AND scope_id = ? AND key = ?",
            (project_id, blueprint['key']),
        ).fetchone()
        if existing:
            continue
        cid = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO memory_collections (id, scope_type, scope_id, key, title, kind, labels_json, metadata_json, description)
            VALUES (?, 'project', ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                project_id,
                blueprint['key'],
                blueprint['title'],
                blueprint['kind'],
                json.dumps(blueprint['labels'], ensure_ascii=False),
                json.dumps({}, ensure_ascii=False),
                blueprint['description'],
            ),
        )
    conn.commit()
    conn.close()
    return list_memory_collections(project_id=project_id)


def get_memory_collection(*, project_id: str, key: str) -> dict[str, Any] | None:
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM memory_collections WHERE scope_type = 'project' AND scope_id = ? AND key = ?",
        (project_id, key),
    ).fetchone()
    conn.close()
    if not row:
        return None
    item = dict(row)
    item['labels'] = _load(item.get('labels_json'), [])
    item['metadata'] = _load(item.get('metadata_json'), {})
    item.pop('labels_json', None)
    item.pop('metadata_json', None)
    return item


def _split_text_into_chunks(text: str, *, chunk_chars: int = 900) -> list[str]:
    text = str(text or '').replace('\r', '')
    paragraphs = [part.strip() for part in text.split('\n\n') if part.strip()]
    if not paragraphs:
        paragraphs = [part.strip() for part in text.split('\n') if part.strip()]
    if not paragraphs:
        return []
    chunks: list[str] = []
    current = ''
    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= chunk_chars:
            current = candidate
            continue
        if current:
            chunks.append(current)
        if len(paragraph) <= chunk_chars:
            current = paragraph
            continue
        cursor = 0
        while cursor < len(paragraph):
            chunks.append(paragraph[cursor:cursor + chunk_chars].strip())
            cursor += chunk_chars
        current = ''
    if current:
        chunks.append(current)
    return [chunk for chunk in chunks if chunk]


def ingest_memory_text(
    *,
    project_id: str,
    collection_key: str,
    title: str,
    text: str,
    tags: list[str] | None = None,
    source_kind: str = 'note',
    source_label: str = '',
    metadata: dict[str, Any] | None = None,
    chunk_chars: int | None = None,
    memory_runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ensure_default_memory_collections(project_id=project_id)
    collection = get_memory_collection(project_id=project_id, key=collection_key)
    if not collection:
        raise KeyError(collection_key)
    runtime = memory_runtime if isinstance(memory_runtime, dict) else normalize_memory_runtime({})
    effective_chunk_chars = _clamp_int(chunk_chars if chunk_chars is not None else runtime.get('chunkSize'), default=900, lower=128, upper=6000)
    chunks = _split_text_into_chunks(text, chunk_chars=effective_chunk_chars)
    if not chunks:
        raise ValueError('Memory ingestion requires non-empty text.')
    vectors = []
    if memory_vectors.enabled(runtime):
        try:
            vectors = memory_vectors.embed(runtime, chunks[:64])
        except (memory_vectors.ProviderCallError, ValueError, OSError):
            runtime['adapterStatus'] = 'provider_failed_using_lexical_fallback'
    conn = get_db()
    created_ids: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        entry_id = str(uuid.uuid4())
        chunk_title = title if len(chunks) == 1 else f"{title} · chunk {idx}"
        entry_metadata = dict(metadata or {})
        entry_metadata.update(build_poor_embedding_fallback_metadata(
            collection_key=collection_key,
            title=chunk_title,
            body=chunk,
            tags=list(tags or []),
            memory_runtime=runtime,
        ))
        if idx <= len(vectors):
            entry_metadata['talevyrVector'] = memory_vectors.cached_vector(runtime, chunk, vectors[idx - 1])
        conn.execute(
            """
            INSERT INTO memory_entries (id, collection_id, title, body, tags_json, source_kind, source_label, ordinal, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry_id,
                collection['id'],
                chunk_title,
                chunk,
                json.dumps(list(tags or []), ensure_ascii=False),
                source_kind,
                source_label,
                idx,
                json.dumps(entry_metadata, ensure_ascii=False),
            ),
        )
        created_ids.append(entry_id)
    _now_update(conn, 'memory_collections', collection['id'])
    conn.commit()
    conn.close()
    return {
        'collection': get_memory_collection(project_id=project_id, key=collection_key),
        'createdEntryIds': created_ids,
        'chunkCount': len(created_ids),
        'title': title,
        'memoryRuntime': runtime,
        'fallbackIndex': {
            'backend': runtime.get('activeBackend') or POOR_EMBEDDING_BACKEND,
            'chunkSize': effective_chunk_chars,
            'summaryIndexed': True,
            'grepIndexed': True,
        },
    }


def upsert_actor_biography(*, project_id: str, actor_id: str, actor_name: str, biography: str, actor_kind: str = 'human') -> dict[str, Any] | None:
    biography = str(biography or '').strip()
    if not biography:
        return None
    ensure_default_memory_collections(project_id=project_id)
    normalized_kind = str(actor_kind or '').strip().lower()
    collection_key = 'npc_notes' if normalized_kind == 'npc' else 'player_biography'
    collection = get_memory_collection(project_id=project_id, key=collection_key)
    if not collection:
        return None
    conn = get_db()
    existing = conn.execute(
        "SELECT id FROM memory_entries WHERE collection_id = ? AND json_extract(metadata_json, '$.actorId') = ? ORDER BY created_at DESC LIMIT 1",
        (collection['id'], actor_id),
    ).fetchone()
    entry_tags = [normalized_kind or 'human', 'biography']
    metadata = {'actorId': actor_id, 'actorKind': normalized_kind or 'human'}
    metadata.update(build_poor_embedding_fallback_metadata(
        collection_key=collection_key,
        title=f"{actor_name} biography",
        body=biography,
        tags=entry_tags,
        memory_runtime=normalize_memory_runtime({}),
    ))
    if existing:
        conn.execute(
            "UPDATE memory_entries SET title = ?, body = ?, tags_json = ?, metadata_json = ?, source_kind = ?, source_label = ? WHERE id = ?",
            (
                f"{actor_name} biography",
                biography,
                json.dumps(entry_tags, ensure_ascii=False),
                json.dumps(metadata, ensure_ascii=False),
                'biography',
                actor_name,
                existing['id'],
            ),
        )
        _now_update(conn, 'memory_entries', existing['id'])
    else:
        conn.execute(
            """
            INSERT INTO memory_entries (id, collection_id, title, body, tags_json, source_kind, source_label, ordinal, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                collection['id'],
                f"{actor_name} biography",
                biography,
                json.dumps(entry_tags, ensure_ascii=False),
                'biography',
                actor_name,
                1,
                json.dumps(metadata, ensure_ascii=False),
            ),
        )
    _now_update(conn, 'memory_collections', collection['id'])
    conn.commit()
    conn.close()
    return get_memory_collection(project_id=project_id, key=collection_key)


def seed_project_memory(
    *,
    project_id: str,
    world: dict[str, Any],
    ruleset: dict[str, Any],
    cast: dict[str, Any],
    scenario: dict[str, Any],
    prompt_dossier: dict[str, Any],
    actors: dict[str, list[dict[str, Any]]],
    prep_notes: str = '',
    memory_runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ensure_default_memory_collections(project_id=project_id)
    runtime = memory_runtime if isinstance(memory_runtime, dict) else normalize_memory_runtime({})

    def ingest(**kwargs: Any) -> dict[str, Any]:
        return ingest_memory_text(**kwargs, chunk_chars=int(runtime.get('chunkSize') or 900), memory_runtime=runtime)
    world_foundry = (world.get('game') or {}).get('worldFoundry') if isinstance((world.get('game') or {}).get('worldFoundry'), dict) else {}
    world_docs = world_foundry.get('documentBundle') if isinstance(world_foundry.get('documentBundle'), dict) else {}
    backstage_world_text = '\n\n'.join(
        part for part in [
            str(world.get('description') or ''),
            str((world.get('game') or {}).get('summary') or ''),
            f"Starting locations: {', '.join((world.get('game') or {}).get('startingLocations') or [])}",
            f"Hooks: {', '.join((world.get('game') or {}).get('hooks') or [])}",
            f"Frame: {json.dumps((world.get('game') or {}).get('frame') or {}, ensure_ascii=False)}",
            f"Story engines: {json.dumps(world_foundry.get('storyEngines') or [], ensure_ascii=False)}",
            f"Scenario affinities: {json.dumps(world_foundry.get('scenarioAffinities') or [], ensure_ascii=False)}",
            f"World critique: {json.dumps(world_foundry.get('worldCritique') or {}, ensure_ascii=False)}",
            f"World state vectors: {json.dumps(world_foundry.get('worldStateVectors') or [], ensure_ascii=False)}",
            f"Meeting affordances: {json.dumps(world_foundry.get('meetingAffordances') or [], ensure_ascii=False)}",
            f"Adventure seeds: {json.dumps(world_foundry.get('adventureSeeds') or [], ensure_ascii=False)}",
            str(world_docs.get('gmDossier') or ''),
            str(world_docs.get('assemblyAtlas') or ''),
            str(world_docs.get('contradictionSheet') or ''),
            str(world_docs.get('gmEscalationSheet') or ''),
        ]
        if str(part).strip()
    )
    world_text = '\n\n'.join(str(part) for part in (
        world_foundry.get('playerFacingBrief'), world.get('description'),
        (world.get('game') or {}).get('summary')) if part)
    if world_text:
        ingest(project_id=project_id, collection_key='world_lore', title=f"{world.get('title')} lore", text=world_text, metadata={'visibility':'shared'}, source_kind='foundation', source_label=str(world.get('title') or 'world'))
    if backstage_world_text:
        ingest(project_id=project_id, collection_key='gm_notes', title=f"{world.get('title')} · GM dossier", text=backstage_world_text, metadata={'visibility':'gm_only'}, source_kind='foundation')

    rules_text = '\n\n'.join(
        part for part in [
            str(ruleset.get('description') or ''),
            str((ruleset.get('game') or {}).get('summary') or ''),
            str((ruleset.get('game') or {}).get('resolution') or ''),
            f"Harm: {json.dumps((ruleset.get('game') or {}).get('harm') or {}, ensure_ascii=False)}",
            f"Scene: {json.dumps((ruleset.get('game') or {}).get('scene') or {}, ensure_ascii=False)}",
        ]
        if str(part).strip()
    )
    ingest(project_id=project_id, collection_key='rules_reference', title=f"{ruleset.get('title')} rules", text=rules_text, metadata={'visibility':'shared'}, tags=list((ruleset.get('game') or {}).get('sceneTags') or []), source_kind='foundation', source_label=str(ruleset.get('title') or 'rules'))

    campaign_foundry = (scenario.get('game') or {}).get('campaignFoundry') if isinstance((scenario.get('game') or {}).get('campaignFoundry'), dict) else {}
    scenario_docs = campaign_foundry.get('documentBundle') if isinstance(campaign_foundry.get('documentBundle'), dict) else {}
    scenario_text = '\n\n'.join(
        part for part in [
            str(scenario.get('description') or ''),
            str(prompt_dossier.get('campaignFrameText') or ''),
            str(prompt_dossier.get('scenarioFrame') or ''),
            f"Objective: {str((scenario.get('game') or {}).get('objective') or '')}",
            f"Danger: {str((scenario.get('game') or {}).get('danger') or '')}",
            f"Opening: {str((scenario.get('game') or {}).get('opening') or '')}",
            f"Narrative beats: {json.dumps(campaign_foundry.get('narrativeBeats') or [], ensure_ascii=False)}",
            f"Hidden architecture: {json.dumps(campaign_foundry.get('hiddenArchitecture') or {}, ensure_ascii=False)}",
            f"Campaign critique: {json.dumps(campaign_foundry.get('campaignCritique') or {}, ensure_ascii=False)}",
            f"Campaign state vectors: {json.dumps(campaign_foundry.get('campaignStateVectors') or [], ensure_ascii=False)}",
            f"Entry frames: {json.dumps(campaign_foundry.get('entryFrames') or [], ensure_ascii=False)}",
            f"Lead web: {json.dumps(campaign_foundry.get('leadWeb') or [], ensure_ascii=False)}",
            f"Lane matrix: {json.dumps(campaign_foundry.get('laneMatrix') or [], ensure_ascii=False)}",
            f"Player discovery model: {json.dumps(campaign_foundry.get('playerDiscoveryModel') or {}, ensure_ascii=False)}",
            f"Table style profile: {json.dumps(campaign_foundry.get('tableStyleProfile') or {}, ensure_ascii=False)}",
            f"Player character frame: {json.dumps(campaign_foundry.get('playerCharacterFrame') or {}, ensure_ascii=False)}",
            f"Party retention model: {json.dumps(campaign_foundry.get('partyRetentionModel') or {}, ensure_ascii=False)}",
            f"Secret revelation model: {json.dumps(campaign_foundry.get('secretRevelationModel') or {}, ensure_ascii=False)}",
            f"Relationship drama model: {json.dumps(campaign_foundry.get('relationshipDramaModel') or {}, ensure_ascii=False)}",
            f"Personal history model: {json.dumps(campaign_foundry.get('personalHistoryModel') or {}, ensure_ascii=False)}",
            f"Party adversity model: {json.dumps(campaign_foundry.get('partyAdversityModel') or {}, ensure_ascii=False)}",
            str(scenario_docs.get('gmDossier') or ''),
            str(scenario_docs.get('gmEntrySheet') or ''),
            str(scenario_docs.get('contradictionSheet') or ''),
            str(scenario_docs.get('gmRescueSheet') or ''),
        ]
        if str(part).strip()
    )
    ingest(project_id=project_id, collection_key='campaign_frame' , title=f"{scenario.get('title')} campaign frame", text=scenario_text, tags=list((scenario.get('game') or {}).get('sceneTags') or []), source_kind='foundation', source_label=str(scenario.get('title') or 'scenario'))

    cast_text = '\n\n'.join(
        part for part in [
            str(cast.get('description') or ''),
            str((cast.get('game') or {}).get('summary') or ''),
            f"Cast tags: {', '.join((cast.get('game') or {}).get('sceneTags') or [])}",
        ]
        if str(part).strip()
    )
    ingest(project_id=project_id, collection_key='npc_notes', title=f"{cast.get('title')} cast frame", text=cast_text, tags=list((cast.get('game') or {}).get('sceneTags') or []), source_kind='foundation', source_label=str(cast.get('title') or 'cast'))

    gm_text = '\n\n'.join(part for part in [str(prompt_dossier.get('gmAssistPrimer') or ''), str(prep_notes or '')] if str(part).strip())
    if gm_text:
        ingest(project_id=project_id, collection_key='gm_notes', title='GM preparation primer', text=gm_text, tags=['gm', 'primer'], source_kind='prep', source_label='session bootstrap')

    for bucket, kind in (('humans', 'human'), ('aiPlayers', 'ai'), ('npcs', 'npc')):
        for actor in actors.get(bucket) or []:
            biography = str(actor.get('biography') or '').strip()
            if biography:
                upsert_actor_biography(project_id=project_id, actor_id=str(actor.get('id') or ''), actor_name=str(actor.get('name') or 'Actor'), biography=biography, actor_kind=kind)
    return memory_cluster_summary(project_id=project_id)


def memory_cluster_summary(*, project_id: str, viewer_actor_id: str = '') -> dict[str, Any]:
    collections = list_memory_collections(project_id=project_id)
    if viewer_actor_id:
        conn = get_db()
        try:
            rows = conn.execute(
                '''SELECT c.key AS collection_key, e.metadata_json
                   FROM memory_collections c
                   LEFT JOIN memory_entries e ON e.collection_id = c.id
                   WHERE c.scope_type = 'project' AND c.scope_id = ?''',
                (project_id,),
            ).fetchall()
        finally:
            conn.close()
        visible_counts: dict[str, int] = defaultdict(int)
        for row in rows:
            if row['metadata_json'] and actor_memory_visible(dict(row), viewer_actor_id):
                visible_counts[str(row['collection_key'])] += 1
        collections = [
            {**item, 'entryCount': visible_counts.get(str(item.get('key') or ''), 0)}
            for item in collections
        ]
    counts_by_kind = {item['kind']: item['entryCount'] for item in collections}
    return {
        'projectId': project_id,
        'collections': collections,
        'countsByKind': counts_by_kind,
        'totalEntries': sum(item['entryCount'] for item in collections),
    }


def _tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(str(text or '').lower()) if len(token) > 1]


def search_memory(
    *,
    project_id: str,
    query: str,
    collection_keys: list[str] | None = None,
    tags: list[str] | None = None,
    top_k: int = 8,
    memory_runtime: dict[str, Any] | None = None,
    viewer_actor_id: str = '',
    actor_context: bool = False,
) -> dict[str, Any]:
    ensure_default_memory_collections(project_id=project_id)
    conn = get_db()
    rows = conn.execute(
        """
        SELECT e.*, c.key AS collection_key, c.title AS collection_title, c.kind AS collection_kind,
               c.labels_json AS collection_labels_json
        FROM memory_entries e
        JOIN memory_collections c ON c.id = e.collection_id
        WHERE c.scope_type = 'project' AND c.scope_id = ?
        ORDER BY e.created_at ASC, e.ordinal ASC
        """,
        (project_id,),
    ).fetchall()
    conn.close()
    query_tokens = _tokenize(query)
    tag_terms = [str(tag).strip().lower() for tag in (tags or []) if str(tag).strip()]
    runtime = memory_runtime if isinstance(memory_runtime, dict) else normalize_memory_runtime({})
    allowed = {key for key in (collection_keys or []) if key}
    eligible = [dict(row) for row in rows if not allowed or row['collection_key'] in allowed]
    if actor_context:
        eligible = [row for row in eligible if actor_memory_visible(row, viewer_actor_id)]
    vector_scores, vector_status = memory_vectors.score_records(runtime, query, eligible)
    if vector_status:
        runtime['activeBackend'] = vector_status['backend']
        runtime['adapterStatus'] = vector_status['adapterStatus']
        runtime['degraded'] = vector_status.get('degraded', False)
        runtime.setdefault('poorFallback', {})['enabled'] = not bool(vector_scores)
        runtime['poorFallback']['available'] = True
    scored: list[dict[str, Any]] = []
    for row in eligible:
        record = dict(row)
        collection_key = str(record.get('collection_key') or '')
        if allowed and collection_key not in allowed:
            continue
        entry_tags = [str(tag).lower() for tag in _load(record.get('tags_json'), [])]
        collection_labels = [str(tag).lower() for tag in _load(record.get('collection_labels_json'), [])]
        metadata = _load(record.get('metadata_json'), {})
        poor_meta = metadata.get('poorEmbeddingFallback') if isinstance(metadata.get('poorEmbeddingFallback'), dict) else {}
        poor_keywords = [str(token).lower() for token in (poor_meta.get('grepKeywords') or []) if str(token).strip()]
        poor_summary = str(poor_meta.get('summary') or '')
        poor_category = str(poor_meta.get('category') or COLLECTION_CATEGORY_LABELS.get(collection_key, 'unclassified_context'))
        haystack_title = str(record.get('title') or '').lower()
        haystack_body = str(record.get('body') or '').lower()
        haystack_summary = poor_summary.lower()
        score = 0
        for token in query_tokens:
            if token in haystack_title:
                score += 4
            if token in entry_tags:
                score += 5
            if token in collection_labels:
                score += 3
            if token in poor_keywords:
                score += 6
            if token in poor_category:
                score += 2
            if token in haystack_summary:
                score += 2
            score += min(3, haystack_body.count(token))
        for term in tag_terms:
            if term in entry_tags:
                score += 4
            if term in collection_labels:
                score += 2
            if term in haystack_body:
                score += 1
        if not query_tokens and not tag_terms:
            score = 1
        similarity = vector_scores.get(str(record.get('id')), 0.0)
        if similarity > 0.2:
            score += 20 * similarity
        if score <= 0:
            continue
        metadata.pop('talevyrVector', None)
        body = str(record.get('body') or '')
        snippet = body[:280] + ('…' if len(body) > 280 else '')
        scored.append({
            'id': record.get('id'),
            'collectionKey': collection_key,
            'collectionTitle': record.get('collection_title'),
            'collectionKind': record.get('collection_kind'),
            'title': record.get('title'),
            'tags': _load(record.get('tags_json'), []),
            'sourceKind': record.get('source_kind') or '',
            'sourceLabel': record.get('source_label') or '',
            'metadata': metadata,
            'score': score,
            'snippet': snippet,
            'body': body,
            'fallbackSummary': poor_summary or _sentence_summary(body),
            'fallbackCategory': poor_category,
            'grepMatches': _line_grep_matches(body, query_tokens, limit=3),
        })
    scored.sort(key=lambda item: (-float(item['score']), str(item['collectionKind']), str(item['title'])))
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in scored[: max(1, top_k)]:
        grouped[str(item['collectionKey'])].append(item)
    selected = scored[: max(1, top_k)]
    fallback_index = {
        'backend': POOR_EMBEDDING_BACKEND,
        'active': not bool(vector_scores),
        'reason': 'no vector embedding adapter is required; grep-style lexical retrieval is available',
        'queryTokens': query_tokens[:16],
        'matchedEntries': len(selected),
    }
    return {
        'projectId': project_id,
        'query': query,
        'tags': tag_terms,
        'items': selected,
        'grouped': dict(grouped),
        'retrieval': {
            'backend': POOR_EMBEDDING_BACKEND,
            'vectorBackend': runtime.get('vectorBackend'),
            'adapterStatus': runtime.get('adapterStatus'),
            'fallbackIndex': fallback_index,
            **vector_status,
        },
        'fallbackIndex': fallback_index,
    }


def build_memory_context(
    *,
    project_id: str,
    query: str,
    scene_tags: list[str] | None = None,
    actor: dict[str, Any] | None = None,
    top_k: int = 6,
    collection_keys: list[str] | None = None,
    memory_runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    collection_keys = [str(item) for item in (collection_keys or ['world_lore', 'campaign_frame', 'rules_reference', 'source_material', 'gm_notes', 'npc_notes']) if str(item)]
    actor_id = str((actor or {}).get('id') or '')
    actor_name = str((actor or {}).get('name') or '')
    actor_bio = str((actor or {}).get('biography') or '')
    if actor_id or actor_bio:
        collection_keys.insert(0, 'player_biography')
    search = search_memory(project_id=project_id, query=query, collection_keys=collection_keys, tags=list(scene_tags or []), top_k=top_k, memory_runtime=memory_runtime, viewer_actor_id=actor_id, actor_context=actor is not None)
    summary_lines: list[str] = []
    cards: list[dict[str, Any]] = []
    for item in search['items']:
        fallback_summary = str(item.get('fallbackSummary') or item.get('snippet') or '')
        line = f"[{item['collectionKey']} · {item.get('fallbackCategory') or 'context'}] {item['title']}: {fallback_summary}"
        summary_lines.append(line)
        cards.append({
            'collectionKey': item['collectionKey'],
            'title': item['title'],
            'snippet': item['snippet'],
            'fallbackSummary': fallback_summary,
            'fallbackCategory': item.get('fallbackCategory') or '',
            'grepMatches': item.get('grepMatches') or [],
            'score': item['score'],
            'sourceLabel': item['sourceLabel'],
        })
    if actor_name and actor_bio and not any(card['collectionKey'] == 'player_biography' for card in cards):
        cards.insert(0, {'collectionKey': 'player_biography', 'title': f'{actor_name} biography', 'snippet': actor_bio[:220], 'score': 99, 'sourceLabel': actor_name})
        summary_lines.insert(0, f"[player_biography] {actor_name} biography: {actor_bio[:220]}")
    return {
        'projectId': project_id,
        'query': query,
        'sceneTags': list(scene_tags or []),
        'actorId': actor_id,
        'actorName': actor_name,
        'cards': cards,
        'summaryText': '\n'.join(summary_lines),
        'retrieval': search.get('retrieval', {}),
    }


def actor_memory_visible(row, actor_id):
    """Apply ACLs before lexical scoring AND before sending chunks for embeddings."""
    metadata=_load(row.get('metadata_json'), {})
    visibility=str(metadata.get('visibility') or '')
    owner=str(metadata.get('actorId') or '')
    if visibility=='gm_only':return False
    if visibility=='actors':return actor_id in metadata.get('actorIds',[])
    if visibility=='shared':return True
    if owner:return owner==actor_id
    # GM dossiers, campaign plans and unclassified imported material are not
    # common knowledge. They require an explicit public/actor visibility tag.
    return False


def memory_scope(state):
    return str(state.get('memoryProjectId') or state.get('projectId') or '')


def fork_project_memory(project_id):
    """Copy the actual documents and vectors, including biographies, for a save.

    A saved branch must not acquire later documents or edits from its parent.
    The memory namespace is independent of the campaign project's UI identity.
    """
    target = 'save-' + str(uuid.uuid4())
    conn = get_db()
    try:
        with conn:
            collections = conn.execute("SELECT * FROM memory_collections WHERE scope_type='project' AND scope_id=?", (project_id,)).fetchall()
            for old in collections:
                row = dict(old); old_id = row['id']; row['id'] = str(uuid.uuid4()); row['scope_id'] = target
                columns = list(row)
                conn.execute('INSERT INTO memory_collections (' + ','.join(columns) + ') VALUES (' + ','.join('?' for _ in columns) + ')', list(row.values()))
                for entry in conn.execute('SELECT * FROM memory_entries WHERE collection_id=?', (old_id,)).fetchall():
                    item = dict(entry); item['id'] = str(uuid.uuid4()); item['collection_id'] = row['id']
                    conn.execute('INSERT INTO memory_entries (' + ','.join(item) + ') VALUES (' + ','.join('?' for _ in item) + ')', list(item.values()))
    finally:
        conn.close()
    return target
