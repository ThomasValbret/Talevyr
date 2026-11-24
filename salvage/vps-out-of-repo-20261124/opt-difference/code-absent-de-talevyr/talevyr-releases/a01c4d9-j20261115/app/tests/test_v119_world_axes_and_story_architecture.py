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
    db_path = tmp_path / 'jdr_demo_v119.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _admin_token(client: TestClient) -> str:
    configure = client.post('/api/play/admin/configure', json={'password': 'worldpass'})
    assert configure.status_code == 200, configure.text
    login = client.post('/api/play/admin/login', json={'password': 'worldpass'})
    assert login.status_code == 200, login.text
    token = login.json().get('token')
    assert token
    return token


def test_world_foundry_now_exposes_story_architecture(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    generated = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {
            'title': 'Ash Meridian',
            'genre': 'transhuman_scifi',
            'era': 'far_future',
            'tone': 'paranoid',
            'magicLevel': 'none',
            'techLevel': 'hard_science',
            'horrorMode': 'psychological',
            'secrecy': 'state_secrets',
            'detailDepth': 'deep',
            'surpriseMode': 'hidden_to_players',
            'coherenceBias': 'strict',
            'seed': 77,
        },
    })
    assert generated.status_code == 200, generated.text
    data = generated.json()['generated']
    preview = data['preview']
    foundry = data['record']['game']['worldFoundry']
    assert preview['scenarioAffinities']
    assert preview['storyEngines']
    assert preview['coherenceTests']
    assert preview['improvLanes']
    assert preview['publicAtlas']
    assert preview['hiddenAtlas']
    assert foundry['scenarioAffinities']
    assert foundry['storyEngines']
    assert foundry['coherenceTests']
    assert foundry['documentBundle']['gmDossier']


def test_campaign_scaffold_now_exposes_beats_and_hidden_architecture(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Lantern Reach', 'genre': 'grim_fantasy', 'era': 'medieval', 'seed': 12},
    }).json()['generated']
    campaign = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'payload': {
            'title': 'The Salt Ledger',
            'skeletonType': 'investigation',
            'revelationPace': 'steady',
            'difficulty': 'realistic',
            'partyBond': 'fragile_alliance',
            'mysteryOpacity': 'fog_of_war',
            'prepDepth': 'deep',
            'twistBudget': 'medium',
            'seed': 13,
        },
        'customWorld': world['record'],
    })
    assert campaign.status_code == 200, campaign.text
    generated = campaign.json()['generated']
    preview = generated['preview']
    foundry = generated['record']['game']['campaignFoundry']
    assert preview['scenarioAxes']
    assert preview['narrativeBeats']
    assert preview['hiddenArchitecture']
    assert foundry['scenarioAxes']['skeletonType'] == 'investigation'
    assert foundry['narrativeBeats']
    assert foundry['hiddenArchitecture']['trueMover']
    assert foundry['documentBundle']['gmDossier']


def test_bootstrap_prepares_active_beat_and_memory_connectors(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world_data = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {
            'title': 'Black Orbit Scar',
            'genre': 'grim_scifi',
            'era': 'far_future',
            'tone': 'grim',
            'magicLevel': 'low',
            'techLevel': 'posthuman',
            'horrorMode': 'cosmic',
            'secrecy': 'state_secrets',
            'detailDepth': 'table_ready',
            'surpriseMode': 'ai_curated',
            'coherenceBias': 'balanced',
            'seed': 41,
        },
    }).json()['generated']
    scenario_data = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'payload': {
            'title': 'The Relay Under Mercy Burn',
            'skeletonType': 'heist',
            'revelationPace': 'sharp',
            'difficulty': 'realistic',
            'partyBond': 'cell',
            'mysteryOpacity': 'public_hook_hidden_truth',
            'prepDepth': 'deep',
            'twistBudget': 'high',
            'seed': 42,
        },
        'customWorld': world_data['record'],
    }).json()['generated']

    bootstrap = client.post('/api/play/bootstrap', json={
        'campaignName': 'Foundry Memory Test',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'customWorld': world_data['record'],
        'customScenario': scenario_data['record'],
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'gmMode': 'ai_gm',
        'language': 'en',
        'provider': 'ollama',
        'model': '',
    })
    assert bootstrap.status_code == 200, bootstrap.text
    state = bootstrap.json()['state']
    prepared = state['preparedScenario']
    assert prepared['storyEngines']
    assert prepared['coherenceTests']
    assert prepared['narrativeBeats']
    assert prepared['activeBeat']['name']
    memory = client.get(f"/api/play/sessions/{state['sessionId']}/memory")
    assert memory.status_code == 200, memory.text
    connectors = memory.json()['connectors']
    assert connectors['connectorCount'] == 9
    assert any(row['name'] == 'build_memory_context' for row in connectors['connectors'])
    connector_route = client.get('/api/play/memory/connectors')
    assert connector_route.status_code == 200, connector_route.text
    assert connector_route.json()['connectorCount'] == 9
