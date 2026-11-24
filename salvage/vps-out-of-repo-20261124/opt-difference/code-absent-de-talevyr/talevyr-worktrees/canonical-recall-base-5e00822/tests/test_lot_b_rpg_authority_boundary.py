"""Focused public-route authority checks for the isolated RPG/workbench profiles.

Run in a fresh process with DB_PATH pointing into qa/runtime. The module asserts
that imported application code comes from this checkout before using it.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = Path(os.environ.get('TALEVYR_TEST_RUNTIME_DIR', ROOT / 'qa' / 'runtime' / 'lot-b-20261113'))
RUN_DIR.mkdir(parents=True, exist_ok=True)
DB_FILE = RUN_DIR / 'rpg-authority-tests.sqlite'
for suffix in ('', '-wal', '-shm'):
    Path(str(DB_FILE) + suffix).unlink(missing_ok=True)
Path(DB_FILE.with_name('_play_admin_auth.json')).unlink(missing_ok=True)
os.environ['DB_PATH'] = str(DB_FILE)
os.environ['TALEVYR_CREDENTIALS_FILE'] = str(RUN_DIR / 'credentials.json')
os.environ['TALEVYR_SERVER_PROFILE'] = 'rpg'
# This legacy switch used to bypass the session capability checks. It must not
# restore that bypass in the RPG profile.
os.environ['GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY'] = '1'
sys.path.insert(0, str(ROOT))

import pytest
from fastapi.testclient import TestClient

import main
from branch_demo import engine
from branch_demo import character_assets, content
from branch_demo import router as play_router
from branch_demo.memory_cluster import ingest_memory_text
from branch_demo import memory_cluster
from branch_demo.session_authority import authority_snapshot


def _assert_module_origin(module) -> None:
    assert Path(module.__file__).resolve().is_relative_to(ROOT.resolve()), module.__file__


_assert_module_origin(main)
_assert_module_origin(engine)
_assert_module_origin(play_router)
_assert_module_origin(memory_cluster)


@pytest.fixture(scope='module')
def client():
    with TestClient(main.app) as test_client:
        yield test_client


def _create_campaign(client: TestClient, name: str, humans: int, seed: int) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': name,
        'humanPlayers': humans,
        'aiPlayers': 0,
        'gmMode': 'human_gm',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'watchtower_relic',
        'seed': seed,
        'joinCode': f'join-{name}',
        'managerCode': f'host-{name}',
    })
    assert response.status_code == 200, response.text
    return response.json()


def _join(client: TestClient, session: dict, name: str) -> dict:
    response = client.post(
        f"/api/play/sessions/{session['sessionId']}/lobby/join",
        json={'seatName': name, 'password': session['joinCode']},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _headers(token: str) -> dict[str, str]:
    return {'X-Table-Capability': token}


@pytest.fixture(scope='module')
def campaigns(client):
    c1 = _create_campaign(client, 'B synthetic campaign C1', 2, 61001)
    c2 = _create_campaign(client, 'B synthetic campaign C2', 1, 61002)
    a = _join(client, c1, 'Seat A')
    b = _join(client, c1, 'Seat B')
    c2_player = _join(client, c2, 'Seat C2')
    return {'c1': c1, 'c2': c2, 'a': a, 'b': b, 'c2_player': c2_player}


def _seed_private_markers(campaigns):
    c1 = campaigns['c1']
    c2 = campaigns['c2']
    state = engine._load_session_state(c1['sessionId'])
    actor_a = campaigns['a']['joinedActorId']
    actor_b = campaigns['b']['joinedActorId']
    for actor in state['actors']['humans']:
        actor_id = str(actor.get('id') or '')
        if actor_id == actor_a:
            actor['privateBriefing'] = {'text': 'B_ONLY_SYNTHETIC_A_ROUTE_SEAL'}
        elif actor_id == actor_b:
            actor['privateBriefing'] = {'text': 'B_ONLY_SYNTHETIC_B_GLASS_KEY'}
    state['lobby']['phase'] = 'in_play'
    state['preparationStream'] = {
        'version': 'preparation_provider_stream_v1', 'status': 'idle', 'seq': 1,
        'events': [{'seq': 1, 'at': 'synthetic', 'kind': 'provider_token', 'text': 'B_HOST_ONLY_PREPARATION_STREAM'}],
    }
    state['asyncPreparation'] = {'status': 'done', 'tasks': {}}
    state['turnStream'] = {
        'version': 'live_turn_provider_stream_v1', 'status': 'idle', 'seq': 1,
        'events': [{'seq': 1, 'at': 'synthetic', 'kind': 'turn_token', 'role': 'gm_presenter', 'text': 'B_PRIVATE_RAW_TURN_TOKEN', 'payload': {'private': 'B_PRIVATE_RAW_TURN_TOKEN'}}],
    }
    engine._sessions_api().update_session_workspace_state(c1['sessionId'], json.dumps(state))

    state2 = engine._load_session_state(c2['sessionId'])
    state2['actors']['humans'][0]['privateBriefing'] = {'text': 'B_ONLY_SYNTHETIC_C2_RED_LEDGER'}
    state2['lobby']['phase'] = 'in_play'
    engine._sessions_api().update_session_workspace_state(c2['sessionId'], json.dumps(state2))

    for project_id, title, text, metadata in (
        (c1['projectId'], 'Public marker', 'B_PUBLIC_SYNTHETIC_COPPER_BRIDGE', {'visibility': 'shared'}),
        (c1['projectId'], 'A marker', 'B_ONLY_SYNTHETIC_A_ROUTE_SEAL', {'visibility': 'actors', 'actorIds': [actor_a]}),
        (c1['projectId'], 'B marker', 'B_ONLY_SYNTHETIC_B_GLASS_KEY', {'visibility': 'actors', 'actorIds': [actor_b]}),
        (c1['projectId'], 'GM marker', 'B_ONLY_SYNTHETIC_GM_BLACK_ARCHIVE', {'visibility': 'gm_only'}),
        (c2['projectId'], 'C2 marker', 'B_ONLY_SYNTHETIC_C2_RED_LEDGER', {'visibility': 'actors', 'actorIds': [campaigns['c2_player']['joinedActorId']]}),
    ):
        ingest_memory_text(
            project_id=project_id,
            collection_key='world_lore',
            title=title,
            text=text,
            metadata=metadata,
            source_kind='test_fixture',
        )


def test_rpg_profile_closes_generic_graphwrite_surfaces(client, campaigns):
    c1, c2 = campaigns['c1'], campaigns['c2']
    paths = {getattr(route, 'path', '') for route in main.app.routes}
    assert main.app.state.server_profile == 'rpg'
    assert not any(path in paths for path in (
        '/api/projects', '/api/projects/{project_id}', '/api/sessions',
        '/api/sessions/{session_id}', '/api/ws/{session_id}',
        '/api/ws/run/{session_id}', '/compile', '/api/artifacts',
    ))
    assert not any(path.startswith(('/api/projects', '/api/sessions', '/api/ws', '/api/artifacts')) for path in paths)
    assert client.get('/api/sessions').status_code == 404
    assert client.get(f"/api/projects/{c1['projectId']}").status_code == 404
    assert client.post('/api/sessions', json={'project_id': c1['projectId']}).status_code == 404
    # The former generic sync channel is not mounted in RPG at all.
    with pytest.raises(Exception):
        with client.websocket_connect(f"/api/ws/{c1['sessionId']}", headers={'Origin': 'http://localhost'}):
            pass
    assert c1['sessionId'] != c2['sessionId']
    assert client.get('/play').status_code == 200


def test_two_campaigns_seat_and_host_authority_and_gameplay(client, campaigns):
    _seed_private_markers(campaigns)
    c1, c2, seat_a, seat_b, seat_c2 = (campaigns[k] for k in ('c1', 'c2', 'a', 'b', 'c2_player'))
    sid1, sid2 = c1['sessionId'], c2['sessionId']
    token_a = seat_a['playerCapability']['token']
    token_b = seat_b['playerCapability']['token']
    token_host1 = c1['operatorCapability']['token']
    token_host2 = c2['operatorCapability']['token']
    actor_a, actor_b = seat_a['joinedActorId'], seat_b['joinedActorId']
    host_reauth = client.post(
        f'/api/play/sessions/{sid1}/authorize-manager',
        json={'managerCode': c1['managerCode']},
    )
    assert host_reauth.status_code == 200
    assert host_reauth.json()['operatorCapability']['role'] == 'operator'
    assert client.post(f'/api/play/sessions/{sid1}/authorize-manager', json={'managerCode': 'B_INVALID_HOST_CODE'}).status_code == 403

    # Public lobby stays usable but does not expose the configured codes or briefing.
    lobby = client.get(f'/api/play/sessions/{sid1}/lobby')
    assert lobby.status_code == 200
    assert c1['joinCode'] not in lobby.text and c1['managerCode'] not in lobby.text
    assert 'B_ONLY_SYNTHETIC_A_ROUTE_SEAL' not in lobby.text

    view_a = client.get(f'/api/play/sessions/{sid1}/view', params={'actorId': actor_a, 'seatId': seat_a['joinedSeatId']}, headers=_headers(token_a))
    view_b = client.get(f'/api/play/sessions/{sid1}/view', params={'actorId': actor_b, 'seatId': seat_b['joinedSeatId']}, headers=_headers(token_b))
    assert view_a.status_code == view_b.status_code == 200
    sync_a = client.get(f'/api/play/sessions/{sid1}/sync', headers=_headers(token_a))
    assert sync_a.status_code == 200
    assert 'B_ONLY_SYNTHETIC_GM_BLACK_ARCHIVE' not in sync_a.text
    assert 'B_ONLY_SYNTHETIC_A_ROUTE_SEAL' in view_a.text
    assert 'B_ONLY_SYNTHETIC_B_GLASS_KEY' not in view_a.text
    assert 'B_ONLY_SYNTHETIC_GM_BLACK_ARCHIVE' not in view_a.text
    assert 'B_ONLY_SYNTHETIC_B_GLASS_KEY' in view_b.text
    assert 'B_ONLY_SYNTHETIC_A_ROUTE_SEAL' not in view_b.text
    assert client.get(f'/api/play/sessions/{sid1}/view', params={'actorId': actor_b}, headers=_headers(token_a)).status_code == 403
    actor_spoof = client.post(
        f'/api/play/sessions/{sid1}/action',
        json={'actorId': actor_b, 'text': 'B_CROSS_ACTOR_COMMAND'},
        headers={**_headers(token_a), 'X-Command-Id': 'lot-b-spoof-actor', 'X-Expected-Revision': str(authority_snapshot(sid1)['revision'])},
    )
    assert actor_spoof.status_code == 403
    assert 'B_CROSS_ACTOR_COMMAND' not in json.dumps(engine._load_session_state(sid1), ensure_ascii=False)
    assert client.get(f'/api/play/sessions/{sid2}/view', params={'actorId': seat_c2['joinedActorId']}, headers=_headers(token_a)).status_code in (401, 403)
    assert client.get(f'/api/play/sessions/{sid2}', headers=_headers(token_host1)).status_code in (401, 403)
    assert 'B_ONLY_SYNTHETIC_C2_RED_LEDGER' in client.get(
        f"/api/play/sessions/{sid2}/view", params={'actorId': seat_c2['joinedActorId']}, headers=_headers(seat_c2['playerCapability']['token'])
    ).text

    before = authority_snapshot(sid1)['revision']
    before_state = engine._load_session_state(sid1)
    assert client.get(f'/api/play/sessions/{sid1}/view').status_code == 401
    assert client.get(f'/api/play/sessions/{sid1}/sync').status_code == 401
    assert client.get(f'/api/play/sessions/{sid1}/memory').status_code == 401
    assert client.get(f'/api/play/sessions/{sid1}/preparation/stream?limit=5').status_code == 401
    denied = client.post(f'/api/play/sessions/{sid1}/lobby/chat', json={'seatId': seat_a['joinedSeatId'], 'displayName': 'Visitor', 'text': 'B_DENIED_CHAT'})
    assert denied.status_code == 401
    assert authority_snapshot(sid1)['revision'] == before
    assert engine._load_session_state(sid1) == before_state

    # Seat A may write only its own lobby chat; changing the seat ID is denied.
    chat = client.post(
        f'/api/play/sessions/{sid1}/lobby/chat',
        json={'seatId': seat_a['joinedSeatId'], 'displayName': 'Seat A', 'text': 'B_LEGITIMATE_SYNTHETIC_CHAT'},
        headers=_headers(token_a),
    )
    assert chat.status_code == 200, chat.text
    assert 'B_LEGITIMATE_SYNTHETIC_CHAT' in chat.text
    denied_other_seat = client.post(
        f'/api/play/sessions/{sid1}/lobby/chat',
        json={'seatId': seat_b['joinedSeatId'], 'displayName': 'Seat A', 'text': 'B_CROSS_SEAT_WRITE'},
        headers=_headers(token_a),
    )
    assert denied_other_seat.status_code == 403
    assert 'B_CROSS_SEAT_WRITE' not in json.dumps(engine._load_session_state(sid1), ensure_ascii=False)

    # Actor-scoped retrieval filters before lexical results are projected.
    search_a = client.post(
        f'/api/play/sessions/{sid1}/memory/search',
        json={'query': 'route seal near copper bridge', 'collectionKeys': ['world_lore'], 'topK': 8},
        headers=_headers(token_a),
    )
    search_b = client.post(
        f'/api/play/sessions/{sid1}/memory/search',
        json={'query': 'route seal near copper bridge', 'collectionKeys': ['world_lore'], 'topK': 8},
        headers=_headers(token_b),
    )
    assert search_a.status_code == search_b.status_code == 200
    search_a_items = json.dumps(search_a.json()['search']['items'], ensure_ascii=False)
    search_b_items = json.dumps(search_b.json()['search']['items'], ensure_ascii=False)
    assert 'B_ONLY_SYNTHETIC_A_ROUTE_SEAL' in search_a_items
    assert 'B_ONLY_SYNTHETIC_A_ROUTE_SEAL' not in search_b_items
    assert 'B_ONLY_SYNTHETIC_GM_BLACK_ARCHIVE' not in search_a_items
    memory_a = client.get(f'/api/play/sessions/{sid1}/memory', headers=_headers(token_a))
    assert memory_a.status_code == 200
    assert 'B marker' not in memory_a.text and 'GM marker' not in memory_a.text
    assert client.get(f'/api/play/sessions/{sid1}/memory', headers=_headers(token_host1)).status_code == 200
    host_search = client.post(
        f'/api/play/sessions/{sid1}/memory/search',
        json={'query': 'glass key black archive', 'collectionKeys': ['world_lore'], 'topK': 20},
        headers=_headers(token_host1),
    )
    assert host_search.status_code == 200
    assert 'B_ONLY_SYNTHETIC_B_GLASS_KEY' in json.dumps(host_search.json()['search']['items'], ensure_ascii=False)
    c1_search_for_c2 = client.post(
        f'/api/play/sessions/{sid1}/memory/search',
        json={'query': 'red ledger', 'collectionKeys': ['world_lore'], 'topK': 20},
        headers=_headers(token_host1),
    )
    assert 'B_ONLY_SYNTHETIC_C2_RED_LEDGER' not in json.dumps(c1_search_for_c2.json()['search']['items'], ensure_ascii=False)
    assert client.get(f'/api/play/sessions/{sid1}/gm-regie', headers=_headers(token_host1)).status_code == 200
    assert client.get(f'/api/play/sessions/{sid1}/gm-regie', headers=_headers(token_a)).status_code == 403
    prep_stream = client.get(f'/api/play/sessions/{sid1}/preparation/stream?limit=5', headers=_headers(token_host1))
    assert prep_stream.status_code == 200 and 'B_HOST_ONLY_PREPARATION_STREAM' in prep_stream.text
    turn_stream = client.get(f'/api/play/sessions/{sid1}/turn/stream?limit=10', headers=_headers(token_a))
    assert turn_stream.status_code == 200 and 'event: turn' in turn_stream.text
    assert 'B_PRIVATE_RAW_TURN_TOKEN' not in turn_stream.text
    assert client.post(
        f'/api/play/sessions/{sid1}/memory/ingest',
        json={'collectionKey': 'world_lore', 'title': 'unauthorized', 'text': 'B_UNAUTHORIZED_MEMORY_WRITE'},
        headers=_headers(token_a),
    ).status_code == 403

    # The hôte can save and reload; player capabilities cannot cross into C2.
    current = client.get(f'/api/play/sessions/{sid1}', headers=_headers(token_host1)).json()
    save = client.post(
        f'/api/play/sessions/{sid1}/save',
        json={'slotName': 'lot-b-synthetic-save', 'note': 'isolated authority test'},
        headers={**_headers(token_host1), 'X-Command-Id': 'lot-b-save-c1', 'X-Expected-Revision': str(current['authority']['revision'])},
    )
    assert save.status_code == 200, save.text
    saved_sid = save.json()['sessionId']
    saved_host = save.json()['operatorCapability']['token']
    assert client.get(f'/api/play/sessions/{sid1}/slots', headers=_headers(token_host1)).status_code == 200
    assert client.get(f'/api/play/sessions/{sid1}/slots', headers=_headers(token_a)).status_code == 403
    assert client.get(f'/api/play/sessions/{saved_sid}', headers=_headers(saved_host)).status_code == 200
    cross_load = client.post(f'/api/play/sessions/{sid1}/load-slot', json={'slotName': '', 'sessionId': sid2}, headers=_headers(token_host1))
    assert cross_load.status_code == 404  # C2 exists but is not a C1 save slot.
    resumed = client.post(f'/api/play/sessions/{sid1}/load-slot', json={'slotName': 'lot-b-synthetic-save'}, headers=_headers(token_host1))
    assert resumed.status_code == 200, resumed.text
    assert 'B_LEGITIMATE_SYNTHETIC_CHAT' in json.dumps(resumed.json().get('state') or {}, ensure_ascii=False)
    assert client.get(f'/api/play/sessions/{sid2}', headers=_headers(token_host2)).status_code == 200
    assert client.post(f'/api/play/sessions/{sid1}/save', json={'slotName': 'player-save'}, headers=_headers(token_a)).status_code == 403

    # Public game redirect identifies the table, never forwards a lobby code.
    redirect = client.get(f'/play?session={sid1}', follow_redirects=False)
    assert redirect.status_code == 307
    assert 'joinCode' not in redirect.headers['location'] and c1['joinCode'] not in redirect.headers['location']


def test_workbench_profile_keeps_builder_and_generic_sync_usable(tmp_path):
    workbench_db = tmp_path / 'workbench.sqlite'
    code = r'''
from fastapi.testclient import TestClient
import main
from pathlib import Path
assert main.SERVER_PROFILE == "workbench"
assert Path(main.__file__).resolve().is_relative_to(Path(r"''' + str(ROOT) + r'''"))
c = TestClient(main.app)
project = c.post('/api/projects', json={'name':'B synthetic builder project','data':'{}'}).json()
session = c.post('/api/sessions', json={'project_id':project['id'],'workspace_tree':{'marker':'B_WORKBENCH_INITIAL'}}).json()
with c.websocket_connect('/api/ws/' + session['id'], headers={'Origin':'http://localhost'}) as ws:
    initial_messages = [ws.receive_json(), ws.receive_json()]
    assert any(message['type'] == 'init' for message in initial_messages)
    ws.send_json({'type':'sync','nodes':[],'edges':[],'workspaceTree':{'marker':'B_WORKBENCH_SYNC_MARKER'}})
saved = c.get('/api/sessions/' + session['id'])
assert saved.status_code == 200 and saved.json()['workspace_tree']['marker'] == 'B_WORKBENCH_SYNC_MARKER'
assert c.get('/api/projects/' + project['id']).status_code == 200
print('workbench profile public project/session/WebSocket sync verified')
'''
    environment = os.environ.copy()
    environment.update({
        'DB_PATH': str(workbench_db),
        'TALEVYR_CREDENTIALS_FILE': str(tmp_path / 'workbench-credentials.json'),
        'TALEVYR_SERVER_PROFILE': 'workbench',
        'PYTHONPATH': os.pathsep.join((str(ROOT), environment.get('PYTHONPATH', ''))),
    })
    result = subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=environment, text=True, capture_output=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'verified' in result.stdout


def test_invalid_profile_fails_closed(tmp_path):
    environment = os.environ.copy()
    environment.update({
        'DB_PATH': str(tmp_path / 'invalid-profile.sqlite'),
        'TALEVYR_CREDENTIALS_FILE': str(tmp_path / 'invalid-profile-credentials.json'),
        'TALEVYR_SERVER_PROFILE': 'rpg-plus-workbench',
        'PYTHONPATH': os.pathsep.join((str(ROOT), environment.get('PYTHONPATH', ''))),
    })
    result = subprocess.run([sys.executable, '-c', 'import main'], cwd=ROOT, env=environment, text=True, capture_output=True, timeout=30)
    assert result.returncode != 0
    assert 'TALEVYR_SERVER_PROFILE' in result.stderr


def test_shared_library_writes_require_existing_admin_authority(client, campaigns, tmp_path, monkeypatch):
    user_library = tmp_path / 'user-library'
    character_library = tmp_path / 'character-library'
    monkeypatch.setattr(content, 'USER_LIBRARY_ROOT', user_library)
    monkeypatch.setattr(character_assets, 'USER_ROOT', character_library)

    world_payload = {
        'id': 'lot_b_shared_world', 'title': 'Lot B shared world',
        'game': {'summary': 'synthetic only', 'startingLocations': ['Test gate'], 'hooks': ['A test hook']},
    }
    character_payload = {'title': 'Lot B roster', 'playerCharacters': [{'id': 'synthetic', 'name': 'Synthetic'}]}
    assert client.post('/api/play/library/worlds', json={'payload': world_payload}).status_code == 403
    assert client.post('/api/play/character/library', json={'payload': character_payload}).status_code == 403
    host_capability = campaigns['c1']['operatorCapability']['token']
    assert client.post('/api/play/library/worlds', json={'payload': world_payload, 'adminToken': host_capability}).status_code == 403
    assert not user_library.exists() and not character_library.exists()

    # Public first-owner claims are now closed; bootstrap is an explicit local admin operation.
    assert client.post('/api/play/admin/configure', json={'password': 'synthetic-admin-pass'}).status_code == 403
    from branch_demo.admin import configure_admin_password
    configure_admin_password('synthetic-admin-pass')
    login = client.post('/api/play/admin/login', json={'password': 'synthetic-admin-pass'})
    assert login.status_code == 200, login.text
    admin_token = login.json()['token']
    assert client.post('/api/play/library/worlds', json={'payload': world_payload, 'adminToken': admin_token}).status_code == 200
    saved_character = client.post('/api/play/character/library', json={'payload': character_payload, 'adminToken': admin_token})
    assert saved_character.status_code == 200, saved_character.text
    assert list(user_library.joinpath('worlds').glob('*.json'))
    assert list(character_library.glob('*.json'))
