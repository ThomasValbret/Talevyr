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
    db_path = tmp_path / 'jdr_demo_v127.sqlite3'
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


def test_campaign_preview_exposes_governance_personal_history_and_adversity_models(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Ash Key', 'genre': 'mythos_horror', 'complexityLevel': 'major', 'seed': 81},
    }).json()['generated']['record']
    response = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {
            'title': 'Closed Rooms',
            'skeletonType': 'occult_descent',
            'complexityLevel': 'major',
            'seed': 82,
            'personalHistoryMode': 'disabled',
            'personalHistoryIntensity': 'light',
            'adversityMode': 'always',
            'adversityIntensity': 'extreme',
            'adversityScope': 'last_one_standing',
            'playerBiographySubmissionMode': 'disabled',
        },
    })
    assert response.status_code == 200, response.text
    preview = response.json()['generated']['preview']
    frame = preview['playerCharacterFrame']

    assert frame['supportsPerParameterRandomization'] is True
    assert frame['supportsGlobalRandomization'] is True
    assert 'simpleCharacterProfile' in frame['parameterCatalog']
    assert frame['parameterOptions']['personalHistoryMode'] == ['disabled', 'optional', 'enabled']
    assert 'last_one_standing' in frame['parameterOptions']['adversityScope']
    assert frame['biographySubmissionPolicy']['validatedBeforeWrite'] is True
    assert frame['biographySubmissionPolicy']['allowed'] is False
    assert frame['personalHistoryModel']['enabled'] is False
    assert frame['personalHistoryModel']['mode'] == 'disabled'
    assert frame['partyAdversityModel']['mode'] == 'always'
    assert frame['partyAdversityModel']['scope'] == 'last_one_standing'
    assert 'last_one_standing' in frame['simpleProfiles']


def test_manager_controls_can_restrict_votes_and_randomize_all_character_parameters(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'March of Pikes', 'genre': 'fantasy', 'complexityLevel': 'major', 'seed': 83},
    }).json()['generated']['record']
    scenario = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {'title': 'Riven Patrol', 'skeletonType': 'frontier_expedition', 'complexityLevel': 'major', 'seed': 84},
    }).json()['generated']['record']

    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Governance Test',
        'humanPlayers': 2,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'customWorld': world,
        'customScenario': scenario,
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'gmMode': 'ai_gm',
        'language': 'en',
        'provider': 'ollama',
        'model': '',
        'stagedLaunch': True,
        'managerCode': 'MGR127',
        'joinCode': 'JOIN127',
    })
    assert boot.status_code == 200, boot.text
    payload = boot.json()
    session_id = payload['sessionId']
    actor_id = payload['state']['actors']['humans'][0]['id']
    joined = client.post(f'/api/play/sessions/{session_id}/lobby/join', json={
        'seatName': 'Alice',
        'password': 'JOIN127',
        'actorId': actor_id,
    })
    assert joined.status_code == 200, joined.text
    seat_id = joined.json()['joinedSeatId']

    controls = client.post(f'/api/play/sessions/{session_id}/lobby/manager/character-controls', json={
        'managerCode': 'MGR127',
        'selected': {'playerBiographySubmissionMode': 'disabled'},
        'decisionModes': {'adversityMode': 'manager_choice', 'personalHistoryMode': 'random'},
        'voteCategoriesAllowed': ['simpleCharacterProfile', 'characterProvisionMode'],
        'randomizeAll': True,
    })
    assert controls.status_code == 200, controls.text
    lobby = controls.json()['lobby']
    governance = lobby['parameterGovernance']
    assert governance['randomizationScope'] == 'all_parameters'
    assert governance['decisionModes']['adversityMode'] == 'manager_choice'
    assert governance['decisionModes']['personalHistoryMode'] == 'random'
    assert governance['voteCategoriesAllowed'] == ['simpleCharacterProfile', 'characterProvisionMode']

    blocked_vote = client.post(f'/api/play/sessions/{session_id}/lobby/vote', json={
        'seatId': seat_id,
        'category': 'adversityMode',
        'optionId': 'always',
    })
    assert blocked_vote.status_code == 422, blocked_vote.text

    allowed_vote = client.post(f'/api/play/sessions/{session_id}/lobby/vote', json={
        'seatId': seat_id,
        'category': 'simpleCharacterProfile',
        'optionId': 'cooperative_open',
    })
    assert allowed_vote.status_code == 200, allowed_vote.text


def test_biography_submission_is_validated_before_player_write(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Black Stair', 'genre': 'mythos_horror', 'complexityLevel': 'major', 'seed': 85},
    }).json()['generated']['record']
    scenario = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {
            'title': 'Witness Lock',
            'skeletonType': 'occult_descent',
            'complexityLevel': 'major',
            'seed': 86,
            'playerBiographySubmissionMode': 'disabled',
            'personalHistoryMode': 'disabled',
        },
    }).json()['generated']['record']

    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Bio Validation Test',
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
        'stagedLaunch': True,
        'managerCode': 'MGRBIO',
        'joinCode': 'JOINBIO',
    })
    assert boot.status_code == 200, boot.text
    payload = boot.json()
    session_id = payload['sessionId']
    actor_id = payload['state']['actors']['humans'][0]['id']
    joined = client.post(f'/api/play/sessions/{session_id}/lobby/join', json={
        'seatName': 'Mina',
        'password': 'JOINBIO',
        'actorId': actor_id,
    })
    assert joined.status_code == 200, joined.text
    seat_id = joined.json()['joinedSeatId']

    rejected = client.post(f'/api/play/sessions/{session_id}/lobby/bio', json={
        'seatId': seat_id,
        'bio': 'I write a long secret backstory anyway.',
    })
    assert rejected.status_code == 422, rejected.text

    advance = client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={
        'managerCode': 'MGRBIO',
        'phase': 'in_play',
    })
    assert advance.status_code == 200, advance.text
    state = client.get(f'/api/play/sessions/{session_id}').json()['state']
    actor = state['actors']['humans'][0]
    assert actor['sheetPolicy']['biographySubmissionPolicy']['allowed'] is False
    assert actor['biographyPayload']['personalHistoryEnabled'] is False


def test_memory_seed_and_docs_manifest_cover_history_adversity_and_governance(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Velvet Quay', 'genre': 'urban_gothic', 'complexityLevel': 'major', 'seed': 87},
    }).json()['generated']['record']
    scenario = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {
            'title': 'Debt Exchange',
            'skeletonType': 'court_intrigue',
            'complexityLevel': 'major',
            'seed': 88,
            'personalHistoryMode': 'enabled',
            'adversityMode': 'always',
            'adversityIntensity': 'heavy',
            'adversityScope': 'factional',
        },
    }).json()['generated']['record']

    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Memory Truth Test',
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
    session_id = boot.json()['state']['sessionId']

    memory = client.post(f'/api/play/sessions/{session_id}/memory/search', json={
        'query': 'factional personalHistoryModel partyAdversityModel',
        'collectionKeys': ['campaign_frame'],
        'topK': 5,
    })
    assert memory.status_code == 200, memory.text
    items = memory.json()['search']['items']
    assert items
    bodies = '\n'.join(str(item.get('body') or '') for item in items)
    assert 'partyAdversityModel' in bodies or 'Adversity model:' in bodies
    assert 'personalHistoryModel' in bodies or 'Personal history:' in bodies

    docs = client.get('/api/play/generation/docs')
    assert docs.status_code == 200, docs.text
    manifest = docs.json()
    campaign_keys = {row['key'] for row in manifest['mechanisms']['campaign']}
    assert 'character_parameter_governance' in campaign_keys
    assert 'personal_history_model' in campaign_keys
    assert 'party_adversity_model' in campaign_keys

    guide = (ROOT / 'docs' / 'jdr_world_and_scenario_generation_guide.md').read_text().lower()
    reference = (ROOT / 'docs' / 'jdr_generation_mechanism_reference.md').read_text().lower()
    roadbook = (ROOT / 'docs' / 'jdr_memory_connector_roadbook.md').read_text().lower()
    assert 'biography submission' in guide
    assert 'party adversity model' in reference
    assert 'personalhistorymodel' in roadbook
