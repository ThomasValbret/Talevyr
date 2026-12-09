"""Lot85: authenticated HTTP portal over the rich native preparation and live play.

Synthetic finance selection and provider answers; in-process RPC instead of the
private Unix socket. No production service, credential, or upstream invocation.
The native bootstrap is the shared lot84 fixture; actual portal endpoints drive
preparation ticks, launch, contributions, save and restore.
"""
import json
import os
import tempfile
from pathlib import Path

RUN=Path(tempfile.mkdtemp(prefix='talevyr-portal85-'))
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),
                  TALEVYR_REGIE_DB=str(RUN/'regie.sqlite'),
                  TALEVYR_INFERENCE_PAUSED='1',
                  TALEVYR_SERVER_PROFILE='rpg')

import httpx
from fastapi.testclient import TestClient
from test_beta_accounts import env
from test_beta_13_1 import world, base
from test_lot14_finance import funded
from test_creative_chain_83 import prepare_rich_game, FACTION, HISTORY, HOOK, PLAN, CAST

OFFER='Je promets de revenir avant minuit.'
TERMS='Revenir avant minuit.'
CID='creative85-personal-return'
KEY='consequence.commitment.'+CID
NPC_LINE='Le registre est ouvert aux visiteurs. Je peux expliquer son fonctionnement.'
RECALL='Votre promesse concerne uniquement votre retour avant minuit. Elle reste à accomplir.'


def test_rich_portal_commitment_and_restore(funded,monkeypatch):
    from main import app as native_app
    from db.database import init_db
    from branch_demo import engine
    from branch_demo.session_authority import issue_capability
    from branch_demo.table_round import hearers
    from branch_demo.world_campaign_layers import reusable_world_document, world_content_fingerprint
    from branch_demo.world_prep_contract import accepted_scenario_document
    from beta.native_status import contribution_context_snapshot, contribution_receipt_snapshot
    from beta.contribution_worker import process_party

    init_db()
    w,finance,_,_,_,_=funded
    c,s,h,users,spaces,parties,api,_=w
    sp,party=spaces['a'],parties['a']
    pb=base(sp,party)
    native=TestClient(native_app)
    bobid,bob,bh=users['member131']
    assert c.put('/api/beta/spaces/'+sp+'/members',json={'user':bobid,'role':'player','active':True},headers=h).status_code==200
    assert c.put(pb+'/participants',json={'user':bobid,'active':True},headers=h).status_code==200
    sent=[]
    finance_checks=[]
    ticks=[]
    loss={'armed':False}
    people=[]
    required={'world_foundry','creative_critique','scenario_plan','npc_and_cast','opening_frame','gm_presenter'}

    def rpc(space,path,method='GET',body=None,headers=None,context=None):
        assert space==sp
        if path=='/__beta/finance-configure':
            # Real portal finance selection is checked above this seam.
            # The native fixture already has a scripted, validated provider.
            # This is not a receipt for provider validation, billing or transport.
            assert required <= set(body['policy'])
            assert body['policy']==finance.policies(party)
            assert body['gmMode']=='ai_gm'
            finance_checks.append(body['session'])
            return httpx.Response(200,json={'configured':True,'fixture':True})
        if path=='/__beta/contribution-context':
            return httpx.Response(200,json=contribution_context_snapshot(body['session'],body['actor'],body['type'],body['payload']))
        if path=='/__beta/contribution-receipt':
            return httpx.Response(200,json=contribution_receipt_snapshot(body['session'],body['command'],body['actor'],body['capability']))
        if path=='/__beta/operator':
            return httpx.Response(200,json=issue_capability(body['session'],role='operator'))
        if path=='/__beta/capability':
            claims=engine._load_session_state(body['session'])['tableSync']['seatClaims']
            claim=next((x for x in claims if x['seatId']==body['seat'] and x['actorId']==body['actor']),None)
            if not claim or (claim.get('betaAccount') and claim['betaAccount']!=body.get('account')):
                return httpx.Response(403,json={'detail':'Association différente.'})
            return httpx.Response(200,json=issue_capability(body['session'],role='player',seat_id=body['seat'],actor_id=body['actor']))
        assert path.startswith('/api/play/'),path
        result=native.request(method,path,json=body,headers=headers)
        if path.endswith('/preparation/tick'):
            assert body=={'executeReady':True}
            ticks.append(result.status_code)
        if path.endswith('/action'):
            sent.append((headers['X-Command-Id'],body['text']))
            if body['text']==OFFER and loss['armed']:
                assert result.status_code==200,result.text
                loss['armed']=False
                raise httpx.ReadTimeout('Synthetic lost acknowledgement after actual native command')
        return result

    monkeypatch.setattr(api,'backend',rpc)

    def bind(sid):
        host=issue_capability(sid,role='operator')['token']
        for name in ('Alice85','Bob85'):
            res=native.post(f'/api/play/sessions/{sid}/lobby/join',
                            json={'seatName':name,'password':'JOIN83'})
            assert res.status_code==200,res.text
            j=res.json()
            people.append((j['joinedActorId'],j['joinedSeatId'],j['playerCapability']['token']))
        # Explicit test-only party bootstrap binding as in lot58. The native
        # capabilities above are real; no player action or receipt is inserted.
        with s.db() as db:
            owner=db.execute('SELECT id FROM users WHERE super=1').fetchone()[0]
            db.execute("UPDATE parties SET native=?,op=?,status='preparation' WHERE id=?",(sid,host,party))
            db.execute('INSERT OR IGNORE INTO party_sources VALUES (?,?)',(party,sid))
            db.execute('INSERT INTO party_setup VALUES (?,?) ON CONFLICT(party) DO UPDATE SET payload=excluded.payload',
                       (party,json.dumps({'gmMode':'ai_gm','worldId':'','aiPlayers':0})))
            for uid,person in ((owner,people[0]),(bobid,people[1])):
                db.execute('UPDATE participants SET actor=?,seat=?,cap=? WHERE party=? AND user=?',(*person,party,uid))
                db.execute('DELETE FROM participant_state WHERE party=? AND user=?',(party,uid))
        engine.advance_lobby_phase(sid,manager_code='MJ83',phase='character_build')

    def advance(sid):
        res=c.post(pb+'/prepare',json={},headers={**h,'X-Command-Id':f'creative85-prep-{len(ticks)}'})
        assert res.status_code==200,res.text
        return res.json()

    sid,seal,prep_calls=prepare_rich_game(engine,monkeypatch,before_prepare=bind,advance=advance)
    assert finance_checks and set(finance_checks)=={sid}
    assert ticks and all(code==200 for code in ticks)
    engine.advance_lobby_phase(sid,manager_code='MJ83',phase='ready_check')
    launched=c.post(pb+'/launch',json={},headers={**h,'X-Command-Id':'creative85-launch'})
    assert launched.status_code==200,launched.text
    assert launched.json()['status']=='playable'
    state=engine._load_session_state(sid)
    assert state['lobby']['phase']=='in_play'
    alice_id,bob_actor_id=people[0][0],people[1][0]
    local=set(hearers(state,alice_id))
    npc=next(n for n in state['actors']['npcs'] if n['id'] in local and n.get('providerNpcHook')==CAST)
    nid=npc['id']
    secrets=[n['providerSecret'] for n in state['actors']['npcs'] if n.get('providerSecret')]
    assert len(secrets)>=2
    accept=npc['name']+' accepte la promesse de retour avant minuit.'
    prompts=[]
    def live(state, *,role,cfg,system_prompt,user_prompt,**kwargs):
        prompts.append((role,user_prompt))
        if role=='npc_director':
            assert CAST in user_prompt and npc['providerSecret'] in user_prompt
            assert all(x not in user_prompt for x in secrets if x!=npc['providerSecret'])
            return {'text':NPC_LINE}
        assert role=='gm_presenter',role
        assert FACTION in user_prompt and HISTORY in user_prompt and HOOK in user_prompt
        assert PLAN in user_prompt and seal in user_prompt
        if OFFER in user_prompt and KEY not in state['canonicalFacts']['facts']:
            data={'promisorActorId':alice_id,'beneficiaryActorIds':[nid],
                  'text':TERMS,'status':'active','limits':['avant minuit'],
                  'acceptedByActorIds':[alice_id,nid],
                  'acceptanceEvidenceByActorId':{alice_id:OFFER,nid:accept}}
            proposal={'family':'commitment','consequenceId':CID,'actorId':alice_id,
                      'evidence':accept,'summary':TERMS,'visibility':'shared','data':data}
            return {'text':accept+' Vous pouvez poursuivre votre visite. <canonical_consequences>'+
                    json.dumps([proposal],ensure_ascii=False)+'</canonical_consequences>'}
        assert KEY in state['canonicalFacts']['facts']
        assert TERMS in user_prompt and 'active' in user_prompt
        return {'text':RECALL}
    monkeypatch.setattr(engine,'_call_provider_with_runtime_cfg',live)

    def view(client,session):
        result=client.get(pb+'/engine/api/play/sessions/'+session+'/view')
        assert result.status_code==200,result.text
        assert all(secret not in result.text for secret in secrets)
        data=result.json()
        for row in data['state']['actors']['npcs']:
            assert not {'providerSecret','providerAgenda','providerNpcHook','providerCastBinding'} & set(row)
        return data

    def contribute(client,headers,actor,session,ident,text,target='',mode='roleplay_utterance'):
        revision=view(client,session)['authority']['revision']
        payload={'expressionMode':mode}
        if target:payload['addressedToActorId']=target
        body={'id':ident,'native':session,'actorId':actor,'type':'scene',
              'text':text,'revision':revision,'payload':payload,'audience':'table'}
        res=client.post(pb+'/contributions',json=body,headers=headers)
        assert res.status_code==201,res.text
        admitted=res.json()
        assert admitted['status']=='received',admitted
        # A repeated HTTP submission is the same command, not another declaration.
        again=client.post(pb+'/contributions',json=body,headers=headers)
        assert again.status_code==201 and again.json()['nativeCommandId']==admitted['nativeCommandId']
        process_party(api,party)
        process_party(api,party)
        receipt=client.get(pb+'/contributions/'+ident)
        assert receipt.status_code==200,receipt.text
        result=receipt.json()
        assert result['status']=='done',result
        assert all(secret not in receipt.text for secret in secrets)
        assert '<canonical_consequences>' not in receipt.text
        assert sum(key==admitted['nativeCommandId'] for key,_ in sent)==1
        return result

    contribute(c,h,alice_id,sid,'creative85-npc','Bonjour, comment fonctionnent vos ateliers ?',nid)
    assert prompts and prompts[-1][0]=='npc_director'
    assert any(NPC_LINE in row.get('text','') for row in engine._load_session_state(sid)['history'])
    loss['armed']=True
    accepted=contribute(c,h,alice_id,sid,'creative85-offer',OFFER)
    assert not loss['armed']
    assert 'reçu natif' in accepted['reason'],accepted
    native_ack=contribution_receipt_snapshot(sid,accepted['nativeCommandId'],alice_id,people[0][2])
    assert native_ack['commandStatus']=='completed'
    assert bob.get(pb+'/contributions/creative85-offer').status_code==404
    state=engine._load_session_state(sid)
    fact=state['canonicalFacts']['facts'][KEY]['value']
    assert fact['status']=='active' and fact['offerText']==OFFER and fact['limits']==['avant minuit']
    assert fact['promisorActorId']==alice_id and fact['beneficiaryActorIds']==[nid]
    assert bob_actor_id not in fact['acceptedByActorIds']
    before=state['canonicalFacts']['facts'][KEY]
    assert sum(text==OFFER for _,text in sent)==1
    assert [role for role,_ in prompts]==['npc_director','gm_presenter']
    contribute(bob,bh,bob_actor_id,sid,'creative85-bob','/table Je prends note.',mode='table_talk')
    assert engine._load_session_state(sid)['canonicalFacts']['facts'][KEY]==before
    saved=c.post(pb+'/save',json={'commandId':'creative85-save'},headers=h)
    assert saved.status_code==200,saved.text
    body={'saveId':saved.json()['id'],'commandId':'creative85-restore'}
    restored=c.post(pb+'/restore',json=body,headers=h)
    assert restored.status_code==200,restored.text
    receipt=restored.json()
    assert receipt['checkpointNotice']=='stable_checkpoint'
    rsid=receipt['native']
    assert rsid!=sid
    assert c.post(pb+'/restore',json=body,headers=h).json()==receipt
    assert c.get(pb+'/engine/api/play/sessions/'+sid+'/view').status_code==409
    view(c,rsid);view(bob,rsid)
    state=engine._load_session_state(rsid)
    assert state['canonicalFacts']['facts'][KEY]==before
    assert world_content_fingerprint(reusable_world_document(state))==seal
    assert accepted_scenario_document(state)['openSituation']['premise']==PLAN
    contribute(c,h,alice_id,rsid,'creative85-recall','Que reste-t-il à faire avant minuit ?')
    state=engine._load_session_state(rsid)
    assert any(RECALL in row.get('text','') for row in state['history'])
    assert state['canonicalFacts']['facts'][KEY]==before
    assert world_content_fingerprint(reusable_world_document(state))==seal
    assert len(prep_calls)==5
    assert [role for role,_ in prompts]==['npc_director','gm_presenter','gm_presenter']
    with finance.db() as db:
        assert db.execute('SELECT count(*) FROM attempts').fetchone()[0]==0


def test_cast_private_fields_and_derived_copies_are_redacted():
    from copy import deepcopy
    from branch_demo.engine import _collect_actor_private_secret_values, _redact_player_view_payload
    secret='SYNTHETIC_85_PRIVATE_CAST'
    npc={'id':'npc','name':'Témoin','providerSecret':secret,
         'providerNpcHook':'Un registre','providerAgenda':'Une visite',
         'providerCastBinding':{'status':'provider_enriched'}}
    state={'actors':{'humans':[{'id':'player','secret':'OWN_PRIVATE'}],'npcs':[npc]}}
    before=deepcopy(state)
    values=_collect_actor_private_secret_values(state,viewer_actor_id='player')
    assert secret in values and 'OWN_PRIVATE' not in values
    result=_redact_player_view_payload({'npc':npc,'derived':{'text':'Note: '+secret},
        'providerNpcCast':{'npcUpdates':[npc]}},secret_values=values)
    assert result['npc']=={'id':'npc','name':'Témoin'}
    assert result['derived']['text']=='Note: [redacted]'
    assert 'providerNpcCast' not in result
    assert state==before
