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
    db_path = tmp_path / 'jdr_demo_v107.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_catalog_contains_expanded_worlds_rules_and_modes(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/catalog')
    assert response.status_code == 200
    data = response.json()
    world_ids = {row['id'] for row in data['worlds']}
    ruleset_ids = {row['id'] for row in data['rulesets']}
    assert {'sunfall_realms_high_fantasy', 'grimreach_old_world', 'voidfront_transhuman', 'imperium_night_sector', 'black_lodge_mythos', 'velvet_nocturne_court'} <= world_ids
    assert {'d20_light', 'edge_2d6', 'rapid_d6', 'investigator_d100'} <= ruleset_ids
    assert data['features']['characterStudio'] is True
    assert data['features']['aiTableAdvance'] is True
    assert any(row['value'] == 'all_ai_table' for row in data['gmModes'])


def test_character_studio_endpoints_generate_portraits_and_options(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    options = client.get('/api/play/character/options', params={'worldId': 'sunfall_realms_high_fantasy', 'rulesetId': 'd20_light'})
    assert options.status_code == 200, options.text
    payload = options.json()
    assert payload['selectedWorld']['id'] == 'sunfall_realms_high_fantasy'
    assert 'Fighter' in payload['options']['archetypes']

    generated = client.post('/api/play/character/generate', json={
        'worldId': 'sunfall_realms_high_fantasy',
        'rulesetId': 'd20_light',
        'roleType': 'player',
        'count': 2,
        'archetype': 'Ranger',
        'seed': 77,
    })
    assert generated.status_code == 200, generated.text
    data = generated.json()
    assert len(data['characters']) == 2
    assert data['characters'][0]['portraitSvg'].startswith('<svg')
    assert data['characters'][0]['archetype'] == 'Ranger'


def test_all_ai_table_can_bootstrap_without_humans_and_advance_turns(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'All AI Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 0,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': 'all_ai_table',
        'provider': 'ollama',
        'model': '',
        'seed': 123,
    })
    assert response.status_code == 200, response.text
    bundle = response.json()
    session_id = bundle['sessionId']
    assert bundle['state']['config']['humanPlayers'] == 0
    assert bundle['state']['actors']['aiPlayers']

    advanced = client.post(f'/api/play/sessions/{session_id}/advance-ai', json={'steps': 2})
    assert advanced.status_code == 200, advanced.text
    state = advanced.json()['state']
    assert state['turn'] >= 1
    assert any(entry['type'] in {'ai', 'player', 'gm'} for entry in state['history'])


def test_bootstrap_accepts_imported_character_rosters(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Imported Characters',
        'saveSlotName': 'autosave',
        'humanPlayers': 0,
        'aiPlayers': 0,
        'npcEnabled': False,
        'worldId': 'velvet_nocturne_court',
        'rulesetId': 'rapid_d6',
        'castId': 'velvet_coterie',
        'scenarioId': 'the_blood_ledger',
        'playerCharacters': [
            {'id': 'pc_1', 'name': 'Mara Voss', 'role': 'player character', 'stats': {'presence': 2, 'grit': 2}, 'inventory': ['silver lighter'], 'archetype': 'Court Envoy'}
        ],
        'aiCharacterRoster': [
            {'id': 'ai_1', 'name': 'Rook Ash', 'role': 'ally', 'policy': 'sneak', 'stats': {'agility': 2}, 'inventory': ['lock picks']}
        ],
        'provider': 'ollama',
        'model': '',
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    assert state['actors']['humans'][0]['name'] == 'Mara Voss'
    assert state['actors']['aiPlayers'][0]['name'] == 'Rook Ash'


def test_user_library_save_makes_new_world_visible(tmp_path: Path, monkeypatch) -> None:
    client = _fresh_client(tmp_path)
    from branch_demo import content
    monkeypatch.setattr(content, 'USER_LIBRARY_ROOT', tmp_path / 'user_library')
    assert client.post('/api/play/admin/configure', json={'password': 'synthetic-admin-pass'}).status_code == 200
    admin_token = client.post('/api/play/admin/login', json={'password': 'synthetic-admin-pass'}).json()['token']
    response = client.post('/api/play/library/worlds', json={
        'adminToken': admin_token,
        'payload': {
            'id': 'table_test_world',
            'title': 'Table Test World',
            'description': 'Stored in the branch-side user library.',
            'game': {
                'summary': 'For tests only.',
                'startingLocations': ['Unit Test Gate'],
                'hooks': ['A deterministic mystery appears.'],
                'sceneTags': ['test'],
            },
        }
    })
    assert response.status_code == 200, response.text
    catalog = client.get('/api/play/catalog').json()
    assert any(row['id'] == 'user_table_test_world' for row in catalog['worlds'])


def test_character_studio_page_is_served(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/character-studio')
    assert response.status_code == 200
    assert 'Character studio' in response.text
    assert 'id="character-form"' in response.text
