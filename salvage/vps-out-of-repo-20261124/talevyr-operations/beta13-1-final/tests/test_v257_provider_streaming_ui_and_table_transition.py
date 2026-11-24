from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v257_provider_streaming_ui.db')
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


def test_streaming_mode_is_exposed_in_lobby_corridor_and_table_handoff(monkeypatch):
    def fake_sync_provider(*, provider, model, system_prompt, user_prompt, temperature=0.4, base_url=None, api_key_env=None, timeout_seconds=None, max_tokens=None):
        if 'Provider validation probe' in user_prompt:
            return {'text': 'OK validation streaming ui', 'provider': provider, 'model': model}
        return {'text': 'OK sync fallback', 'provider': provider, 'model': model}

    def fake_stream_provider(**kwargs):
        user_prompt = kwargs.get('user_prompt') or ''
        if 'enrich_or_replace_scenario_plan_for_launch_preparation' in user_prompt:
            payload = {
                'title': 'Passerelle vivante',
                'summary': 'La salle voit la préparation s’écouler avant la table.',
                'tone': 'lisible et jouable',
                'openingPressure': 'La passerelle ouvre avec une anomalie claire.',
                'fronts': [{'name': 'Autorité portuaire', 'pressure': 'elle retarde le passage'}],
                'beats': [{'label': 'Sas de transition', 'purpose': 'faire basculer vers la table'}],
                'npcHooks': ['Le guide du sas connaît le raccourci.'],
                'memorySeeds': ['La transition vers la table garde trace du flux.'],
            }
        elif 'refine_npc_and_cast_for_launch_preparation' in user_prompt:
            payload = {
                'npcUpdates': [{'name': 'Senn', 'role': 'guide du sas', 'voice': 'calme', 'hook': 'il observe le flux'}],
                'castNotes': ['Le casting reçoit un guide de transition.'],
                'memorySeeds': ['Senn attend près du sas.'],
            }
        else:
            payload = {
                'title': 'Sas ouvert',
                'text': 'La table reçoit enfin l’ouverture : une passerelle vibre, les portes se déverrouillent et le premier choix est public. Les joueurs disposent d’une scène claire, issue de la préparation provider, et peuvent agir sans cockpit.',
                'openingPressure': 'Les portes se referment bientôt.',
                'firstChoices': ['passer le sas', 'interroger Senn', 'bloquer la fermeture'],
                'memorySeeds': ['Le sas ouvert marque le passage vers la table.'],
            }
        text = json.dumps(payload, ensure_ascii=False)
        yield {'type': 'start', 'provider': kwargs.get('provider'), 'model': kwargs.get('model')}
        yield {'type': 'token', 'text': text}
        yield {'type': 'done'}

    monkeypatch.setattr(providers, 'call_chat_provider', fake_sync_provider)
    monkeypatch.setattr(engine, 'call_chat_provider', fake_sync_provider)
    monkeypatch.setattr(providers, 'call_chat_provider_stream', fake_stream_provider)
    monkeypatch.setattr(engine, 'call_chat_provider_stream', fake_stream_provider)

    client = TestClient(app)
    validation = _json(client.post('/api/play/provider/validate', json={
        'provider': 'ollama',
        'model': 'local-stream-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'worldSeed': 'v257',
    }))
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v257 streaming exposure',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'stagedLaunch': True,
        'provider': 'ollama',
        'model': 'local-stream-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'providerValidationToken': validation['token'],
        'language': 'fr',
        'seed': 257,
        'managerCode': 'MJ257',
        'joinCode': 'STR257',
        'asyncPreparationSpeed': 'visible',
        'providerStreamingMode': 'enabled',
    }))
    session_id = created['sessionId']
    completed = _json(client.post(f'/api/play/sessions/{session_id}/preparation/tick', json={'forceComplete': True}))
    assert completed['asyncPreparation']['status'] == 'done'

    lobby_bundle = _json(client.get(f'/api/play/sessions/{session_id}/lobby'))
    corridor = lobby_bundle['lobby']['launchCorridor']
    streaming = corridor['providerStreaming']
    assert streaming['version'] == 'provider_streaming_launch_summary_v1'
    assert streaming['mode'] == 'enabled'
    assert streaming['enabledTaskCount'] == 3
    assert streaming['transitionTarget'] == 'player_portal'
    assert streaming['seq'] >= 1

    advanced = _json(client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={'managerCode': 'MJ257', 'phase': 'in_play'}))
    assert advanced['lobby']['phase'] == 'in_play'
    assert advanced['lobby']['launchCorridor']['providerStreaming']['mode'] == 'enabled'


def test_static_streaming_control_and_table_transition_surfaces_exist():
    html_text = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    table_html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    engine_text = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')

    assert 'provider-streaming-mode' in html_text
    assert 'providerStreamingMode' in play_js
    assert 'play_table_launch_transition' in play_js
    assert 'table-launch-transition' in table_html
    assert 'renderLaunchTransitionBanner' in table_js
    assert '_provider_streaming_launch_summary' in engine_text
