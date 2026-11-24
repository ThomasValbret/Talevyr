from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / 'jdr_demo_v117.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient, *, staged: bool = False) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Memory Test',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': 'ai_gm',
        'language': 'fr',
        'provider': 'ollama',
        'model': '',
        'stagedLaunch': staged,
        'managerCode': 'MGR123',
        'joinCode': 'JOIN42',
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_memory_studio_page_is_served(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/memory-studio')
    assert response.status_code == 200, response.text
    assert 'Memory studio' in response.text
    assert '/play-assets/memory-studio.js' in response.text


def test_bootstrap_seeds_memory_clusters(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    payload = _bootstrap(client)
    session_id = payload['sessionId']
    memory = client.get(f'/api/play/sessions/{session_id}/memory')
    assert memory.status_code == 200, memory.text
    cluster = memory.json()['memoryCluster']
    keys = {row['key'] for row in cluster['collections']}
    assert {'player_biography', 'world_lore', 'campaign_frame', 'rules_reference', 'npc_notes', 'source_material', 'gm_notes'} <= keys
    assert cluster['totalEntries'] >= 4


def test_memory_ingest_and_search_are_tagged(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    payload = _bootstrap(client)
    session_id = payload['sessionId']
    ingest = client.post(f'/api/play/sessions/{session_id}/memory/ingest', json={
        'collectionKey': 'source_material',
        'title': 'Voidcraft architecture notes',
        'text': 'The maintenance spindle hides a secondary relay shaft behind a ceremonial bulkhead. The relay shaft can be opened with a signal wafer and a chalk mark.',
        'tags': ['ship', 'architecture', 'relay'],
        'sourceKind': 'source_excerpt',
        'sourceLabel': 'Owned notes',
    })
    assert ingest.status_code == 200, ingest.text
    assert ingest.json()['ingested']['chunkCount'] >= 1

    search = client.post(f'/api/play/sessions/{session_id}/memory/search', json={
        'query': 'relay shaft ceremonial bulkhead signal wafer',
        'tags': ['architecture'],
        'topK': 5,
    })
    assert search.status_code == 200, search.text
    items = search.json()['search']['items']
    assert items
    assert items[0]['collectionKey'] == 'source_material'
    assert 'relay shaft' in items[0]['snippet'].lower()


def test_lobby_bio_syncs_into_player_biography_cluster(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    payload = _bootstrap(client, staged=True)
    session_id = payload['sessionId']
    actor_id = payload['state']['actors']['humans'][0]['id']
    join = client.post(f'/api/play/sessions/{session_id}/lobby/join', json={
        'seatName': 'Quentin',
        'password': 'JOIN42',
        'actorId': actor_id,
        'bio': 'Historien des ruines, insomniaque, tient un carnet de témoignages.',
    })
    assert join.status_code == 200, join.text
    search = client.post(f'/api/play/sessions/{session_id}/memory/search', json={
        'query': 'insomniaque carnet témoignages',
        'collectionKeys': ['player_biography'],
        'topK': 5,
    })
    assert search.status_code == 200, search.text
    items = search.json()['search']['items']
    assert items
    assert items[0]['collectionKey'] == 'player_biography'
    assert 'insomniaque' in items[0]['snippet']


def test_turn_resolution_records_last_memory_context(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    payload = _bootstrap(client)
    session_id = payload['sessionId']
    actor_id = payload['state']['actors']['humans'][0]['id']
    ingest = client.post(f'/api/play/sessions/{session_id}/memory/ingest', json={
        'collectionKey': 'source_material',
        'title': 'Archive broker note',
        'text': 'A hidden broker buys testimony and keeps ledgers inside a false archive wall. The wall opens after a soft knock near the ledger seal.',
        'tags': ['archive', 'broker', 'ledger'],
        'sourceKind': 'source_excerpt',
        'sourceLabel': 'Campaign note',
    })
    assert ingest.status_code == 200, ingest.text
    action = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'Je fouille le faux mur des archives et je cherche le sceau du registre.',
    })
    assert action.status_code == 200, action.text
    state = action.json()['state']
    context = state['lastMemoryContext']
    assert context['cards']
    keys = {card['collectionKey'] for card in context['cards']}
    assert 'source_material' in keys or 'campaign_frame' in keys
    assert any('archive' in (card.get('snippet') or '').lower() or 'registre' in (card.get('snippet') or '').lower() for card in context['cards'])
