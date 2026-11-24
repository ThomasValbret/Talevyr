"""Run independently: the legacy test suite selects its DB at import time."""
import json
import os
from pathlib import Path

import pytest

TEST_DB = Path('/tmp/talevyr_launch_integration.db')
os.environ['DB_PATH'] = str(TEST_DB)

from db.database import init_db
from branch_demo import engine
from branch_demo.router import PlayBootstrapRequest


@pytest.fixture()
def session(monkeypatch):
    TEST_DB.unlink(missing_ok=True)
    init_db()
    monkeypatch.setattr(engine, 'call_chat_provider', lambda **kwargs: {'text': 'Une salle silencieuse attend les joueurs.', 'provider': 'test', 'model': 'test'})
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)
    monkeypatch.setattr(engine, '_tick_async_preparation_state', lambda *args, **kwargs: False)
    request = PlayBootstrapRequest(
        campaignName='Lot 2 · test', language='fr', humanPlayers=1, aiPlayers=0,
        stagedLaunch=False, launchPreparationMode='complete', waitForPlayers=False,
        characterProvisionMode='pregenerated_imposed', characterAuthorshipMode='ai_assisted_partial',
        preGameAcceptedMinutes=2880, managerCode='lot2-test-manager', seed=771,
    )
    created = engine.create_game_session(request.model_dump())
    yield created
    TEST_DB.unlink(missing_ok=True)


def test_policy_characters_and_long_wait_are_persisted_and_projected(session):
    state = engine._load_session_state(session['sessionId'])
    assert state['config']['launchPreparationMode'] == 'complete'
    assert state['config']['waitForPlayers'] is False
    assert state['config']['stagedLaunch'] is True  # no bootstrap bypass
    assert state['config']['characterProvisionMode'] == 'pregenerated_imposed'
    assert state['config']['characterAuthorshipMode'] == 'ai_assisted_partial'
    assert engine._turn_computation_policy(state)['preGameGeneration']['acceptedMinutes'] == 2880
    public = engine.get_lobby_state(session['sessionId'], public=True)
    workflow = public['lobby']['launchCorridor']['workflow']
    assert workflow['mode'] == 'complete' and len(workflow['stages']) == 6
    assert 'lot2-test-manager' not in json.dumps(public)
    assert 'preparedScenario' not in json.dumps(workflow)


def test_server_refuses_incomplete_then_opens_ready_scene(session):
    sid = session['sessionId']
    with pytest.raises(ValueError, match='Ouverture en attente'):
        engine.advance_lobby_phase(sid, manager_code='lot2-test-manager', phase='in_play')
    state = engine._load_session_state(sid)
    assert state['lobby']['phase'] != 'in_play'
    for task in state['asyncPreparation']['tasks'].values():
        task['status'] = 'done'
        task['progress'] = 1
    state['lobby']['phase'] = 'ready_check'
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    opened = engine.advance_lobby_phase(sid, manager_code='lot2-test-manager', phase='in_play')
    assert opened['lobby']['phase'] == 'in_play'
    assert engine._load_session_state(sid)['meta']['stagedLaunch'] is False


def test_invalid_preparation_policy_rejected():
    with pytest.raises(ValueError):
        PlayBootstrapRequest(launchPreparationMode='skip_everything')


def test_waiting_for_players_is_enforced_after_persistent_reload(session):
    sid = session['sessionId']
    state = engine._load_session_state(sid)
    state['config']['waitForPlayers'] = True
    state['lobby']['phase'] = 'ready_check'
    for task in state['asyncPreparation']['tasks'].values():
        task.update(status='done', progress=1)
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    with pytest.raises(ValueError, match='joueur'):
        engine.advance_lobby_phase(sid, manager_code='lot2-test-manager', phase='in_play')


def test_manager_can_resume_through_existing_authorization_endpoint(session):
    from fastapi.testclient import TestClient
    from main import app
    client = TestClient(app)
    sid = session['sessionId']
    assert client.get(f'/api/play/sessions/{sid}').status_code == 401
    assert client.post(f'/api/play/sessions/{sid}/authorize-manager', json={'managerCode': 'wrong'}).status_code in {401, 403}
    auth = client.post(f'/api/play/sessions/{sid}/authorize-manager', json={'managerCode': 'lot2-test-manager'})
    assert auth.status_code == 200
    token = auth.json()['operatorCapability']['token']
    restored = client.get(f'/api/play/sessions/{sid}', headers={'X-Table-Capability': token})
    assert restored.status_code == 200
    assert restored.json()['state']['config']['launchPreparationMode'] == 'complete'
