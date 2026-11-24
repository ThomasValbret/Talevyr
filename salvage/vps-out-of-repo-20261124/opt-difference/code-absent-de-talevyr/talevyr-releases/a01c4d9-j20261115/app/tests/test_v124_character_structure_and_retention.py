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
    db_path = tmp_path / 'jdr_demo_v124.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _admin_token(client: TestClient) -> str:
    client.post('/api/play/admin/configure', json={'password': 'worldpass'})
    login = client.post('/api/play/admin/login', json={'password': 'worldpass'})
    assert login.status_code == 200, login.text
    return login.json()['token']


def test_campaign_preview_exposes_player_character_frame_and_retention(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Tidal Rooms', 'genre': 'mythos_horror', 'complexityLevel': 'major', 'seed': 4},
    }).json()['generated']['record']
    response = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {
            'title': 'The Pale Ledger',
            'skeletonType': 'occult_descent',
            'complexityLevel': 'major',
            'seed': 8,
            'parameterAuthorityMode': 'player_vote',
        },
    })
    assert response.status_code == 200, response.text
    preview = response.json()['generated']['preview']
    frame = preview['playerCharacterFrame']
    retention = preview['partyRetentionModel']
    assert frame['supportsImposedSheets'] is True
    assert 'player_vote' in frame['governanceModes']
    assert frame['defaultProvisionMode'] in {'pregenerated_optional', 'pregenerated_imposed', 'player_selected', 'gm_curated'}
    assert retention['initialTriggers']
    assert retention['stayDrivers']
    assert 'Character frame:' in preview['documentBundle']['playerStartSheet']
    assert 'Retention:' in preview['documentBundle']['gmEntrySheet']


def test_bootstrap_enriches_players_and_npcs_with_biography_structure(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Velvet Flood', 'genre': 'urban_gothic', 'complexityLevel': 'major', 'seed': 14},
    }).json()['generated']['record']
    scenario = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {
            'title': 'Debt of Glass',
            'skeletonType': 'court_intrigue',
            'complexityLevel': 'major',
            'seed': 18,
            'characterProvisionMode': 'pregenerated_imposed',
            'characterAuthorshipMode': 'ai_full_biography',
            'partyKnowledgeMode': 'imposed_ties',
            'secretObjectiveMode': 'curated_private',
        },
    }).json()['generated']['record']
    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Character Structure Test',
        'humanPlayers': 2,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'customWorld': world,
        'customScenario': scenario,
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'gmMode': 'ai_gm',
        'language': 'en',
        'provider': 'ollama',
        'model': '',
    })
    assert boot.status_code == 200, boot.text
    state = boot.json()['state']
    humans = state['actors']['humans']
    npcs = state['actors']['npcs']
    assert state['characterControl']['provisionMode'] == 'pregenerated_imposed'
    assert humans[0]['biographyPayload']['statsIndependent'] is True
    assert humans[0]['sheetPolicy']['sheetLocked'] is True
    assert humans[0]['relationshipSeeds']
    assert humans[0]['privateObjective']
    assert npcs and npcs[0]['biographyPayload']['worldDependence']

    session_id = state['sessionId']
    npc_search = client.post(f'/api/play/sessions/{session_id}/memory/search', json={
        'query': npcs[0]['name'].split()[0],
        'collectionKeys': ['npc_notes'],
        'topK': 5,
    })
    assert npc_search.status_code == 200, npc_search.text
    items = npc_search.json()['search']['items']
    assert items
    assert items[0]['collectionKey'] == 'npc_notes'


def test_staged_lobby_votes_can_switch_character_parameters_before_launch(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Signal Choir', 'genre': 'transhuman_scifi', 'complexityLevel': 'major', 'seed': 21},
    }).json()['generated']['record']
    scenario = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {
            'title': 'The Soft Air Gap',
            'skeletonType': 'investigation',
            'complexityLevel': 'major',
            'seed': 22,
            'characterProvisionMode': 'player_selected',
            'characterAuthorshipMode': 'player_authored_only',
            'partyKnowledgeMode': 'thin_acquaintance',
            'secretObjectiveMode': 'none',
        },
    }).json()['generated']['record']
    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Lobby Character Vote Test',
        'humanPlayers': 2,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'customWorld': world,
        'customScenario': scenario,
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'gmMode': 'ai_gm',
        'language': 'en',
        'provider': 'ollama',
        'model': '',
        'stagedLaunch': True,
        'managerCode': 'MGR124',
        'joinCode': 'JOIN124',
    })
    assert boot.status_code == 200, boot.text
    payload = boot.json()
    session_id = payload['sessionId']
    actor_id = payload['state']['actors']['humans'][0]['id']
    joined = client.post(f'/api/play/sessions/{session_id}/lobby/join', json={
        'seatName': 'Alice',
        'password': 'JOIN124',
        'actorId': actor_id,
    })
    assert joined.status_code == 200, joined.text
    seat_id = joined.json()['joinedSeatId']
    for category, option_id in (
        ('characterProvisionMode', 'pregenerated_imposed'),
        ('characterAuthorshipMode', 'ai_full_biography'),
        ('partyKnowledgeMode', 'imposed_ties'),
        ('secretObjectiveMode', 'curated_private'),
        ('parameterAuthorityMode', 'player_vote'),
    ):
        vote = client.post(f'/api/play/sessions/{session_id}/lobby/vote', json={
            'seatId': seat_id,
            'category': category,
            'optionId': option_id,
        })
        assert vote.status_code == 200, vote.text
    advance = client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={
        'managerCode': 'MGR124',
        'phase': 'in_play',
    })
    assert advance.status_code == 200, advance.text
    session = client.get(f'/api/play/sessions/{session_id}')
    assert session.status_code == 200, session.text
    state = session.json()['state']
    assert state['characterControl']['provisionMode'] == 'pregenerated_imposed'
    assert state['characterControl']['authorshipMode'] == 'ai_full_biography'
    assert state['actors']['humans'][0]['sheetPolicy']['sheetLocked'] is True
    assert state['actors']['humans'][0]['privateObjective']


def test_docs_cover_pregenerated_structure_and_retention(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/generation/docs')
    assert response.status_code == 200, response.text
    guide = (ROOT / 'docs' / 'jdr_world_and_scenario_generation_guide.md').read_text().lower()
    ref = (ROOT / 'docs' / 'jdr_generation_mechanism_reference.md').read_text().lower()
    roadbook = (ROOT / 'docs' / 'jdr_memory_connector_roadbook.md').read_text().lower()
    assert 'pregenerated' in guide
    assert 'imposed' in guide
    assert 'party retention' in guide
    assert 'player character frame' in ref
    assert 'runtime character control' in ref
    assert 'npc dossiers' in roadbook or 'npc dossier' in roadbook
