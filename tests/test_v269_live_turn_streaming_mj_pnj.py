from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v269_live_turn_streaming.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
import branch_demo.providers as providers


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_v269_live_turn_streaming_makes_mj_and_pnj_audible(monkeypatch):
    def fake_sync_provider(**kwargs):
        return {'text': 'Réponse sync de secours.', 'provider': kwargs.get('provider'), 'model': kwargs.get('model')}

    def fake_stream_provider(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        if 'one short in-character response' in prompt:
            text = '« Je vous entends. Mais si vous voulez ma confiance, donnez-moi une preuve maintenant. »'
        else:
            text = 'Le MJ laisse la phrase résonner dans la pièce. Un silence se tend, puis le témoin se crispe comme si la question touchait juste. Que montrez-vous pour l’obliger à parler ?'
        yield {'type': 'start', 'provider': kwargs.get('provider'), 'model': kwargs.get('model')}
        cut = max(1, len(text) // 2)
        yield {'type': 'token', 'text': text[:cut]}
        yield {'type': 'token', 'text': text[cut:]}
        yield {'type': 'done'}

    monkeypatch.setattr(providers, 'call_chat_provider', fake_sync_provider)
    monkeypatch.setattr(engine, 'call_chat_provider', fake_sync_provider)
    monkeypatch.setattr(providers, 'call_chat_provider_stream', fake_stream_provider)
    monkeypatch.setattr(engine, 'call_chat_provider_stream', fake_stream_provider)

    client = TestClient(app)
    validation = _json(client.post('/api/play/provider/validate', json={
        'provider': 'ollama',
        'model': 'local-live-stream-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'worldSeed': 'v269',
    }))
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v269 live stream table voice',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': False,
        'joinCode': 'turn269',
        'managerCode': 'host269',
        'gmMode': 'ai_gm',
        'behaviorPolicy': {'conversationResponseMode': 'gm_then_responder_legacy', 'gmTurnPipeline': 'layered_legacy'},
        'language': 'fr',
        'seed': 269,
        'provider': 'ollama',
        'model': 'local-live-stream-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'providerValidationToken': validation['token'],
        'turnProviderStreamingMode': 'enabled',
        'asyncPreparationSpeed': 'test',
    }))
    sid = created['sessionId']
    actor_id = created['state']['actors']['humans'][0]['id']
    npc_id = created['state']['actors']['npcs'][0]['id']

    spoken = _json(client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId': actor_id,
        'text': 'Je dis au témoin : « Votre peur se voit, mais je reste calme. »',
        'expressionClass': 'roleplay_utterance',
        'addressedToActorId': npc_id,
    }))
    turn_stream = spoken['state']['turnStream']
    assert turn_stream['version'] == 'live_turn_provider_stream_v1'
    events = turn_stream['events']
    assert any(row.get('kind') == 'turn_stream_start' for row in events)
    assert any(row.get('kind') == 'turn_token' and row.get('role') == 'gm_presenter' for row in events)
    assert any(row.get('kind') == 'turn_token' and row.get('role') == 'npc_director' for row in events)
    assert any(row.get('kind') == 'turn_stream_done' for row in events)

    sync = _json(client.get(f'/api/play/sessions/{sid}/sync'))
    assert sync['turnStream']['version'] == 'live_turn_provider_stream_v1'
    assert sync['turnStreaming']['enabled'] is True
    narrative = sync['tableNarrative']['feed']
    assert any(row.get('kind') == 'gm_reply' and 'Le MJ laisse la phrase' in row.get('text', '') for row in narrative)
    assert any(row.get('kind') == 'responder_reply' and 'Je vous entends' in row.get('text', '') for row in narrative)


def test_v269_static_live_stream_surfaces_exist():
    engine_text = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    router_text = (ROOT / 'branch_demo' / 'router.py').read_text(encoding='utf-8')
    table_html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    assert 'live_turn_provider_stream_v1' in engine_text
    assert '/turn/stream' in router_text
    assert 'table-live-turn-stream' in table_html
    assert 'startTurnStream' in table_js
    assert 'EventSource' in table_js
