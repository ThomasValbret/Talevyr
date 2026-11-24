from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v267_table_first_narrative.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_v267_table_narrative_feed_surfaces_mj_and_pnj_text_without_regie_noise():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v267 table narrative',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': False,
        'joinCode': 'narrative267',
        'managerCode': 'host267',
        'gmMode': 'ai_gm',
        'behaviorPolicy': {'conversationResponseMode': 'gm_then_responder_legacy', 'gmTurnPipeline': 'layered_legacy'},
        'language': 'fr',
        'seed': 267,
    }))
    sid = created['sessionId']
    actor_id = created['state']['actors']['humans'][0]['id']
    npc_id = created['state']['actors']['npcs'][0]['id']

    initial_view = _json(client.get(f'/api/play/sessions/{sid}/view'))
    initial_feed = initial_view['view']['tableNarrative']['feed']
    assert initial_view['view']['tableNarrative']['version'] == 'table_narrative_feed_v1'
    assert any(row['label'] == 'Ouverture MJ' for row in initial_feed)

    _json(client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId': actor_id,
        'text': 'Je dis au témoin : « Bonsoir, je viens en paix. »',
        'expressionClass': 'roleplay_utterance',
        'addressedToActorId': npc_id,
    }))
    sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    feed = sync['tableNarrative']['feed']
    labels = [row['label'] for row in feed]
    sources = [row['source'] for row in feed]

    assert 'PJ' in labels
    assert 'MJ' in labels
    assert 'PNJ' in labels
    assert any('Bonsoir' in row['text'] for row in feed)
    assert any(row['source'].startswith('conversation_') and row['label'] == 'MJ' for row in feed)
    assert any(row['source'].startswith('conversation_') and row['label'] == 'PNJ' for row in feed)
    assert not any(source.startswith('npc_') for source in sources)


def test_v267_static_table_loads_live_without_seat_and_collapses_lobby_panels():
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')

    assert "if (!sid) return;" in js
    assert "if (!sid || !state.seatId) return;" not in js
    assert 'renderNarrativeFeed(viewData, syncData)' in js
    assert 'isPlayerFacingTranscriptEntry' in js
    assert 'setHidden(els.primaryPanel, isLiveTable && !state.ui.showJoinDetails)' in js
    assert 'setHidden(els.statePanel, isLiveTable && !state.ui.showTableDetails)' in js
    assert 'table-narrative-feed' in html
    assert 'Récit de table' in html
    assert 'table-first narrative surface' in css
