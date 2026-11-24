from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path):
    db_path = tmp_path / 'jdr_demo_v109.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_world_and_campaign_studio_pages_are_served(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    world_page = client.get('/world-studio')
    assert world_page.status_code == 200
    assert 'id="world-form"' in world_page.text
    campaign_page = client.get('/campaign-studio')
    assert campaign_page.status_code == 200
    assert 'id="campaign-form"' in campaign_page.text


def test_admin_auth_world_generation_and_campaign_save_work(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    configured = client.post('/api/play/admin/configure', json={'password': 'tavern'})
    assert configured.status_code == 200, configured.text
    login = client.post('/api/play/admin/login', json={'password': 'tavern'})
    assert login.status_code == 200, login.text
    token = login.json()['token']

    world = client.post('/api/play/world-studio/generate', json={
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
            'seed': 31,
        },
        'saveToLibrary': True,
    })
    assert world.status_code == 200, world.text
    world_record = world.json()['generated']['record']
    assert world_record['game']['frame']['genre'] == 'transhuman_scifi'
    assert world.json()['saved']['saved'] is True

    campaign = client.post('/api/play/campaign-studio/generate', json={
        'adminToken': token,
        'worldId': world.json()['saved']['record']['id'],
        'payload': {
            'title': 'The Quiet Breach',
            'skeletonType': 'investigation',
            'revelationPace': 'sharp',
            'difficulty': 'realistic',
            'partyBond': 'cell',
            'seed': 19,
        },
        'saveToLibrary': True,
    })
    assert campaign.status_code == 200, campaign.text
    scenario = campaign.json()['generated']['record']
    assert scenario['game']['frame']['difficulty'] == 'realistic'
    catalog = client.get('/api/play/catalog').json()
    assert any(row['id'] == world.json()['saved']['record']['id'] for row in catalog['worlds'])
    assert any(row['id'] == campaign.json()['saved']['record']['id'] for row in catalog['scenarios'])


def test_bootstrap_exposes_director_stack_and_interaction_mode(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Director Stack Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'interactionMode': 'seat_whispers',
        'provider': 'ollama',
        'model': '',
        'seed': 91,
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    assert state['interactionPolicy']['mode'] == 'seat_whispers'
    assert state['interactionPolicy']['privatePerception'] is True
    roles = {row['role'] for row in state['directorStack']['roles']}
    assert {'world_foundry', 'campaign_architect', 'rules_arbiter', 'perception_dispatcher', 'gm_presenter'} <= roles
    debug = client.get(f"/api/play/sessions/{response.json()['sessionId']}/debug")
    assert debug.status_code == 200
    assert debug.json()['hiddenEngineGraph']['directorStack']['version'] .startswith('director_stack_v')


def test_private_view_filters_whisper_history(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Seat View Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'worldId': 'sunfall_realms_high_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'sunfall_adventuring_band',
        'scenarioId': 'vault_under_sapphire_way',
        'interactionMode': 'seat_whispers',
        'provider': 'ollama',
        'model': '',
        'seed': 9,
    })
    assert response.status_code == 200, response.text
    bundle = response.json()
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    joined = client.post(f'/api/play/sessions/{session_id}/join-seat', json={'seatId': 'seat_alpha', 'displayName': 'Seat Alpha', 'actorId': actor_id, 'role': 'player'})
    assert joined.status_code == 200

    acted = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'sneak toward the vault seam with a lantern hooded',
        'roll': {'formula': '1d20+12', 'label': 'sneak'},
    })
    assert acted.status_code == 200, acted.text

    shared_view = client.get(f'/api/play/sessions/{session_id}/view')
    actor_view = client.get(f'/api/play/sessions/{session_id}/view', params={'actorId': actor_id})
    assert shared_view.status_code == 200
    assert actor_view.status_code == 200
    shared_texts = [row['text'] for row in shared_view.json()['state']['history']]
    actor_texts = [row['text'] for row in actor_view.json()['state']['history']]
    assert not any('Private to' in text for text in shared_texts)
    assert any('Private to' in text for text in actor_texts)
