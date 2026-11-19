from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/talevyr-lot18-candidate/v260.sqlite')
TEST_DB.parent.mkdir(parents=True, exist_ok=True)
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_v260_roleplay_utterance_gets_mj_and_npc_response_without_spending_turn():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v260 living conversation',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': False,
        'joinCode': 'conv260',
        'managerCode': 'host260',
        'gmMode': 'ai_gm',
        'behaviorPolicy': {'conversationResponseMode': 'gm_then_responder_legacy', 'gmTurnPipeline': 'layered_legacy'},
        'language': 'fr',
        'seed': 260,
    }))
    sid = created['sessionId']
    headers = {'X-Table-Capability': created['operatorCapability']['token']}
    state = created['state']
    actor_id = state['actors']['humans'][0]['id']
    # Non-staged bootstrap does not establish the human's position; seed the accepted scene location as test precondition.
    state['actors']['humans'][0]['currentLocation'] = state['scene']['location']
    from branch_demo.engine import _sessions_api
    _sessions_api().update_session_workspace_state(sid, json.dumps(state, ensure_ascii=False))
    npc_id = state['actors']['npcs'][0]['id']

    denied = client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId': actor_id, 'text': 'Je vérifie le contrôle d’autorité.',
        'expressionClass': 'roleplay_utterance', 'addressedToActorId': npc_id,
    })
    assert denied.status_code == 401
    with patch('branch_demo.engine._available_role_runtime_candidates', return_value=[{'provider': 'fixture', 'model': 'fixture'}]), patch('branch_demo.engine.call_chat_provider', return_value={'text': 'Le MJ salue le personnage.', 'provider': 'fixture', 'model': 'fixture'}):
        spoken = _json(client.post(f'/api/play/sessions/{sid}/action', headers={**headers, 'X-Command-Id': 'v260-action-1', 'X-Expected-Revision': str(created['authority']['revision'])}, json={
            'actorId': actor_id,
            'text': 'Je dis au témoin : bonsoir, je viens en paix.',
            'expressionClass': 'roleplay_utterance',
            'addressedToActorId': npc_id,
        }))
    after = spoken['state']
    assert after['turn'] == state['turn']
    assert after['scene']['activeActorId'] == actor_id  # conversation keeps the human's response opportunity
    assert after['lastResolution']['phase'] == 'utterance'
    beat = after['lastResolution']['conversationBeat']
    assert beat['version'] == 'conversation_loop_v1'
    assert beat['responderActorId'] == npc_id
    assert beat['doesNotSpendTurnBudget'] is True
    assert beat['gmText']
    assert beat['responderText']
    assert any((row.get('details') or {}).get('messageClass') == 'conversation_reaction' for row in after['history'])
    assert any((row.get('details') or {}).get('messageClass') == 'conversation_response' for row in after['history'])

    sync = _json(client.get(f'/api/play/sessions/{sid}/sync', headers=headers))
    assert sync['conversationLoop'] == {}  # unauthenticated sync omits the detailed private loop projection
    assert sync['turnLoop']['conversationLoop']['lastBeat']['gmText']


def test_v260_manual_continue_endpoint_keeps_discussion_alive():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v260 manual conversation continue',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'stagedLaunch': False,
        'joinCode': 'conv260b',
        'managerCode': 'host260b',
        'gmMode': 'ai_gm',
        'behaviorPolicy': {'conversationResponseMode': 'gm_then_responder_legacy', 'gmTurnPipeline': 'layered_legacy'},
        'language': 'fr',
        'seed': 261,
    }))
    sid = created['sessionId']
    headers = {'X-Table-Capability': created['operatorCapability']['token']}
    actor_id = created['state']['actors']['humans'][0]['id']
    state = created['state']
    state['actors']['humans'][0]['currentLocation'] = state['scene']['location']
    from branch_demo.engine import _sessions_api
    _sessions_api().update_session_workspace_state(sid, json.dumps(state, ensure_ascii=False))

    denied = client.post(f'/api/play/sessions/{sid}/conversation/continue', json={
        'actorId': actor_id, 'reason': 'Contrôle négatif sans capacité.'
    })
    assert denied.status_code == 401
    with patch('branch_demo.engine._available_role_runtime_candidates', return_value=[{'provider': 'fixture', 'model': 'fixture'}]), patch('branch_demo.engine.call_chat_provider', return_value={'text': 'Le MJ poursuit le dialogue.', 'provider': 'fixture', 'model': 'fixture'}):
        continued = _json(client.post(f'/api/play/sessions/{sid}/conversation/continue', headers={**headers, 'X-Command-Id': 'v260-continue-1', 'X-Expected-Revision': str(created['authority']['revision'])}, json={
            'actorId': actor_id,
            'reason': 'Le joueur regarde le PNJ et attend une réponse.',
        }))
    state = continued['state']
    assert state['lastResolution']['phase'] == 'conversation'
    assert state['conversationLoop']['lastBeat']['trigger'] == 'manual_continue'
    assert state['conversationLoop']['lastBeat']['gmText']
    assert state['conversationLoop']['lastBeat']['doesNotSpendTurnBudget'] is True


def test_v260_table_surface_exposes_conversation_control():
    html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')
    assert 'table-continue-conversation' in html
    assert '/conversation/continue' in js
    assert 'Dernière réponse MJ/PNJ' in js
    assert 'v260 — living conversation reaction loop' in css
