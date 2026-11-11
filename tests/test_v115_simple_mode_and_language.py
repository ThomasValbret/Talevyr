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
    db_path = tmp_path / 'jdr_demo_v115.sqlite3'
    os.environ['DB_PATH'] = str(db_path)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def test_play_shell_exposes_simple_mode_and_language_choice(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.get('/play')
    assert response.status_code == 200, response.text
    body = response.text
    assert 'id="setup-mode-simple"' in body
    assert 'id="setup-mode-advanced"' in body
    assert 'id="language-select"' in body
    assert 'name="provider"' in body
    assert 'data-i18n="launchButton"' in body


def test_bootstrap_persists_language_and_french_prompt_contract(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'Campagne VF',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': 'ai_gm',
        'interactionMode': 'shared_text',
        'provider': 'ollama',
        'model': 'qwen2.5:7b-instruct',
        'language': 'fr',
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['state']['config']['language'] == 'fr'
    assert data['state']['meta']['language'] == 'fr'
    dossier = data['state']['promptDossier']
    assert dossier['language'] == 'fr'
    assert dossier['languageName'] == 'French'
    assert 'written in French' in dossier['gmMasterPrompt']
