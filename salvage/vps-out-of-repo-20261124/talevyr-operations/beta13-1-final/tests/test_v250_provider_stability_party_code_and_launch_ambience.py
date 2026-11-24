from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v250_provider_stability_party_code.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app

PLAY_HTML = ROOT / 'branch_demo_static' / 'play.html'
PLAY_JS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.js'
ENGINE = ROOT / 'branch_demo' / 'engine.py'
CSS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.css'


def read(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_launch_corridor_exposes_party_code_progress_countdown_and_provider_diagnostics():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v250 corridor code progress',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'stagedLaunch': True,
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': 250,
        'managerCode': 'MJ250',
        'joinCode': 'TABLE250',
        'aiLaunchSlots': [
            {'id': 'secondary_smoke', 'label': 'IA spécialisée smoke', 'provider': 'local_smoke', 'model': 'stub', 'validationOk': True, 'roles': ['npc_director']}
        ],
    }))
    lobby = created['lobby']
    corridor = lobby['launchCorridor']
    assert corridor['version'] == 'launch_corridor_v2'
    assert corridor['partyCode']['joinCode'] == 'TABLE250'
    assert corridor['partyCode']['managerCode'] == 'MJ250'
    assert corridor['partyCode']['playerUrlWithCode'].endswith('joinCode=TABLE250')
    assert corridor['progressSteps']
    assert any(step['label'] == 'Création du monde' for step in corridor['progressSteps'])
    assert corridor['activeProgressStep']['phase'] == 'world_vote'
    assert corridor['launchCountdown']['seconds'] == 5
    assert corridor['providerDiagnostics']['version'] == 'provider_launch_diagnostics_v1'
    assert any(slot['usable'] for slot in corridor['providerDiagnostics']['slots'])

    advanced = _json(client.post(f"/api/play/sessions/{created['sessionId']}/lobby/advance", json={'managerCode': 'MJ250', 'phase': 'ready_check'}))
    ready_corridor = advanced['lobby']['launchCorridor']
    assert ready_corridor['launchCountdown']['enabled'] is True
    assert ready_corridor['activeProgressStep']['phase'] == 'ready_check'


def test_frontend_has_restorable_provider_validation_and_visible_launch_room_code_progress():
    html = read(PLAY_HTML)
    js = read(PLAY_JS)
    css = read(CSS)
    assert 'launch-room-party-code' in html
    assert 'launch-room-progress' in html
    assert 'launch-room-countdown' in html
    assert 'function persistProviderValidation' in js
    assert 'function restoreProviderValidationForCurrentSetup' in js
    assert 'providerValidationStorageKey' in js
    assert 'sessionStorage.setItem' in js
    assert 'renderLaunchRoomPartyCode' in js
    assert 'renderLaunchRoomProgress' in js
    assert 'startLaunchCountdownAndOpen' in js
    assert 'data-copy-party-code' in js
    assert '.party-code-big' in css
    assert '.launch-progress-step.active' in css
    assert '.countdown-number' in css
