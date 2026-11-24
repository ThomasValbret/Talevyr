from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v255_provider_budgets.db')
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


def test_launch_preparation_provider_calls_use_local_friendly_budgets_and_branch_npc_opening(monkeypatch):
    calls: list[dict] = []

    def fake_call_chat_provider(*, provider, model, system_prompt, user_prompt, temperature=0.4, base_url=None, api_key_env=None, timeout_seconds=None, max_tokens=None):
        calls.append({'provider': provider, 'model': model, 'user': user_prompt, 'timeout': timeout_seconds, 'maxTokens': max_tokens})
        if 'Provider validation probe' in user_prompt:
            return {'text': 'OK validation locale', 'provider': provider, 'model': model}
        if 'enrich_or_replace_scenario_plan_for_launch_preparation' in user_prompt:
            return {'text': json.dumps({
                'title': 'Noyautage orbital',
                'summary': 'La table découvre que la navette et le gouvernement local sont liés par un mensonge logistique.',
                'tone': 'tension politique lisible',
                'openingPressure': 'La navette doit décoller alors que les ordres changent trois fois.',
                'fronts': [{'name': 'Cellule gouvernementale', 'pressure': 'elle détourne la chaîne de commandement'}],
                'beats': [{'label': 'Réservoirs scellés', 'purpose': 'forcer un arbitrage public'}],
                'npcHooks': ['La mécanicienne auxiliaire connaît le vrai niveau des réservoirs.'],
                'memorySeeds': ['Le gouvernement local est noyauté.'],
            }), 'provider': provider, 'model': model}
        if 'refine_npc_and_cast_for_launch_preparation' in user_prompt:
            return {'text': json.dumps({
                'npcUpdates': [{'name': 'Mira', 'role': 'mécanicienne auxiliaire', 'voice': 'nerveuse mais précise', 'hook': 'elle a vu les jauges réelles', 'agenda': 'éviter le décollage mensonger', 'secret': 'elle a copié les logs carburant'}],
                'castNotes': ['Les PNJ portent la pression logistique avant le premier jet.'],
                'memorySeeds': ['Mira connaît les logs carburant.'],
            }), 'provider': provider, 'model': model}
        if 'write_opening_frame_for_launch_preparation' in user_prompt:
            return {'text': json.dumps({
                'title': 'Réservoirs sous scellés',
                'text': 'La navette vibre déjà, mais les jauges ne racontent pas la même histoire que les ordres officiels. Dans la baie, Mira garde une main sur sa tablette et l’autre près du verrou manuel. Le compte à rebours existe, mais personne ne sait encore qui le contrôle vraiment.',
                'openingPressure': 'Le compte à rebours avance pendant que les ordres divergent.',
                'firstChoices': ['forcer l’accès aux jauges', 'interroger Mira', 'appeler le canal public'],
                'memorySeeds': ['La première scène commence dans la baie de lancement.'],
            }), 'provider': provider, 'model': model}
        return {'text': 'OK', 'provider': provider, 'model': model}

    monkeypatch.setattr(providers, 'call_chat_provider', fake_call_chat_provider)
    monkeypatch.setattr(engine, 'call_chat_provider', fake_call_chat_provider)

    client = TestClient(app)
    validation = _json(client.post('/api/play/provider/validate', json={
        'provider': 'ollama',
        'model': 'local-12b-q8',
        'baseUrl': 'http://127.0.0.1:11434',
        'worldSeed': 'v255',
    }))
    assert validation['budget']['timeoutSeconds'] >= 90

    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'v255 provider budgets',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'stagedLaunch': True,
        'provider': 'ollama',
        'model': 'local-12b-q8',
        'baseUrl': 'http://127.0.0.1:11434',
        'providerValidationToken': validation['token'],
        'language': 'fr',
        'seed': 255,
        'managerCode': 'MJ255',
        'joinCode': 'BUD255',
        'asyncPreparationSpeed': 'visible',
        'embeddingPlan': {'enabled': False, 'retrievalMode': 'poor_grep', 'topK': 4, 'chunkSize': 420},
    }))
    session_id = created['sessionId']
    completed = _json(client.post(f'/api/play/sessions/{session_id}/preparation/tick', json={'forceComplete': True}))
    assert completed['asyncPreparation']['status'] == 'done'

    session = _json(client.get(f'/api/play/sessions/{session_id}', headers={'X-Table-Capability': created['operatorCapability']['token']}))
    state = session['state']
    assert state['preparedScenario']['scenarioGenerationPlan']['providerBinding']['status'] == 'provider_enriched'
    assert state['preparedScenario']['providerNpcCast']['npcUpdates']
    assert state['openingSceneFrame']['providerBinding']['status'] == 'provider_enriched'
    assert 'Réservoirs sous scellés' in state['openingSceneFrame']['title']

    by_task = {}
    for call in calls:
        user = call['user']
        if 'enrich_or_replace_scenario_plan_for_launch_preparation' in user:
            by_task['scenario_plan'] = call
        elif 'refine_npc_and_cast_for_launch_preparation' in user:
            by_task['npc_and_cast'] = call
        elif 'write_opening_frame_for_launch_preparation' in user:
            by_task['opening_frame'] = call
    assert by_task['scenario_plan']['timeout'] >= 180
    assert by_task['npc_and_cast']['timeout'] >= 150
    assert by_task['opening_frame']['timeout'] >= 150
    assert by_task['scenario_plan']['maxTokens'] >= 1000

    branching = completed['lobby']['launchCorridor']['preparationBranching']
    budgets = {row['taskId']: row.get('callBudget') or {} for row in branching['taskConnectors']}
    assert budgets['scenario_plan']['timeoutSeconds'] >= 180
    assert budgets['npc_and_cast']['timeoutSeconds'] >= 150
    assert budgets['opening_frame']['timeoutSeconds'] >= 150


def test_static_surfaces_budget_and_provider_task_recovery_language():
    engine_text = (ROOT / 'branch_demo' / 'engine.py').read_text(encoding='utf-8')
    providers_text = (ROOT / 'branch_demo' / 'providers.py').read_text(encoding='utf-8')
    js_text = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert '_provider_call_budget' in engine_text
    assert '_apply_provider_npc_cast_branch' in engine_text
    assert '_apply_provider_opening_frame_branch' in engine_text
    assert 'timeout_seconds' in providers_text
    assert 'Brancher et relancer les tâches provider' in js_text
    assert 'Budget du dernier appel' in js_text
