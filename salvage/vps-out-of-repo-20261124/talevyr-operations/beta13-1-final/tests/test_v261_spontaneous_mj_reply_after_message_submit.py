from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v261_spontaneous_mj_reply.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_v261_player_message_submit_triggers_spontaneous_mj_and_responder_reply():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v261 spontaneous reply',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': False,
        'joinCode': 'conv261',
        'managerCode': 'host261',
        'gmMode': 'ai_gm',
        'behaviorPolicy': {'conversationResponseMode': 'gm_then_responder_legacy', 'gmTurnPipeline': 'layered_legacy'},
        'language': 'fr',
        'seed': 261,
    }))
    sid = created['sessionId']
    state = created['state']
    actor_id = state['actors']['humans'][0]['id']
    npc_id = state['actors']['npcs'][0]['id']
    active_before = state['scene']['activeActorId']

    spoken = _json(client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId': actor_id,
        'text': 'Je dis au témoin : « Bonsoir, je viens en paix. »',
        'expressionClass': 'roleplay_utterance',
        'addressedToActorId': npc_id,
    }))
    after = spoken['state']
    assert after['scene']['activeActorId'] == active_before
    assert after['lastResolution']['phase'] == 'utterance'

    beat = after['lastResolution']['conversationBeat']
    assert beat['trigger'] == 'message_submit'
    assert beat['autoTriggered'] is True
    assert beat['responsePolicy'] == 'spontaneous_mj_reply_after_message_submit'
    assert beat['responseRoute'] == 'gm_then_responder'
    assert beat['contentSignals']['quotedSpeech'] is True
    assert beat['contentSignals']['directAddress'] is True
    assert beat['gmText']
    assert beat['responderActorId'] == npc_id
    assert beat['responderText']

    spontaneous = after['lastResolution']['spontaneousReply']
    assert spontaneous['version'] == 'message_submit_reaction_v1'
    assert spontaneous['autoTriggered'] is True
    assert spontaneous['trigger'] == 'message_submit'
    assert spontaneous['route'] == 'gm_then_responder'
    assert spontaneous['gmResponded'] is True

    sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    assert sync['lastMessageSubmitReaction']['route'] == 'gm_then_responder'
    assert sync['conversationLoop']['autoReplyPolicy'] == 'message_submit_drives_mj_response'


def test_v261_social_question_message_submit_gets_mj_arbitration_without_fake_npc_answer():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v261 social arbitration reply',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': False,
        'joinCode': 'conv261social',
        'managerCode': 'host261social',
        'gmMode': 'ai_gm',
        'behaviorPolicy': {'conversationResponseMode': 'gm_then_responder_legacy', 'gmTurnPipeline': 'layered_legacy'},
        'language': 'fr',
        'seed': 263,
    }))
    sid = created['sessionId']
    actor_id = created['state']['actors']['humans'][0]['id']
    npc_id = created['state']['actors']['npcs'][0]['id']

    spoken = _json(client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId': actor_id,
        'text': 'Je dis au témoin : « Qui vous a demandé de mentir ? »',
        'expressionClass': 'roleplay_utterance',
        'addressedToActorId': npc_id,
    }))
    last = spoken['state']['lastResolution']
    assert last['phase'] == 'arbitration'
    assert last['spontaneousReply']['trigger'] == 'message_submit'
    assert last['spontaneousReply']['route'] == 'roll_gated_mj_arbitration'
    assert last['spontaneousReply']['gmResponded'] is True
    assert last['spontaneousReply']['responderText'] == ''
    assert last['spontaneousReply']['contentSignals']['hasQuestion'] is True



def test_v261_ai_player_intervention_records_message_submit_consequence_reply():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v261 ai intervention',
        'humanPlayers': 0,
        'aiPlayers': 1,
        'npcEnabled': False,
        'stagedLaunch': False,
        'joinCode': 'conv261ai',
        'managerCode': 'host261ai',
        'gmMode': 'all_ai_table',
        'behaviorPolicy': {'conversationResponseMode': 'gm_then_responder_legacy', 'gmTurnPipeline': 'layered_legacy'},
        'language': 'fr',
        'seed': 262,
    }))
    sid = created['sessionId']

    advanced = _json(client.post(f'/api/play/sessions/{sid}/advance-ai', json={'steps': 1}))
    state = advanced['state']
    last = state['lastResolution']
    assert last['phase'] == 'action'
    assert last['spontaneousReply']['sourceActorType'] == 'ai'
    assert last['spontaneousReply']['trigger'] == 'ai_message_submit'
    assert last['spontaneousReply']['route'] == 'event_consequence'
    assert last['spontaneousReply']['gmResponded'] is True
