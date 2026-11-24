from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v256_provider_streaming.db')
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


def test_provider_streaming_events_are_recorded_when_explicitly_enabled(monkeypatch):
    def fake_sync_provider(*, provider, model, system_prompt, user_prompt, temperature=0.4, base_url=None, api_key_env=None, timeout_seconds=None, max_tokens=None):
        if 'Provider validation probe' in user_prompt:
            return {'text': 'OK validation streaming', 'provider': provider, 'model': model}
        return {'text': 'OK sync fallback', 'provider': provider, 'model': model}

    def fake_stream_provider(**kwargs):
        user_prompt = kwargs.get('user_prompt') or ''
        if 'enrich_or_replace_scenario_plan_for_launch_preparation' in user_prompt:
            payload = {
                'title': 'Flux orbital',
                'summary': 'Le streaming prépare une crise de lancement lisible pour la table.',
                'tone': 'urgence claire',
                'openingPressure': 'La procédure officielle et les jauges divergent.',
                'fronts': [{'name': 'Bureau orbital', 'pressure': 'il brouille les ordres'}],
                'beats': [{'label': 'Compte à rebours', 'purpose': 'forcer un choix avant décollage'}],
                'npcHooks': ['Un PNJ sait que les réservoirs mentent.'],
                'memorySeeds': ['La télémétrie officielle est suspecte.'],
            }
        elif 'refine_npc_and_cast_for_launch_preparation' in user_prompt:
            payload = {
                'npcUpdates': [{'name': 'Mira', 'role': 'technicienne flux', 'voice': 'hachée', 'hook': 'elle voit le flux provider en direct'}],
                'castNotes': ['Le casting reçoit des accroches streamées.'],
                'memorySeeds': ['Mira surveille le canal technique.'],
            }
        else:
            payload = {
                'title': 'Ouverture streamée',
                'text': 'Le hangar attend, saturé de voyants et de fragments de voix. Les joueurs voient que quelque chose se prépare sous le capot avant même que la scène ne soit ouverte. Le MJ peut lancer quand le flux est stabilisé.',
                'openingPressure': 'Les voyants imposent un choix immédiat.',
                'firstChoices': ['interroger Mira', 'ouvrir les jauges', 'couper le compte à rebours'],
                'memorySeeds': ['Le hangar est saturé de signaux contradictoires.'],
            }
        text = json.dumps(payload, ensure_ascii=False)
        yield {'type': 'start', 'provider': kwargs.get('provider'), 'model': kwargs.get('model')}
        midpoint = max(1, len(text) // 2)
        yield {'type': 'token', 'text': text[:midpoint]}
        yield {'type': 'token', 'text': text[midpoint:]}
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
        'worldSeed': 'v256',
    }))
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v256 provider streaming',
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
        'seed': 256,
        'managerCode': 'MJ256',
        'joinCode': 'STR256',
        'asyncPreparationSpeed': 'visible',
        'providerStreamingMode': 'enabled',
    }))
    session_id = created['sessionId']
    completed = _json(client.post(f'/api/play/sessions/{session_id}/preparation/tick', json={'forceComplete': True}))
    assert completed['asyncPreparation']['status'] == 'done'
    stream = completed['asyncPreparation']['stream']
    assert stream['version'] == 'preparation_provider_stream_v1'
    events = stream['events']
    assert any(row.get('kind') == 'provider_stream_start' for row in events)
    assert any(row.get('kind') == 'provider_token' for row in events)
    assert any(row.get('kind') == 'provider_stream_done' for row in events)
    assert any(row.get('taskId') == 'scenario_plan' and row.get('kind') == 'provider_token' for row in events)

    bundle = _json(client.get(f'/api/play/sessions/{session_id}/lobby'))
    async_summary = bundle['lobby']['launchCorridor']['asyncPreparation']
    assert async_summary['stream']['seq'] >= 1
    assert async_summary['branching']['taskConnectors'][2]['streaming']['enabled'] is True


def test_static_streaming_contract_surfaces_exist():
    providers_text = (ROOT / 'branch_demo' / 'providers.py').read_text(encoding='utf-8')
    engine_text = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    router_text = (ROOT / 'branch_demo' / 'router.py').read_text(encoding='utf-8')
    html_text = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    js_text = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'def call_chat_provider_stream' in providers_text
    assert 'preparation_provider_stream_v1' in engine_text
    assert '/preparation/stream' in router_text
    assert 'launch-room-provider-stream' in html_text
    assert 'EventSource' in js_text
