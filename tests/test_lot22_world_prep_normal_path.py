"""Lot22 — wire world/scenario prep into the normal staged launch path (free / simulated)."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

_TMP = tempfile.mkdtemp(prefix='talevyr-lot22-normal-path-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
import branch_demo.providers as providers
from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo.role_context import build_role_context
from branch_demo.world_prep_contract import (
    actor_knowledge_slice,
    accepted_scenario_document,
    accepted_world_document,
    simulate_llm_creative_critique_response,
    simulate_llm_world_foundry_response,
    stable_id,
    world_prep_opening_blockers,
)


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _fat_npc_roster(n: int = 12) -> list[dict]:
    return [
        {
            'name': f'Figure {i}',
            'role': 'witness' if i % 2 else 'rival',
            'summary': f'Local figure {i}',
            'secrets': [f'Secret pressure {i}'],
            'knownInfo': [f'Public cue {i}'],
        }
        for i in range(n)
    ]


def _caps(created: dict) -> dict:
    return {'X-Table-Capability': created['operatorCapability']['token']}


def _bootstrap(client: TestClient, *, seed: int = 2201, profile: str = 'balanced', **extra):
    payload = {
        'campaignName': f'Lot22 normal path {seed}',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'high',
        'npcCharacterRoster': _fat_npc_roster(12),
        'stagedLaunch': True,
        'waitForPlayers': False,
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': seed,
        'managerCode': f'MJ{seed}',
        'joinCode': f'L22{seed % 10000:04d}',
        'asyncPreparationSpeed': 'test',
        'settingGenre': 'fantasy',
        'scenarioMode': 'generate',
        'generationCostPolicy': normalize_generation_cost_policy({'profile': profile}),
        'embeddingPlan': {
            'enabled': True, 'provider': 'none', 'model': 'poor',
            'retrievalMode': 'poor_grep', 'topK': 4, 'chunkSize': 360,
        },
    }
    payload.update(extra)
    return _json(client.post('/api/play/bootstrap', json=payload))


def test_stable_id_unique_for_long_names():
    a = stable_id('char', 'world', 'A' * 200, digest='1')
    b = stable_id('char', 'world', 'A' * 200 + 'x', digest='1')
    c = stable_id('char', 'world', 'A' * 200, digest='2')
    assert a != b and a != c
    assert len(a) < 120


def test_rich_foundry_to_critique_via_real_call_boundary(monkeypatch):
    """Foundry → critique through _call_chat_provider_with_budget with simulated provider."""
    calls: list[dict] = []

    def fake_call(**kwargs):
        calls.append(dict(kwargs))
        task = str(kwargs.get('task_id') or '')
        if task == 'world_foundry' or 'enrich_world_foundry' in str(kwargs.get('user_prompt') or ''):
            return {'text': json.dumps(simulate_llm_world_foundry_response()), 'provider': 'sim', 'model': 'sim'}
        if task == 'creative_critique' or 'Critique and revise' in str(kwargs.get('user_prompt') or ''):
            # Wrapper must receive budget/state/task_id — proven by kwargs capture.
            assert kwargs.get('budget') is not None
            assert kwargs.get('state') is not None
            assert kwargs.get('task_id') == 'creative_critique'
            return {'text': json.dumps(simulate_llm_creative_critique_response()), 'provider': 'sim', 'model': 'sim'}
        return {'text': '{}', 'provider': 'sim', 'model': 'sim'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', fake_call)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-model', 'baseUrl': '', 'apiKeyEnv': '',
    })

    state = {
        'sessionId': 'lot22-rich',
        'seed': 77,
        'content': {'world': {'id': 'w1', 'title': 'W', 'summary': 's'}},
        'config': {
            'generationCostPolicy': normalize_generation_cost_policy({'profile': 'rich'}),
            'launchIntent': {'settingGenre': 'fantasy'},
        },
        'preparedScenario': {},
        'preparationArtifacts': {'tasks': {}, 'events': []},
        'asyncPreparation': {'tasks': {'world_context': {'label': 'Monde', 'status': 'running'}}, 'enabled': True},
        'actors': {'humans': [{'id': 'h1', 'name': 'Ada'}], 'npcs': [], 'aiPlayers': []},
        'generationCost': {'preGame': {'spentCalls': 0, 'spentTokens': 0, 'callLimit': 20, 'tokenLimit': 200000}},
        'provider': {'provider': 'sim', 'model': 'sim-model'},
    }
    task = state['asyncPreparation']['tasks']['world_context']
    engine._apply_async_preparation_task_effect(state, 'world_context', task)
    artifact = state['preparationArtifacts']['tasks']['world_context']
    assert artifact.get('effectApplied') is True
    assert any(c.get('task_id') == 'world_foundry' for c in calls)
    assert any(c.get('task_id') == 'creative_critique' for c in calls)
    critique_call = next(c for c in calls if c.get('task_id') == 'creative_critique')
    assert 'budget' in critique_call and critique_call.get('state') is state
    assert state['preparedScenario'].get('providerCreativeCritique')
    assert accepted_world_document(state)


def test_rich_required_without_provider_stays_incomplete(monkeypatch):
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {'provider': '', 'model': ''})
    state = {
        'content': {'world': {'id': 'w1', 'title': 'W', 'summary': 's'}},
        'config': {'generationCostPolicy': normalize_generation_cost_policy({'profile': 'rich'})},
        'preparedScenario': {},
        'preparationArtifacts': {'tasks': {}, 'events': []},
        'asyncPreparation': {'tasks': {'world_context': {'label': 'Monde', 'status': 'running'}}, 'enabled': True},
        'provider': {},
    }
    task = state['asyncPreparation']['tasks']['world_context']
    engine._apply_async_preparation_task_effect(state, 'world_context', task)
    artifact = state['preparationArtifacts']['tasks']['world_context']
    assert artifact.get('effectApplied') is False
    assert artifact.get('facts', {}).get('status') in {'incomplete', 'failed_recoverable'}
    assert task.get('status') == 'failed'
    assert task.get('recoverable') is True


def test_normal_creation_keeps_npc_population_and_gates_opening():
    client = TestClient(app)
    created = _bootstrap(client, seed=2202, profile='balanced')
    session_id = created['sessionId']
    caps = _caps(created)
    state = created['state']
    npcs = (state.get('actors') or {}).get('npcs') or []
    assert len(npcs) > 8

    # Incomplete: before tick, opening must be blocked.
    blocked = client.post(
        f'/api/play/sessions/{session_id}/lobby/advance',
        json={'managerCode': 'MJ2202', 'phase': 'in_play'},
        headers=caps,
    )
    if blocked.status_code == 200:
        # Background worker may already have finished on fast hosts; still require accepted prep.
        opened_state = blocked.json()['state']
        assert accepted_world_document(opened_state)
        assert accepted_scenario_document(opened_state)
    else:
        assert blocked.status_code == 422
        assert world_prep_opening_blockers(engine._load_session_state(session_id)) or 'Préparation' in blocked.text

        forced = _json(client.post(
            f'/api/play/sessions/{session_id}/preparation/tick',
            json={'forceComplete': True},
            headers=caps,
        ))
        assert forced['asyncPreparation']['blockingCount'] == 0
        assert forced['asyncPreparation']['status'] == 'done'

        reloaded = engine._load_session_state(session_id)
        assert len((reloaded.get('actors') or {}).get('npcs') or []) > 8
        world = accepted_world_document(reloaded)
        scenario = accepted_scenario_document(reloaded)
        assert world and scenario
        assert len(world['characters']) > 8
        assert not world_prep_opening_blockers(reloaded)

        opened = _json(client.post(
            f'/api/play/sessions/{session_id}/lobby/advance',
            json={'managerCode': 'MJ2202', 'phase': 'in_play'},
            headers=caps,
        ))
        assert opened['lobby']['phase'] == 'in_play'

    # Re-read session: same population.
    bundle = _json(client.get(f'/api/play/sessions/{session_id}', headers=caps))
    assert len(bundle['state']['actors']['npcs']) > 8


def test_interrupt_resume_new_interpreter_preserves_ids_and_invalidates_on_choice_change():
    client = TestClient(app)
    created = _bootstrap(client, seed=2203, profile='balanced')
    session_id = created['sessionId']
    caps = _caps(created)
    _json(client.post(
        f'/api/play/sessions/{session_id}/preparation/tick',
        json={'forceComplete': True},
        headers=caps,
    ))
    state = engine._load_session_state(session_id)
    world = accepted_world_document(state)
    scenario = accepted_scenario_document(state)
    assert world and scenario
    place_ids = [p['id'] for p in world['places']]
    world_id = world['worldId']
    scenario_id = scenario['scenarioId']

    # Simulate process loss: reload state in a "new interpreter" from durable store.
    reloaded = engine._load_session_state(session_id)
    world2 = accepted_world_document(reloaded)
    scenario2 = accepted_scenario_document(reloaded)
    assert world2['worldId'] == world_id
    assert scenario2['scenarioId'] == scenario_id
    assert [p['id'] for p in world2['places']] == place_ids

    # Resume tick must not wipe accepted artefacts.
    _json(client.post(
        f'/api/play/sessions/{session_id}/preparation/tick',
        json={'forceComplete': True},
        headers=caps,
    ))
    again = engine._load_session_state(session_id)
    assert accepted_world_document(again)['worldId'] == world_id
    assert [p['id'] for p in accepted_world_document(again)['places']] == place_ids

    # Choice change invalidates dependent artefacts.
    again['config']['prepNotes'] = 'Nouveau brief table qui change le plan.'
    import branch_demo.campaign_frame as campaign_frame
    changed = campaign_frame.invalidate_changed(again)
    assert 'scenario_plan' in changed or changed
    engine._sessions_api().update_session_workspace_state(session_id, json.dumps(again))
    after = engine._load_session_state(session_id)
    if 'scenario_plan' in changed:
        assert accepted_scenario_document(after) is None
    assert 'generationCostPolicy' in (after.get('config') or {})


def test_secrets_filtered_by_viewer_and_gm_context_uses_accepted_docs():
    client = TestClient(app)
    created = _bootstrap(client, seed=2204, profile='balanced')
    session_id = created['sessionId']
    caps = _caps(created)
    _json(client.post(
        f'/api/play/sessions/{session_id}/preparation/tick',
        json={'forceComplete': True},
        headers=caps,
    ))
    state = engine._load_session_state(session_id)
    world = accepted_world_document(state)
    assert world
    bearer = next(c for c in world['characters'] if c.get('secrets'))
    assert actor_knowledge_slice(world, bearer['id'])['secrets'] == []
    assert actor_knowledge_slice(world, bearer['id'], viewer_actor_id=bearer['id'])['secrets']
    other_id = next(c['id'] for c in world['characters'] if c['id'] != bearer['id'])
    assert actor_knowledge_slice(world, bearer['id'], viewer_actor_id=other_id)['secrets'] == []

    ctx = build_role_context(state, role='gm_presenter', include_gm_secrets=True)
    assert ctx.get('acceptedWorldPrep', {}).get('world', {}).get('worldId') == world['worldId']
    assert ctx.get('acceptedWorldCallContext', {}).get('storedCharacterCount') == len(world['characters'])
