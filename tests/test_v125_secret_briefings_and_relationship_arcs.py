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
    db_path = tmp_path / 'jdr_demo_v125.sqlite3'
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


def test_campaign_preview_exposes_secret_reveal_and_relationship_drama_models(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Ledger of Rain', 'genre': 'mythos_horror', 'complexityLevel': 'major', 'seed': 41},
    }).json()['generated']['record']
    response = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {
            'title': 'The Salt Witness',
            'skeletonType': 'occult_descent',
            'complexityLevel': 'major',
            'seed': 42,
            'secretRevealMode': 'staged',
            'privateBriefingMode': 'dense',
            'relationshipDramaMode': 'loaded',
        },
    })
    assert response.status_code == 200, response.text
    preview = response.json()['generated']['preview']
    frame = preview['playerCharacterFrame']
    assert preview['secretRevelationModel']['mode'] == 'staged'
    assert preview['secretRevelationModel']['revealWindows']
    assert preview['relationshipDramaModel']['mode'] == 'loaded'
    assert len(preview['relationshipDramaModel']['phases']) >= 3
    assert frame['defaultPrivateBriefingMode'] == 'dense'
    assert frame['defaultRelationshipDramaMode'] == 'loaded'


def test_bootstrap_and_private_view_expose_private_briefings_and_arc_seeds(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Mirror District', 'genre': 'urban_gothic', 'complexityLevel': 'major', 'seed': 51},
    }).json()['generated']['record']
    scenario = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {
            'title': 'Guests of the Last Salon',
            'skeletonType': 'court_intrigue',
            'complexityLevel': 'major',
            'seed': 52,
            'characterProvisionMode': 'pregenerated_imposed',
            'characterAuthorshipMode': 'ai_full_biography',
            'partyKnowledgeMode': 'shared_history',
            'secretObjectiveMode': 'curated_private',
            'secretRevealMode': 'staged',
            'privateBriefingMode': 'dense',
            'relationshipDramaMode': 'loaded',
        },
    }).json()['generated']['record']
    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Private Briefing Test',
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
    actor = state['actors']['humans'][0]
    assert actor['privateBriefing']['mode'] == 'dense'
    assert actor['privateHandout']
    assert actor['secretRevelationPlan']['revealWindows']
    assert actor['relationshipArcSeeds']
    assert state['characterControl']['relationshipArcs']

    view = client.get(f"/api/play/sessions/{state['sessionId']}/view", params={'actorId': actor['id']})
    assert view.status_code == 200, view.text
    private = view.json()['view']['private']
    assert private['privateBriefing']['mode'] == 'dense'
    assert private['privateHandout']
    assert private['secretRevelationPlan']['dramaticQuestion']

    memory = client.post(f"/api/play/sessions/{state['sessionId']}/memory/search", json={
        'query': actor['name'].split()[0],
        'collectionKeys': ['player_biography'],
        'topK': 5,
    })
    assert memory.status_code == 200, memory.text
    items = memory.json()['search']['items']
    assert items
    assert any('Private pressure:' in str(item.get('body') or '') or 'Hidden objective:' in str(item.get('body') or '') for item in items)


def test_lobby_votes_can_govern_reveal_briefing_and_relationship_modes(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Ash Choir', 'genre': 'grim_fantasy', 'complexityLevel': 'major', 'seed': 61},
    }).json()['generated']['record']
    scenario = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'customWorld': world,
        'payload': {
            'title': 'The Bell Under Soil',
            'skeletonType': 'investigation',
            'complexityLevel': 'major',
            'seed': 62,
            'characterProvisionMode': 'player_selected',
            'characterAuthorshipMode': 'player_authored_only',
            'partyKnowledgeMode': 'strangers',
            'secretObjectiveMode': 'none',
            'secretRevealMode': 'none',
            'privateBriefingMode': 'none',
            'relationshipDramaMode': 'none',
        },
    }).json()['generated']['record']
    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Governance Test',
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
        'managerCode': 'MGR125',
        'joinCode': 'JOIN125',
    })
    assert boot.status_code == 200, boot.text
    payload = boot.json()
    session_id = payload['sessionId']
    actor_id = payload['state']['actors']['humans'][0]['id']
    joined = client.post(f'/api/play/sessions/{session_id}/lobby/join', json={
        'seatName': 'Alice',
        'password': 'JOIN125',
        'actorId': actor_id,
    })
    assert joined.status_code == 200, joined.text
    seat_id = joined.json()['joinedSeatId']
    for category, option_id in (
        ('characterProvisionMode', 'pregenerated_imposed'),
        ('characterAuthorshipMode', 'ai_full_biography'),
        ('partyKnowledgeMode', 'shared_history'),
        ('secretObjectiveMode', 'curated_private'),
        ('secretRevealMode', 'staged'),
        ('privateBriefingMode', 'dense'),
        ('relationshipDramaMode', 'loaded'),
        ('parameterAuthorityMode', 'player_vote'),
    ):
        vote = client.post(f'/api/play/sessions/{session_id}/lobby/vote', json={
            'seatId': seat_id,
            'category': category,
            'optionId': option_id,
        })
        assert vote.status_code == 200, vote.text
    advance = client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={
        'managerCode': 'MGR125',
        'phase': 'in_play',
    })
    assert advance.status_code == 200, advance.text
    session = client.get(f'/api/play/sessions/{session_id}')
    state = session.json()['state']
    assert state['characterControl']['secretRevealMode'] == 'staged'
    assert state['characterControl']['privateBriefingMode'] == 'dense'
    assert state['characterControl']['relationshipDramaMode'] == 'loaded'
    assert state['actors']['humans'][0]['privateBriefing']['mode'] == 'dense'
