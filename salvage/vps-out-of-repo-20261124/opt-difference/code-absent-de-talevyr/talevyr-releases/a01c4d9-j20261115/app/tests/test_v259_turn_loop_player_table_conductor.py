from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v259_turn_loop.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_v259_turn_loop_frame_exposes_active_actor_and_skip_endpoint():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v259 turn loop smoke',
        'humanPlayers': 2,
        'aiPlayers': 0,
        'npcEnabled': False,
        'stagedLaunch': False,
        'joinCode': 'loop259',
        'managerCode': 'host259',
        'gmMode': 'human_facilitated',
        'language': 'fr',
        'seed': 259,
    }))
    sid = created['sessionId']
    active_actor_id = str(created['state']['scene']['activeActorId'])
    assert active_actor_id

    joined = _json(client.post(f'/api/play/sessions/{sid}/lobby/join', json={
        'seatName': 'Touriste',
        'password': 'loop259',
        'actorId': active_actor_id,
        'bio': 'Teste explicitement la boucle de tour.',
    }))
    seat_id = joined['joinedSeatId']

    view = _json(client.get(f'/api/play/sessions/{sid}/view?seatId={seat_id}&actorId={active_actor_id}'))
    loop = view['view']['turnLoop']
    assert loop['version'] == 'turn_loop_v1'
    assert loop['activeActorId'] == active_actor_id
    assert loop['viewerIsActive'] is True
    assert loop['viewerCanAct'] is True
    assert loop['requiredNext'] == 'active_actor_action'
    assert len(loop['turnOrder']) == 2

    sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    assert sync['turnLoop']['activeActorId'] == active_actor_id
    assert sync['turnLoop']['pendingRollCount'] == 0

    skipped = _json(client.post(f'/api/play/sessions/{sid}/turn/skip', json={
        'actorId': active_actor_id,
        'reason': 'passe son tour pour laisser respirer la scène.',
    }))
    after = skipped['state']
    assert after['lastResolution']['phase'] == 'turn_skip'
    assert after['scene']['activeActorId'] != active_actor_id
    assert after['runtimeTurnState']['eventLog'][-1]['kind'] == 'turn_advanced'


def test_v259_table_surface_contains_turn_loop_controls():
    html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')
    assert 'table-turn-loop' in html
    assert 'table-advance-ai-turn' in html
    assert 'table-skip-turn' in html
    assert 'function renderTurnLoop' in js
    assert '/turn/skip' in js
    assert 'v259 — playable turn loop conductor' in css
