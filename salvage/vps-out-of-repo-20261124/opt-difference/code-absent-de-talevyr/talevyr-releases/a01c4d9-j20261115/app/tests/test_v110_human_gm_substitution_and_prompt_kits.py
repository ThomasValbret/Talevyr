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
    db_path = tmp_path / 'jdr_demo_v110.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_human_gm_mode_exposes_non_monolithic_director_controllers(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Human GM Support Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'sunfall_realms_high_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'sunfall_adventuring_band',
        'scenarioId': 'vault_under_sapphire_way',
        'gmMode': 'human_gm_ai_team',
        'provider': 'ollama',
        'model': '',
        'directorStack': {
            'controllers': {
                'gm_presenter': 'human',
                'npc_director': 'provider_or_prompt_kit',
            }
        },
    })
    assert response.status_code == 200, response.text
    stack = response.json()['state']['directorStack']
    assert stack['version'] .startswith('director_stack_v')
    assert stack['facadeRole'] == 'gm_presenter'
    assert stack['supportsHumanSubstitution'] is True
    assert stack['controllerSummary']['gm_presenter'] == 'human'
    assert stack['controllerSummary']['npc_director'] == 'provider_or_prompt_kit'
    roles = {row['role']: row for row in stack['roles']}
    assert roles['gm_presenter']['memoryPlane'] == 'presentation'
    assert roles['campaign_architect']['memoryPlane'] == 'campaign'
    assert roles['gm_presenter']['substitutableByHuman'] is True
    assert roles['rules_arbiter']['substitutableByHuman'] is False


def test_gm_assist_bundle_contains_prompt_kits_and_custom_overrides(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Prompt Kit Proof',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'velvet_nocturne_court',
        'rulesetId': 'rapid_d6',
        'castId': 'velvet_coterie',
        'customScenario': {
            'title': 'Custom Court Trouble',
            'description': 'A bounded custom scenario for testing human GM support.',
            'game': {
                'objective': 'Secure the ledger before dawn',
                'danger': 'The court closes ranks',
                'opening': 'The mirrors are already whispering.',
                'sceneTags': ['court', 'intrigue'],
                'npcs': [
                    {'name': 'Mistress Vale', 'role': 'court broker', 'temperament': 'cold'}
                ]
            }
        },
        'gmMode': 'co_gm_ai_support',
        'customPromptBundle': {
            'humanGmNotes': 'Keep the GM voice unified even when consulting assistants.',
            'npcPromptOverrides': {
                'Mistress Vale': 'Play Mistress Vale as poised, debt-aware, and never fully candid.'
            }
        },
        'provider': 'ollama',
        'model': '',
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']
    assist = client.get(f'/api/play/sessions/{session_id}/gm-assist')
    assert assist.status_code == 200, assist.text
    bundle = assist.json()['assist']
    assert bundle['gmMode'] == 'co_gm_ai_support'
    assert bundle['supportsHumanSubstitution'] is True
    assert 'world, campaign, rules, perception, NPC, companion, and presentation planes' in bundle['gmAssistPrimer']
    assert bundle['presentationPolicy'].lower().startswith('present to the table as one coherent gm voice')
    assert bundle['rulesCueCards']
    assert bundle['npcPromptKits']
    first = bundle['npcPromptKits'][0]
    assert first['name'] == 'Mistress Vale'
    assert 'poised, debt-aware' in first['prompt']
    assert first['gmMediation'].lower().startswith('deliver this npc through gm framing')


def test_play_shell_exposes_gm_assist_panel(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200
    assert 'id="load-gm-assist"' in play.text
    assert 'id="gm-assist-view"' in play.text
