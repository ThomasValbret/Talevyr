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
    db_path = tmp_path / 'jdr_demo_v118.sqlite3'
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


def test_world_studio_exposes_foundry_axes_and_preview(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    options = client.get('/api/play/world-studio/options')
    assert options.status_code == 200, options.text
    payload = options.json()['options']
    assert {'detailDepth', 'surpriseMode', 'coherenceBias'} <= set(payload)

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
        'saveToLibrary': True,
    })
    assert generated.status_code == 200, generated.text
    data = generated.json()['generated']
    preview = data['preview']
    assert preview['pillars']
    assert preview['regions']
    assert preview['factions']
    assert preview['adventureSeeds']
    foundry = data['record']['game']['worldFoundry']
    assert foundry['premise']
    assert foundry['guardrails']
    assert generated.json()['saved']['saved'] is True


def test_campaign_studio_builds_hidden_truth_and_contingencies(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    token = _admin_token(client)
    world = client.post('/api/play/world-studio/generate', json={
        'adminToken': token,
        'payload': {'title': 'Lantern Reach', 'genre': 'grim_fantasy', 'era': 'medieval', 'seed': 12},
        'saveToLibrary': False,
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
    assert preview['hiddenTruth']
    assert len(preview['fronts']) >= 1
    assert len(preview['contingencyRoutes']) >= 1
    foundry = generated['record']['game']['campaignFoundry']
    assert foundry['visibleHook']
    assert foundry['revelationLadder']
    assert foundry['escapeRoutes']


def test_bootstrap_with_foundry_assets_prepares_scenario_and_memory(tmp_path: Path) -> None:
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
    assert prepared['hiddenTruth']
    assert prepared['fronts']
    assert state['promptDossier']['worldFoundryText']
    assert state['promptDossier']['campaignFoundryText']
    assert state['promptDossier']['preparedScenarioSummary']

    project_memory = client.get(f"/api/play/sessions/{state['sessionId']}/memory")
    assert project_memory.status_code == 200, project_memory.text
    search = client.post(f"/api/play/sessions/{state['sessionId']}/memory/search", json={
        'query': prepared['hiddenTruth'].split()[0],
        'collectionKeys': ['campaign_frame', 'world_lore'],
        'topK': 6,
    })
    assert search.status_code == 200, search.text
    items = search.json()['search']['items']
    assert items
    assert any(item['collectionKey'] in {'campaign_frame', 'world_lore'} for item in items)


def test_world_and_campaign_studio_pages_render_structured_preview_shells(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    world_page = client.get('/world-studio')
    campaign_page = client.get('/campaign-studio')
    assert world_page.status_code == 200, world_page.text
    assert campaign_page.status_code == 200, campaign_page.text
    assert 'world-foundry-preview' in world_page.text
    assert 'campaign-foundry-preview' in campaign_page.text
