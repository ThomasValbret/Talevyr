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
    db_path = tmp_path / 'jdr_demo_v131.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_catalog_and_character_options_expose_new_rules_family_and_actor_categories(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    catalog = client.get('/api/play/catalog')
    assert catalog.status_code == 200, catalog.text
    ruleset_ids = {row['id'] for row in catalog.json()['rulesets']}
    assert 'gothic_hunger_d10' in ruleset_ids

    response = client.get('/api/play/character/options', params={'worldId': 'velvet_nocturne_court', 'rulesetId': 'gothic_hunger_d10'})
    assert response.status_code == 200, response.text
    data = response.json()
    profile = data['options']['rulesProfile']
    assert profile['family'] == 'd10_pool'
    assert profile['primaryDie'] == 'd10'
    assert 'powers' in profile['characterColumns']
    category_ids = {row['id'] for row in data['actorCategories']}
    assert {'player_human', 'player_ai', 'npc_major_support', 'antagonist'} <= category_ids
    assert 'Vampire' in data['options']['species']


def test_generated_human_and_ai_pcs_share_sheet_model_and_swap_hints(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    human = client.post('/api/play/character/generate', json={
        'worldId': 'velvet_nocturne_court',
        'rulesetId': 'gothic_hunger_d10',
        'roleType': 'player_human',
        'count': 1,
        'seed': 77,
    })
    ai = client.post('/api/play/character/generate', json={
        'worldId': 'velvet_nocturne_court',
        'rulesetId': 'gothic_hunger_d10',
        'roleType': 'player_ai',
        'count': 1,
        'seed': 77,
    })
    assert human.status_code == 200, human.text
    assert ai.status_code == 200, ai.text
    h_row = human.json()['characters'][0]
    a_row = ai.json()['characters'][0]
    assert h_row['actorCategory'] == 'player_human'
    assert a_row['actorCategory'] == 'player_ai'
    assert h_row['type'] == 'human'
    assert a_row['type'] == 'ai'
    assert h_row['rulesSheet']['profileId'] == a_row['rulesSheet']['profileId'] == 'gothic_hunger_pool'
    assert h_row['rulesSheet']['columns'] == a_row['rulesSheet']['columns']
    assert h_row['controlSwapReady'] is True
    assert a_row['controlSwapReady'] is True
    assert 'player_ai' in h_row['swapCompatibleWith']
    assert 'player_human' in a_row['swapCompatibleWith']
    resource_ids = {row['id'] for row in h_row['resources']}
    assert {'health', 'willpower', 'hunger', 'humanity'} <= resource_ids


def test_antagonist_generation_uses_npc_kind_and_major_threat_structure(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    generated = client.post('/api/play/character/generate', json={
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'roleType': 'antagonist',
        'count': 1,
        'seed': 99,
    })
    assert generated.status_code == 200, generated.text
    row = generated.json()['characters'][0]
    assert row['actorCategory'] == 'antagonist'
    assert row['type'] == 'npc'
    assert row['actorAlignment'] == 'threat'
    assert row['actorImportance'] == 'antagonist'
    assert row['rulesSheet']['family'] == 'd100'
    assert any(track['id'] == 'sanity' for track in row['resources'])


def test_bootstrap_preserves_actor_categories_and_rules_sheet_metadata(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Taxonomy bootstrap',
        'saveSlotName': 'autosave',
        'humanPlayers': 0,
        'aiPlayers': 0,
        'npcEnabled': False,
        'worldId': 'velvet_nocturne_court',
        'rulesetId': 'gothic_hunger_d10',
        'castId': 'velvet_coterie',
        'scenarioId': 'the_blood_ledger',
        'playerCharacters': [
            {
                'id': 'pc_h',
                'name': 'Sabine Voss',
                'actorCategory': 'player_human',
                'controlSwapReady': True,
                'stats': {'presence': 2, 'grit': 2},
                'rulesProfile': {'family': 'd10_pool', 'id': 'gothic_hunger_pool'},
                'rulesSheet': {'profileId': 'gothic_hunger_pool', 'columns': ['attributes', 'perks', 'skills', 'powers']},
                'resources': [{'id': 'hunger', 'label': 'Hunger', 'current': 1, 'max': 5}],
            }
        ],
        'aiCharacterRoster': [
            {
                'id': 'pc_ai',
                'name': 'Rook Ash',
                'actorCategory': 'player_ai',
                'controlSwapReady': True,
                'stats': {'agility': 2, 'presence': 2},
                'rulesProfile': {'family': 'd10_pool', 'id': 'gothic_hunger_pool'},
                'rulesSheet': {'profileId': 'gothic_hunger_pool', 'columns': ['attributes', 'perks', 'skills', 'powers']},
                'resources': [{'id': 'hunger', 'label': 'Hunger', 'current': 2, 'max': 5}],
            }
        ],
        'provider': 'ollama',
        'model': '',
    })
    assert response.status_code == 200, response.text
    state = response.json()['state']
    human = state['actors']['humans'][0]
    ai = state['actors']['aiPlayers'][0]
    assert human['actorCategory'] == 'player_human'
    assert ai['actorCategory'] == 'player_ai'
    assert human['controlSwapReady'] is True
    assert ai['controlSwapReady'] is True
    assert human['rulesSheet']['profileId'] == 'gothic_hunger_pool'
    assert ai['rulesSheet']['profileId'] == 'gothic_hunger_pool'


def test_generation_manifest_and_docs_point_to_rules_taxonomy_guide(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/api/play/generation/docs')
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['documents']['rulesSystemsAndActorTaxonomyGuide'] == 'docs/jdr_rules_systems_and_actor_taxonomy_guide.md'
    runtime_keys = {row['key'] for row in data['mechanisms']['runtime']}
    assert {'actor_taxonomy', 'rules_system_profiles'} <= runtime_keys
    guide = (ROOT / 'docs' / 'jdr_rules_systems_and_actor_taxonomy_guide.md').read_text(encoding='utf-8').lower()
    assert 'player_human' in guide
    assert 'player_ai' in guide
    assert 'gothic hunger d10' in guide
    assert 'investigator d100' in guide
