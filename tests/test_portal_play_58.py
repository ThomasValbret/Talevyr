"""Authenticated portal -> real native engine, with in-process transport only.

No Docker, network supplier, production credentials or fabricated native receipts.
"""
import json
import os
import tempfile
from pathlib import Path

RUN = Path(tempfile.mkdtemp(prefix='talevyr-portal58-'))
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),
                  TALEVYR_REGIE_DB=str(RUN/'regie.sqlite'),
                  TALEVYR_INFERENCE_PAUSED='1',
                  TALEVYR_SERVER_PROFILE='rpg')

import httpx
from fastapi.testclient import TestClient
from test_beta_13_1 import world, env, base
from test_lot16_acceptance import inbox, process, receipt


def test_portal_private_question_real_native_receipt(world, monkeypatch):
    from main import app as native_app
    from db.database import init_db
    from branch_demo.session_authority import authority_snapshot
    from beta.native_status import contribution_context_snapshot, contribution_receipt_snapshot
    from beta.contribution_worker import process_party

    init_db()
    c,s,h,users,spaces,parties,api,_ = world
    sp,party = spaces['a'],parties['a']
    pb = base(sp,party)
    native = TestClient(native_app)
    boot = native.post('/api/play/bootstrap', json={
        'campaignName':'Portal58','humanPlayers':2,'aiPlayers':0,
        'gmMode':'human_gm','stagedLaunch':False,'joinCode':'SYNTHETIC58-join',
        'worldId':'voidfront_transhuman','settingGenre':'science_fiction',
        'scenarioMode':'generate','language':'fr',
        'managerCode':'SYNTHETIC58-host','embeddingPlan':{'enabled':False},'seed':5858,
    })
    assert boot.status_code == 200, boot.text
    data = boot.json()
    sid = data['sessionId']
    host = data['operatorCapability']['token']
    people = []
    for name in ('Alice58','Bob58'):
        res = native.post(f'/api/play/sessions/{sid}/lobby/join',
                          json={'seatName':name,'password':'SYNTHETIC58-join'})
        assert res.status_code == 200, res.text
        j = res.json()
        people.append((j['joinedActorId'],j['joinedSeatId'],j['playerCapability']['token']))
    alice,bob_actor = people
    bobid,bob,bh = users['member131']
    assert c.put('/api/beta/spaces/'+sp+'/members',json={'user':bobid,'role':'player','active':True},headers=h).status_code==200
    assert c.put(pb+'/participants',json={'user':bobid,'active':True},headers=h).status_code==200
    # Establish the test control-plane binding. Capabilities come from the real
    # native lobby, not a fabricated transport response.
    with s.db() as db:
        owner = db.execute('SELECT id FROM users WHERE super=1').fetchone()[0]
        db.execute('UPDATE parties SET native=?,op=? WHERE id=?',(sid,host,party))
        for uid,person in ((owner,alice),(bobid,bob_actor)):
            db.execute('UPDATE participants SET actor=?,seat=?,cap=? WHERE party=? AND user=?',(*person,party,uid))
            db.execute('DELETE FROM participant_state WHERE party=? AND user=?',(party,uid))

    clue = native.post(f'/api/play/sessions/{sid}/canonical-consequences',json={
        'family':'clue','consequenceId':'portal58-clue','visibility':'actors',
        'visibleActorIds':[alice[0]],'data':{'label':'Registre','text':'PORTAL58_PRIVATE_AZUR'},
    },headers={'X-Table-Capability':host,'X-Command-Id':'portal58-clue',
               'X-Expected-Revision':str(authority_snapshot(sid)['revision'])})
    assert clue.status_code == 200, clue.text
    sends = []
    def rpc(space,path,method='GET',body=None,headers=None,context=None):
        if path=='/__beta/contribution-context':
            return httpx.Response(200,json=contribution_context_snapshot(body['session'],body['actor'],body['type'],body['payload']))
        if path=='/__beta/contribution-receipt':
            return httpx.Response(200,json=contribution_receipt_snapshot(body['session'],body['command'],body['actor'],body['capability']))
        result = native.request(method,path,json=body,headers=headers)
        if path.endswith('/round/question'):
            sends.append(headers['X-Command-Id'])
            # Deliberately lose the first acknowledgement AFTER real execution.
            if len(sends)==1: raise httpx.ReadTimeout('synthetic lost acknowledgement')
        return result
    monkeypatch.setattr(api,'backend',rpc)
    v = c.get(pb+'/engine/api/play/sessions/'+sid+'/view')
    assert v.status_code==200,v.text
    vb = bob.get(pb+'/engine/api/play/sessions/'+sid+'/view')
    assert vb.status_code==200,vb.text
    assert 'PORTAL58_PRIVATE_AZUR' not in vb.text
    body={'id':'portal58-private-question','native':sid,'actorId':alice[0],
          'type':'private_question','text':'Que sais-je du registre ?',
          'revision':v.json()['authority']['revision'],
          'payload':{'topicId':'fact:consequence.clue.portal58-clue'},'audience':'private_self'}
    admitted=c.post(pb+'/contributions',json=body,headers=h)
    assert admitted.status_code==201,admitted.text
    assert admitted.json()['status']=='received' and not sends
    process_party(api,party)
    process_party(api,party)
    own=c.get(pb+'/contributions/'+body['id'])
    assert own.status_code==200,own.text
    assert own.json()['status']=='done',own.text
    assert own.json()['result']['kind']=='private_answer'
    assert 'PORTAL58_PRIVATE_AZUR' in own.json()['result']['text']
    assert len(sends)==1
    assert bob.get(pb+'/contributions/'+body['id']).status_code==404
    assert 'PORTAL58_PRIVATE_AZUR' not in bob.get(pb+'/contributions').text

    # A second seat contributes independently through the same authenticated
    # portal path. Table talk deliberately makes no provider request.
    fresh = bob.get(pb+'/engine/api/play/sessions/'+sid+'/view')
    assert fresh.status_code==200,fresh.text
    scene={'id':'portal58-bob-speech','native':sid,'actorId':bob_actor[0],
           'type':'scene','text':'/table Je propose une courte pause.',
           'revision':fresh.json()['authority']['revision'],
           'payload':{'expressionMode':'table_talk'},'audience':'table'}
    accepted=bob.post(pb+'/contributions',json=scene,headers=bh)
    assert accepted.status_code==201,accepted.text
    command=accepted.json()['nativeCommandId']
    process_party(api,party)
    own_scene=bob.get(pb+'/contributions/'+scene['id'])
    assert own_scene.status_code==200,own_scene.text
    assert own_scene.json()['status']=='done',own_scene.text
    native_receipt=contribution_receipt_snapshot(sid,command,bob_actor[0],bob_actor[2])
    assert native_receipt['commandStatus']=='completed'
    assert c.get(pb+'/contributions/'+scene['id']).status_code==404


def test_recovered_technical_failure_is_not_done(inbox, monkeypatch):
    q=inbox
    assert q['submit']('portal58-failed').status_code==201
    original=q['api'].backend
    def rpc(space,path,method='GET',body=None,headers=None,context=None):
        if path.endswith('/action'):
            command=headers['X-Command-Id']
            q['receipts'][('native-a',command)]={'state':{'lastResolution':{
                'requestId':command,'status':'unconfirmed_response','phase':'technical_failure'}}}
            q['actions'].append({'key':command})
            raise httpx.ReadTimeout('lost technical failure acknowledgement')
        return original(space,path,method,body,headers,context)
    monkeypatch.setattr(q['api'],'backend',rpc)
    process(q);process(q)
    result=receipt(q,'portal58-failed').json()
    assert result['status']=='needs_confirmation'
    assert not result['canReformulate']
    assert len(q['actions'])==1
