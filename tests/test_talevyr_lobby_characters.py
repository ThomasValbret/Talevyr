"""Lot 4: actual API joins (including Auto) through biography, readiness and opening.
Run this integration file in its own process: legacy DB imports are global.
"""
import json
import os
from pathlib import Path

import pytest

os.environ['DB_PATH'] = '/tmp/talevyr_lobby_characters.db'
from fastapi.testclient import TestClient
from db.database import init_db
from branch_demo import engine
from branch_demo.router import PlayBootstrapRequest
from branch_demo.session_authority import issue_capability
from main import app


@pytest.fixture
def game(monkeypatch):
    Path(os.environ['DB_PATH']).unlink(missing_ok=True)
    init_db()
    monkeypatch.delenv('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', raising=False)
    monkeypatch.setattr(engine, 'call_chat_provider', lambda **kw: {'text': 'Une porte s’ouvre.'})
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)
    monkeypatch.setattr(engine, '_tick_async_preparation_state', lambda *a, **k: False)
    config = PlayBootstrapRequest(campaignName='Lot 4', humanPlayers=2, aiPlayers=0,
        language='fr', launchPreparationMode='complete', waitForPlayers=True,
        managerCode='manager-lot4', joinCode='join-lot4', characterAuthorshipMode='ai_assisted_partial',
        characterProvisionMode='pregenerated_optional', playerBiographySubmissionMode='full_biography', seed=771)
    created = engine.create_game_session(config.model_dump())
    sid = created['sessionId']
    state = engine._load_session_state(sid)
    state['lobby']['phase'] = 'character_build'
    state['provider'].update(provider='openai', model='test-mini', apiKeyEnv='fake-ref')
    for task in state['asyncPreparation']['tasks'].values(): task.update(status='done', progress=1)
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    client = TestClient(app)
    yield client, sid
    Path(os.environ['DB_PATH']).unlink(missing_ok=True)


def post(client, sid, path, payload, token=''):
    return client.post(f'/api/play/sessions/{sid}/lobby/{path}', json=payload, headers={'X-Table-Capability': token})


def join(game, name='Alice', actor=''):
    client, sid = game
    response = post(client, sid, 'join', {'seatName': name, 'password': 'join-lot4', 'actorId': actor})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['joinedActorId'] and data['playerCapability']['actorId'] == data['joinedActorId']
    return data['joinedSeatId'], data['playerCapability']['token'], data


def test_auto_join_bio_ready_open_and_player_view(game):
    client, sid = game
    s1, t1, d1 = join(game)
    s2, t2, d2 = join(game, 'Benoît')
    assert d1['joinedActorId'] != d2['joinedActorId']
    bio = 'Je suis une ancienne cartographe. Je cherche ma sœur et je crains la mer.'
    assert post(client, sid, 'bio', {'seatId': s1, 'bio': bio}, t1).status_code == 200
    for seat, token in [(s1, t1), (s2, t2)]:
        result = post(client, sid, 'ready', {'seatId': seat, 'ready': True}, token)
        assert result.status_code == 200, result.text
    lobby = result.json()['lobby']
    assert lobby['readySeats'] == lobby['launchCorridor']['workflow']['readyPlayers'] == 2
    assert next(r for r in lobby['launchCorridor']['workflow']['stages'] if r['id']=='characters')['status']=='done'
    manager = engine.get_lobby_state(sid)['lobby']
    for key in ['ready_check_gate', 'player_join_and_character_finalization']:
        assert next(t for t in manager['launchCorridor']['progressSteps'] if t['id']==key)['status']=='done'
    # Manager mutations require an operator capability issued after code proof.
    auth = client.post(f'/api/play/sessions/{sid}/authorize-manager', json={'managerCode': 'manager-lot4'})
    assert auth.status_code == 200, auth.text
    op = auth.json()['operatorCapability']['token']
    assert post(client, sid, 'advance', {'managerCode': 'manager-lot4', 'phase':'ready_check'}, op).status_code == 200
    opened = post(client, sid, 'advance', {'managerCode': 'manager-lot4', 'phase':'in_play'}, op)
    assert opened.status_code == 200, opened.text
    state = engine._load_session_state(sid)
    actor = next(a for a in state['actors']['humans'] if a['id']==d1['joinedActorId'])
    assert actor['biography'] == bio
    assert not state['meta']['stagedLaunch'] and state['openingSceneFrame']['text']
    view = client.get(f'/api/play/sessions/{sid}/view', params={'actorId':d1['joinedActorId']}, headers={'X-Table-Capability':t1})
    assert view.status_code == 200, view.text
    assert 'manager-lot4' not in view.text
    speech = client.post(f'/api/play/sessions/{sid}/action', json={
        'actorId':d1['joinedActorId'], 'text':'Je salue mes compagnons.', 'expressionClass':'roleplay_utterance'},
        headers={'X-Table-Capability':t1,'X-Command-Id':'lot4-first-speech',
                 'X-Expected-Revision':str(view.json()['authority']['revision'])})
    assert speech.status_code==200,speech.text
    assert 'Je salue mes compagnons.' in json.dumps(engine._load_session_state(sid),ensure_ascii=False)
    # Refresh/repeated open does not duplicate or regenerate the accepted sheet.
    assert post(client, sid, 'advance', {'managerCode':'manager-lot4', 'phase':'in_play'}, op).status_code == 200
    assert engine._load_session_state(sid)['actors']['humans'][0]['biography']==state['actors']['humans'][0]['biography']


def test_all_present_is_not_all_expected_and_duplicate_actor_rejected(game):
    client, sid = game
    seat, token, data = join(game)
    ready = post(client, sid, 'ready', {'seatId':seat, 'ready':True}, token).json()['lobby']
    assert ready['readySeats']==1 and not ready['launchCorridor']['workflow']['canOpen']
    tasks = engine.get_lobby_state(sid)['lobby']['launchCorridor']['progressSteps']
    assert next(t for t in tasks if t['id']=='ready_check_gate')['status']!='done'
    result = post(client, sid, 'join', {'seatName':'Intrus','password':'join-lot4','actorId':data['joinedActorId']})
    assert result.status_code==422
    assert len(engine._load_session_state(sid)['tableSync']['seatClaims'])==1


def test_editing_bio_revokes_readiness_and_survives_reload(game):
    client, sid = game
    seat, token, _ = join(game)
    post(client, sid, 'ready', {'seatId':seat, 'ready':True}, token)
    response = post(client, sid, 'bio', {'seatId':seat,'bio':'Une nouvelle histoire.'}, token)
    assert response.status_code==200 and response.json()['lobby']['readySeats']==0
    own = client.get(f'/api/play/sessions/{sid}/lobby', headers={'X-Table-Capability':token}).json()['ownCharacter']
    assert own['biography']=='Une nouvelle histoire.' and not own['ready']
    assert 'ownCharacter' not in client.get(f'/api/play/sessions/{sid}/lobby').json()
    _, other, _ = join(game, 'Autre')
    assert 'Une nouvelle histoire.' not in client.get(f'/api/play/sessions/{sid}/lobby',headers={'X-Table-Capability':other}).text
    assert post(client,sid,'bio',{'seatId':seat,'bio':'Vol'},other).status_code==403
    assert post(client,sid,'ready',{'seatId':seat,'ready':True}).status_code==401


def test_existing_auto_seat_is_repaired_and_requires_reconfirmation(game):
    client, sid = game
    state = engine._load_session_state(sid)
    state['tableSync']['seatClaims']=[{'seatId':'ancien','actorId':'','displayName':'Ancien','role':'player'}]
    state['lobby']['ready']={'ancien':True}
    state['lobby']['bioNotes']={'ancien':'Une bio saisie avant la correction.'}
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(state))
    token = issue_capability(sid, role='player', seat_id='ancien', actor_id='')['token']
    response = client.get(f'/api/play/sessions/{sid}/lobby',headers={'X-Table-Capability':token})
    assert response.status_code==200,response.text
    assert response.json()['ownCharacter']['actorId'] and not response.json()['ownCharacter']['ready']
    assert response.json()['ownCharacter']['biography']=='Une bio saisie avant la correction.'
    assert engine._load_session_state(sid)['tableSync']['seatClaims'][0]['actorId']


def test_ai_proposals_use_configured_role_without_saving_or_leaking_secrets(game, monkeypatch):
    client, sid = game
    seat, token, data = join(game)
    state = engine._load_session_state(sid)
    state['content']['world']['gmNotes']='SECRET_MJ_UNIQUE'
    state['actors']['humans'][1]['biography']='BIO_AUTRE_JOUEUR'
    state['directorRuntime']['roleAssignments']['companion_director']={'provider':'ollama','model':'small-local','baseUrl':'http://localhost:11434','apiKeyEnv':''}
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(state))
    calls=[]
    def generate(**kw):
        calls.append(kw)
        return {'text':json.dumps({'proposals':[{'title':'La cartographe','bio':'Une histoire modifiable.'},{'title':'La guérisseuse','bio':'Une autre histoire.'}]})}
    monkeypatch.setattr(engine,'call_chat_provider',generate)
    result=post(client,sid,'bio/propose',{'seatId':seat,'inspiration':'Une exploratrice'},token)
    assert result.status_code==200,result.text
    assert len(result.json()['proposals'])==2
    assert calls[0]['model']=='small-local' and calls[0]['max_tokens']==1600
    assert 'SECRET_MJ_UNIQUE' not in calls[0]['user_prompt'] and 'BIO_AUTRE_JOUEUR' not in calls[0]['user_prompt']
    assert engine.get_lobby_character(sid,seat_id=seat)['biography']==data['ownCharacter']['biography']
    assert post(client,sid,'bio/propose',{'seatId':seat}).status_code==401


@pytest.mark.parametrize('failure',['provider','format','oversized'])
def test_generation_failure_preserves_existing_bio(game,monkeypatch,failure):
    client,sid=game;seat,token,data=join(game)
    def fail(**kw):
        if failure=='provider':raise engine.ProviderCallError('secret-ref must not appear')
        return {'text':'bad JSON' if failure=='format' else json.dumps({'proposals':[{'bio':'x'*6000}]})}
    monkeypatch.setattr(engine,'call_chat_provider',fail)
    result=post(client,sid,'bio/propose',{'seatId':seat},token)
    assert result.status_code==422 and 'secret-ref' not in result.text
    assert engine.get_lobby_character(sid,seat_id=seat)['biography']==data['ownCharacter']['biography']


def test_two_simultaneous_auto_joins_receive_distinct_sheets(game):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda name:join(game,name),['Alice','Benoît']))
    assert len({r[2]['joinedActorId'] for r in results})==2
    assert len(engine._load_session_state(game[1])['tableSync']['seatClaims'])==2


def test_imposed_biography_cannot_be_generated_or_edited(game):
    client,sid=game;seat,token,_=join(game)
    state=engine._load_session_state(sid)
    state['lobby']['selected']['playerBiographySubmissionMode']='disabled'
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(state))
    assert post(client,sid,'bio/propose',{'seatId':seat},token).status_code==422
    assert post(client,sid,'bio',{'seatId':seat,'bio':'Unauthorized edit'},token).status_code==422
    assert post(client,sid,'bio',{'seatId':seat,'bio':''},token).status_code==422
    assert post(client,sid,'ready',{'seatId':seat,'ready':True},token).status_code==200


def test_existing_unbound_capability_cannot_read_another_character(game):
    client,sid=game;seat,_,data=join(game)
    _,_,other=join(game,'Benoît')
    token=issue_capability(sid,role='player',seat_id=seat,actor_id='')['token']
    response=client.get(f'/api/play/sessions/{sid}/view',params={'actorId':other['joinedActorId']},headers={'X-Table-Capability':token})
    assert response.status_code==403


def test_preparation_checkpoint_cannot_erase_a_concurrent_saved_bio(game,monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event, current_thread
    _,sid=game;seat,_,_=join(game)
    started,release=Event(),Event()
    def tick(state,**kwargs):
        if current_thread().name.startswith('prep-check'):
            started.set()
            assert release.wait(3)
            state['asyncPreparation']['lot4Checkpoint']='preserved'
            return True
        return False
    monkeypatch.setattr(engine,'_tick_async_preparation_state',tick)
    with ThreadPoolExecutor(max_workers=1,thread_name_prefix='prep-check') as prep, ThreadPoolExecutor(max_workers=1) as player:
        generation=prep.submit(engine.advance_async_preparation_for_session,sid)
        assert started.wait(3)
        save=player.submit(engine.submit_lobby_bio,sid,seat_id=seat,bio='Bio sauvegardée pendant la préparation.')
        release.set();generation.result();save.result()
    state=engine._load_session_state(sid)
    assert state['asyncPreparation']['lot4Checkpoint']=='preserved'
    assert engine.get_lobby_character(sid,seat_id=seat)['biography']=='Bio sauvegardée pendant la préparation.'


def test_host_changes_to_character_rules_require_new_confirmations(game):
    client,sid=game;seat,token,_=join(game)
    post(client,sid,'ready',{'seatId':seat,'ready':True},token)
    engine.set_lobby_manager_character_controls(sid,manager_code='manager-lot4',selected={'playerBiographySubmissionMode':'notes_only'})
    own=engine.get_lobby_character(sid,seat_id=seat)
    assert not own['ready'] and own['maxChars']==280
