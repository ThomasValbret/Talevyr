from __future__ import annotations

import importlib
import os
import random
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fresh_client(tmp_path: Path):
    db_path = tmp_path / 'jdr_demo_v108.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app), main


def test_compatibility_endpoint_returns_advisory_warnings(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    response = client.get('/api/play/compatibility', params={
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'd20_light',
        'castId': 'sunfall_adventuring_band',
        'scenarioId': 'the_blood_ledger',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcDensity': 'normal',
        'gmMode': 'ai_gm',
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['warnings']
    assert data['status'] in {'mixed', 'risky'}
    assert any(row['code'] in {'cast_theme_mismatch', 'scenario_theme_mismatch', 'rules_tension'} for row in data['warnings'])


def test_branch_character_library_can_store_and_reuse_roster_assets(tmp_path: Path, monkeypatch) -> None:
    client, _ = _fresh_client(tmp_path)
    from branch_demo import character_assets
    monkeypatch.setattr(character_assets, 'USER_ROOT', tmp_path / 'character_rosters')
    assert client.post('/api/play/admin/configure', json={'password': 'synthetic-admin-pass'}).status_code == 200
    admin_token = client.post('/api/play/admin/login', json={'password': 'synthetic-admin-pass'}).json()['token']
    save_response = client.post('/api/play/character/library', json={
        'adminToken': admin_token,
        'payload': {
            'title': 'Court Pair',
            'worldId': 'velvet_nocturne_court',
            'rulesetId': 'rapid_d6',
            'playerCharacters': [{'id': 'pc_mara', 'name': 'Mara Voss', 'role': 'player character', 'archetype': 'Court Envoy', 'inventory': ['silver lighter']}],
            'aiCharacters': [{'id': 'ai_rook', 'name': 'Rook Dant', 'role': 'ally', 'inventory': ['lock picks']}],
            'npcCharacters': [{'id': 'npc_pike', 'name': 'Pike Morren', 'role': 'enforcer'}],
        }
    })
    assert save_response.status_code == 200, save_response.text
    asset_id = save_response.json()['record']['id']

    listed = client.get('/api/play/character/library')
    assert listed.status_code == 200
    assert any(row['id'] == asset_id for row in listed.json()['items'])

    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Roster Asset Bootstrap',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'off',
        'worldId': 'velvet_nocturne_court',
        'rulesetId': 'rapid_d6',
        'castId': 'velvet_coterie',
        'scenarioId': 'the_blood_ledger',
        'characterAssetId': asset_id,
        'provider': 'ollama',
        'model': '',
    })
    assert boot.status_code == 200, boot.text
    state = boot.json()['state']
    assert state['meta']['characterAssetId'] == asset_id
    assert state['actors']['humans'][0]['name'] == 'Mara Voss'
    assert state['assetLibrary']['characterAssets'][0]['id'] == asset_id


def test_all_ai_table_requires_explicit_ai_party_and_actor_sheets_are_thicker(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    failing = client.post('/api/play/bootstrap', json={
        'campaignName': 'No Hidden Party',
        'saveSlotName': 'autosave',
        'humanPlayers': 0,
        'aiPlayers': 0,
        'npcEnabled': False,
        'worldId': 'sunfall_realms_high_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'sunfall_adventuring_band',
        'scenarioId': 'vault_under_sapphire_way',
        'gmMode': 'all_ai_table',
    })
    assert failing.status_code == 422
    assert 'requires at least one AI player' in failing.text

    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Thick Sheets',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'sunfall_realms_high_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'sunfall_adventuring_band',
        'scenarioId': 'vault_under_sapphire_way',
        'seed': 42,
        'provider': 'ollama',
        'model': '',
    })
    assert boot.status_code == 200, boot.text
    actor = boot.json()['state']['actors']['humans'][0]
    assert 'equipment' in actor and 'equipped' in actor['equipment']
    assert 'progression' in actor and actor['progression']['level'] == 1
    assert 'wounds' in actor


def test_table_sync_and_progression_revision_update_with_action(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    boot = client.post('/api/play/bootstrap', json={
        'campaignName': 'Sync Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'sunfall_realms_high_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'sunfall_adventuring_band',
        'scenarioId': 'vault_under_sapphire_way',
        'seed': 17,
        'provider': 'ollama',
        'model': '',
    })
    assert boot.status_code == 200, boot.text
    bundle = boot.json()
    session_id = bundle['sessionId']
    actor_id = bundle['state']['actors']['humans'][0]['id']

    sync0 = client.get(f'/api/play/sessions/{session_id}/sync')
    assert sync0.status_code == 200
    rev0 = sync0.json()['revision']

    joined = client.post(f'/api/play/sessions/{session_id}/join-seat', json={'seatId': 'quentin_local', 'displayName': 'Quentin', 'actorId': actor_id, 'role': 'player'})
    assert joined.status_code == 200
    assert any(row['seatId'] == 'quentin_local' for row in joined.json()['seatClaims'])

    engine = importlib.import_module('branch_demo.engine')
    rng = random.Random(17 + 1 * 37)
    predicted = engine._parse_roll_formula('1d20+2', rng)
    resolution = engine._resolve_d20_light('search', predicted)

    acted = client.post(f'/api/play/sessions/{session_id}/action', json={
        'actorId': actor_id,
        'text': 'search the vault methodically',
        'roll': {'formula': '1d20+2', 'label': 'search'},
    })
    assert acted.status_code == 200, acted.text
    state = acted.json()['state']
    assert state['tableSync']['revision'] > rev0
    human = state['actors']['humans'][0]
    assert 'progression' in human
    if resolution.outcome not in {'failure', 'mishap'}:
        assert human['progression']['xp'] >= 1 or human['progression']['level'] >= 2


def test_play_shell_and_character_studio_expose_new_branch_surfaces(tmp_path: Path) -> None:
    client, _ = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200
    assert 'id="compatibility-view"' in play.text
    assert 'id="character-asset-select"' in play.text
    assert 'id="table-sync-view"' in play.text

    studio = client.get('/character-studio')
    assert studio.status_code == 200
    assert 'id="save-character-library"' in studio.text
    assert 'id="character-library-list"' in studio.text
