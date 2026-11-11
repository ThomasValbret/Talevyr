from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v254_provider_recovery.db')
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ['DB_PATH'] = str(TEST_DB)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
import branch_demo.providers as providers
from branch_demo.providers import ProviderCallError

PLAY_JS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.js'
ENGINE = ROOT / 'branch_demo' / 'engine.py'
ROUTER = ROOT / 'branch_demo' / 'router.py'
HTML = ROOT / 'branch_demo_static' / 'play.html'


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def test_scenario_plan_provider_failure_blocks_then_recovery_provider_retries(monkeypatch):
    def fake_call_chat_provider(*, provider, model, system_prompt, user_prompt, temperature=0.4, base_url=None, api_key_env=None):
        if 'Probe de récupération' in user_prompt or 'Provider validation probe' in user_prompt:
            return {'text': 'OK récupération', 'provider': provider, 'model': model}
        if 'enrich_or_replace_scenario_plan_for_launch_preparation' in user_prompt:
            if model == 'bad-scenario-model':
                raise ProviderCallError('model tangled during scenario planning')
            return {
                'text': json.dumps({
                    'title': 'Le Convoi des Ombres',
                    'summary': 'Une table doit choisir entre sauver le convoi ou révéler la faction infiltrée.',
                    'tone': 'tendu mais jouable',
                    'openingPressure': 'Les balises du relais clignotent au moment où les auxiliaires disparaissent.',
                    'fronts': [{'name': 'Gouvernement noyauté', 'pressure': 'il détourne les ordres de mission'}],
                    'beats': [{'label': 'Relais muet', 'purpose': 'forcer un choix public de priorité'}],
                    'npcHooks': ['Un officier ment mal sur les ordres reçus.'],
                    'memorySeeds': ['Le gouvernement local est possiblement noyauté.'],
                }),
                'provider': provider,
                'model': model,
            }
        if 'write_opening_frame_for_launch_preparation' in user_prompt:
            return {
                'text': json.dumps({
                    'title': 'Relais sous brouillage',
                    'text': 'Le relais grésille au-dessus de la table comme une lampe malade. Les auxiliaires ont disparu sans ordre officiel et le convoi approche déjà du sas. Chacun comprend qu’attendre reviendrait à laisser quelqu’un d’autre écrire la vérité.',
                    'openingPressure': 'Le convoi arrive tandis que les ordres se contredisent.',
                    'firstChoices': ['interroger l’officier', 'sécuriser le sas', 'ouvrir le canal public'],
                    'memorySeeds': ['Le relais est brouillé dès l’ouverture.'],
                }),
                'provider': provider,
                'model': model,
            }
        if 'refine_npc_and_cast_for_launch_preparation' in user_prompt:
            return {
                'text': json.dumps({
                    'npcUpdates': [],
                    'castNotes': ['Aucun PNJ actif dans ce profil de test.'],
                    'memorySeeds': ['La distribution PNJ est volontairement minimale.'],
                }),
                'provider': provider,
                'model': model,
            }
        return {'text': 'OK', 'provider': provider, 'model': model}

    monkeypatch.setattr(providers, 'call_chat_provider', fake_call_chat_provider)
    monkeypatch.setattr(engine, 'call_chat_provider', fake_call_chat_provider)

    client = TestClient(app)
    validation = _json(client.post('/api/play/provider/validate', json={
        'provider': 'ollama',
        'model': 'bad-scenario-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'apiKeyEnv': '',
        'worldSeed': 'v254',
    }))
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v254 provider recovery',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': False,
        'npcDensity': 'low',
        'stagedLaunch': True,
        'provider': 'ollama',
        'model': 'bad-scenario-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'providerValidationToken': validation['token'],
        'language': 'fr',
        'seed': 254,
        'managerCode': 'MJ254',
        'joinCode': 'REC254',
        'asyncPreparationSpeed': 'test',
        'embeddingPlan': {'enabled': False, 'retrievalMode': 'poor_grep', 'topK': 4, 'chunkSize': 420},
    }))
    session_id = created['sessionId']

    failed = _json(client.post(f'/api/play/sessions/{session_id}/preparation/tick', json={'forceComplete': True}))
    prep = failed['asyncPreparation']
    assert prep['status'] == 'blocked_recoverable'
    assert prep['failedCount'] >= 1
    assert 'Plan de scénario compilé' in prep['failedLabels']
    recovery = failed['lobby']['launchCorridor']['providerRecovery']
    assert recovery['status'] == 'blocked_recoverable'
    assert recovery['failedTaskId'] == 'scenario_plan'
    assert 'model tangled' in recovery['lastReason']

    opened = client.post(f'/api/play/sessions/{session_id}/lobby/advance', json={'managerCode': 'MJ254', 'phase': 'in_play'})
    assert opened.status_code == 422
    assert 'Préparation asynchrone encore en cours' in opened.text

    recovered = _json(client.post(f'/api/play/sessions/{session_id}/provider/recover', json={
        'managerCode': 'MJ254',
        'provider': 'ollama',
        'model': 'good-scenario-model',
        'baseUrl': 'http://127.0.0.1:11434',
        'apiKeyEnv': '',
        'temperature': 0.2,
    }))
    assert recovered['ok'] is True
    assert recovered['lobby']['launchCorridor']['providerRecovery']['status'] == 'recovered'

    completed = _json(client.post(f'/api/play/sessions/{session_id}/preparation/tick', json={'forceComplete': True}))
    assert completed['asyncPreparation']['status'] == 'done'
    session = _json(client.get(f'/api/play/sessions/{session_id}', headers={'X-Table-Capability': created['operatorCapability']['token']}))
    provider_plan = session['state']['preparedScenario']['providerScenarioPlan']
    assert provider_plan['title'] == 'Le Convoi des Ombres'
    assert session['state']['preparedScenario']['scenarioGenerationPlan']['providerBinding']['status'] == 'provider_enriched'


def test_frontend_surfaces_provider_recovery_not_silent_fallback():
    engine_text = ENGINE.read_text(encoding='utf-8')
    router_text = ROUTER.read_text(encoding='utf-8')
    js = PLAY_JS.read_text(encoding='utf-8')
    html = HTML.read_text(encoding='utf-8')
    assert '_apply_provider_scenario_plan_branch' in engine_text
    assert 'failed_recoverable' in engine_text
    assert 'recover_provider_and_retry_preparation' in engine_text
    assert '/provider/recover' in router_text
    assert 'renderLaunchRoomProviderRecovery' in js
    assert 'Brancher et relancer les tâches provider' in js
    assert 'launch-room-provider-recovery' in html
