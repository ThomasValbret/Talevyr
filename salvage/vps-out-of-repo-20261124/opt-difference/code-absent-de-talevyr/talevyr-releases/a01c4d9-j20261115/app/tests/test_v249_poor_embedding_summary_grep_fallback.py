from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v249_poor_embedding.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app
from branch_demo.memory_cluster import normalize_memory_runtime


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_poor_embedding_runtime_is_available_when_embedding_provider_is_absent():
    runtime = normalize_memory_runtime({})
    assert runtime['activeBackend'] == 'poor_embedding_summary_grep_v1'
    assert runtime['poorFallback']['enabled'] is True
    assert runtime['poorFallback']['requiresProvider'] is False
    assert runtime['adapterStatus'] == 'embedding_absent_using_poor_fallback'


def test_memory_ingest_and_search_use_classified_summary_grep_fallback_without_embeddings():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v249 poor embedding fallback',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'stagedLaunch': False,
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': 249,
        # Deliberately no embedding provider/model: this must not break memory retrieval.
        'embeddingPlan': {'enabled': False, 'retrievalMode': 'poor_grep', 'topK': 3, 'chunkSize': 256},
    }))
    session_id = created['sessionId']
    assert created['state']['memoryRuntime']['activeBackend'] == 'poor_embedding_summary_grep_v1'
    assert created['state']['memoryRuntime']['poorFallback']['enabled'] is True
    assert created['state']['memoryRuntime']['chunkSize'] == 256

    memory = _json(client.get(f'/api/play/sessions/{session_id}/memory'))
    assert memory['memoryRuntime']['activeBackend'] == 'poor_embedding_summary_grep_v1'
    assert memory['memoryRuntime']['provider'] == ''

    text = (
        'Le palais tremblant est sous la citerne nord.\n'
        'La clef d’obsidienne ouvre la porte basse.\n'
        'Un intendant ment au sujet du rituel.\n'
        'Le passage secret ne répond pas aux cartes officielles.'
    )
    ingested = _json(client.post(f'/api/play/sessions/{session_id}/memory/ingest', json={
        'collectionKey': 'gm_notes',
        'title': 'Note de secours pauvre',
        'text': text,
        'tags': ['palais', 'citerne', 'secret'],
        'sourceKind': 'note',
        'sourceLabel': 'test v249',
    }))
    assert ingested['ingested']['fallbackIndex']['backend'] == 'poor_embedding_summary_grep_v1'
    assert ingested['ingested']['fallbackIndex']['summaryIndexed'] is True
    assert ingested['ingested']['fallbackIndex']['grepIndexed'] is True

    searched = _json(client.post(f'/api/play/sessions/{session_id}/memory/search', json={
        'query': 'où est la clef obsidienne du palais tremblant',
        'collectionKeys': ['gm_notes'],
        'tags': ['secret'],
        'topK': 5,
    }))
    search = searched['search']
    assert search['retrieval']['backend'] == 'poor_embedding_summary_grep_v1'
    assert search['fallbackIndex']['active'] is True
    assert search['items'], search
    top = search['items'][0]
    assert top['fallbackCategory'] == 'gm_context'
    assert 'palais tremblant' in top['fallbackSummary'].lower() or 'obsidienne' in top['fallbackSummary'].lower()
    assert top['grepMatches'], top
    assert searched['lastMemoryContext']['memoryRuntime']['activeBackend'] == 'poor_embedding_summary_grep_v1'
    assert 'gm_context' in searched['lastMemoryContext']['summaryText']
