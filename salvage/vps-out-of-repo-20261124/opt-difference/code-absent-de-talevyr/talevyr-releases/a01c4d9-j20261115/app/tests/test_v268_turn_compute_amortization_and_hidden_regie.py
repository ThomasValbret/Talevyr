from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v268_turn_compute_amortization.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_v268_hidden_regie_events_still_happen_but_stay_out_of_table_narrative():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v268 amortized turn compute',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': False,
        'joinCode': 'turn268',
        'managerCode': 'host268',
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': 268,
        'turnComputationPolicy': {
            'preGameAcceptedMinutes': 240,
            'turnSliceSeconds': 2,
            'targetVisibleWaitSeconds': 30,
            'pulseEverySlices': 1,
        },
    }))
    sid = created['sessionId']
    actor_id = created['state']['actors']['humans'][0]['id']
    npc_id = created['state']['actors']['npcs'][0]['id']

    spoken = _json(client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId': actor_id,
        'text': 'Je dis au témoin : « Ces rumeurs vont nous coûter cher si personne ne parle. »',
        'expressionClass': 'roleplay_utterance',
        'addressedToActorId': npc_id,
    }))
    state = spoken['state']
    assert state['turnComputation']['version'] == 'turn_compute_amortization_v1'
    assert state['turnComputation']['completed']
    assert state['turnComputation']['queue']
    assert state['turnComputation']['visiblePulses']
    assert any((row.get('source') or '').startswith('npc_') for row in state['history'])

    sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    narrative = sync['tableNarrative']['feed']
    assert not any(str(row.get('source') or '').startswith('npc_') for row in narrative)
    assert any(row.get('source') == 'turn_compute_pulse' for row in narrative)
    turn_loop = sync['turnLoop']
    assert turn_loop['turnComputation']['version'] == 'turn_compute_amortization_v1'
    assert turn_loop['turnComputation']['hiddenRegie']['totalEvents'] >= 1
    assert turn_loop['hiddenRegie']['tableNarrativeHiddenByDefault'] is True
    assert turn_loop['turnComputation']['policy']['preGameGeneration']['canRunOvernight'] is True
    assert turn_loop['turnComputation']['policy']['liveTurnComputation']['mode'] == 'amortized_between_table_outputs'


def test_v268_table_regie_discloses_compute_and_hidden_regie_only_inside_details():
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    assert 'Calcul réparti' in js
    assert 'Régie PNJ cachée' in js
    assert 'Préparation avant partie' in js
    assert 'hiddenRegie' in js
    assert 'turnComputation' in js
    assert 'pre-game-accepted-minutes' in html
    assert 'turn-visible-wait-seconds' in html
    assert 'turn-slice-seconds' in html
    assert 'turnComputationPolicy' in play_js
