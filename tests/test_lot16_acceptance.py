"""Authenticated CP acceptance under controlled engine-RPC barriers.
Only control-plane concurrency/lifecycle is qualified here; real engine Docker
and supplier-only barriers are exercised by qa/lot16_stage_recipe.py separately.
"""
import concurrent.futures,json,threading,time
import httpx,pytest
from test_beta_13_1 import world,base,env
from beta.contribution_context import dependencies_from_projection

@pytest.fixture
def inbox(world,monkeypatch):
 c,s,h,users,spaces,parties,api,oldrpc=world
 bobid,bob,bh=users['member131'];sp=spaces['a'];party=parties['a'];pb=base(sp,party)
 assert c.put('/api/beta/spaces/'+sp+'/members',json={'user':bobid,'role':'player','active':True},headers=h).status_code==200
 assert c.put(pb+'/participants',json={'user':bobid,'active':True},headers=h).status_code==200
 revision={'native-a':1,'native-b':1};actions=[];receipts={};blocked=threading.Event();release=threading.Event();context_block={'enabled':False};send_block={'enabled':False};loss={'enabled':False};eligible={'actor-bob':True};locations={'actor-a':'Archive','actor-bob':'Archive','guard':'Archive'}
 def projection(native,actor):
  return {'sessionId':native,'authority':{'revision':revision.setdefault(native,1)},'state':{'scene':{'id':'scene-'+native,'location':'Archive','status':'active'},'actors':{'humans':[{'id':aid,'name':aid,'type':'human','currentLocation':locations[aid]} for aid in ('actor-a','actor-bob')],'npcs':[{'id':'guard','name':'Gardien','currentLocation':locations['guard']}]},'history':[]},'view':{'actorId':actor}}
 def rpc(space,path,method='GET',body=None,headers=None,context=None):
  body=body or {};headers=headers or {};path=path.split('?',1)[0]
  if path.endswith('/lobby/join'):return httpx.Response(200,json={'joinedSeatId':'seat-bob','joinedActorId':'actor-bob','playerCapability':{'token':'synthetic-cap-bob'}})
  if path.endswith('/view'):
   native=path.split('/sessions/')[1].split('/')[0];actor='actor-bob' if headers.get('X-Table-Capability')=='synthetic-cap-bob' else 'actor-a'
   return httpx.Response(200,json=projection(native,actor))
  if path=='/__beta/contribution-context':
   if context_block['enabled']:blocked.set();assert release.wait(5)
   native=body['session'];actor=body['actor'];data=projection(native,actor)
   # Kept explicit rather than calling the consumer's dependency calculation.
   deps={} if body['type']=='private_question' else {'sceneId':'scene-'+native,'actorLocation':locations.get(actor),'targets':{v:{'location':locations.get(v),'presence':'present','lifeStatus':'alive'} for k,v in body.get('payload',{}).items() if k in ('targetActorId','addressedToActorId') and v}}
   return httpx.Response(200,json={'revision':revision[native],'dependencies':deps,'eligible':eligible.get(actor,True),'reason':'Attente de votre initiative.' if not eligible.get(actor,True) else '', 'code':'initiative' if not eligible.get(actor,True) else 'ready'})
  if path=='/__beta/contribution-receipt':
   rec=receipts.get((body['session'],body['command']));return httpx.Response(200,json={'commandStatus':'completed' if rec else 'not_recorded','hasActiveCommand':False,'result':rec})
  if path.endswith('/action') or path.endswith('/round/question'):
   native=path.split('/sessions/')[1].split('/')[0];key=headers.get('X-Command-Id');native_key=(native,key)
   if native_key in receipts:return httpx.Response(200,json=receipts[native_key])
   if int(headers.get('X-Expected-Revision','-1'))!=revision.setdefault(native,1):return httpx.Response(409,json={'detail':'stale session revision'})
   if send_block['enabled']:blocked.set();assert release.wait(5)
   actions.append({'native':native,'key':key,'body':body.copy(),'revision':int(headers['X-Expected-Revision'])})
   revision[native]+=1
   result={'sessionId':native,'authority':{'revision':revision[native]},'state':{'history':[]}}
   if path.endswith('/round/question'):result['answer']={'id':'answer-'+key,'answer':'PRIVATE16 '+body['text']}
   receipts[native_key]=result
   if loss['enabled']:loss['enabled']=False;raise httpx.ReadTimeout('Synthetic response lost AFTER native receipt')
   return httpx.Response(200,json=result)
  return oldrpc(space,path,method,body,headers,context)
 monkeypatch.setattr(api,'backend',rpc)
 # Bind Bob through the legitimate portal player_context path before reception.
 assert bob.get('/play',params={'space':sp,'party':party}).status_code==200
 def view(client=c,native='native-a',partybase=pb):
  r=client.get(partybase+'/engine/api/play/sessions/'+native+'/view');assert r.status_code==200,r.text;return r.json()['authority']['revision']
 view();view(bob)
 def submit(ident='contribution-alice16',who=c,headers=h,actor='actor-a',native='native-a',revision=1,text='Je parle au groupe.',kind='scene',payload=None,partybase=pb):
  body={'id':ident,'native':native,'actorId':actor,'type':kind,'text':text,'revision':revision,'payload':payload or {},'audience':'table' if kind=='scene' else 'private_self'}
  return who.post(partybase+'/contributions',json=body,headers=headers)
 return {'world':world,'c':c,'s':s,'h':h,'bob':bob,'bh':bh,'bobid':bobid,'sp':sp,'party':party,'pb':pb,'api':api,'view':view,'submit':submit,'revision':revision,'actions':actions,'receipts':receipts,'blocked':blocked,'release':release,'context_block':context_block,'send_block':send_block,'loss':loss,'eligible':eligible,'locations':locations,'projection':projection}

def process(q):
 from beta.contribution_worker import process_party
 return process_party(q['api'],q['party'])
def receipt(q,ident,who=None):return (who or q['c']).get(q['pb']+'/contributions/'+ident)

def test_concurrent_reception_before_alice_release_and_revision_rebase(inbox):
 q=inbox;q['send_block']['enabled']=True
 assert q['submit']().status_code==201
 with concurrent.futures.ThreadPoolExecutor(2) as pool:
  a=pool.submit(process,q);assert q['blocked'].wait(2)
  start=time.monotonic();r=q['submit']('contribution-bob16',who=q['bob'],headers=q['bh'],actor='actor-bob');elapsed=time.monotonic()-start
  assert r.status_code==201 and elapsed<.8 and r.json()['status']=='received'
  assert q['bob'].get('/api/beta/me').status_code==200
  assert receipt(q,'contribution-bob16',q['bob']).json()['text']=='Je parle au groupe.'
  q['send_block']['enabled']=False;q['release'].set();assert a.result(timeout=3)
 process(q)
 assert [a['revision'] for a in q['actions']]==[1,2]
 assert receipt(q,'contribution-bob16',q['bob']).json()['status']=='done'

def test_lost_ack_same_id_and_conflict_do_not_duplicate(inbox):
 q=inbox;first=q['submit']();assert first.status_code==201
 again=q['submit']();assert again.status_code==201 and first.json()['seq']==again.json()['seq'] and first.json()['nativeCommandId']==again.json()['nativeCommandId']
 assert q['submit'](text='Autre intention.').status_code==409
 process(q);process(q);assert len(q['actions'])==1
 with q['s'].db() as c:assert c.execute('SELECT count(*) FROM contributions').fetchone()[0]==1

def test_cancel_wins_while_preflight_is_blocked_and_dispatch_wins_later(inbox):
 q=inbox;q['context_block']['enabled']=True;assert q['submit']().status_code==201
 with concurrent.futures.ThreadPoolExecutor(1) as pool:
  work=pool.submit(process,q);assert q['blocked'].wait(2)
  r=q['c'].post(q['pb']+'/contributions/contribution-alice16/cancel',json={},headers=q['h']);assert r.status_code==200 and r.json()['status']=='cancelled'
  q['release'].set();work.result(timeout=3)
 assert not q['actions'];q['context_block']['enabled']=False;q['release'].clear();q['blocked'].clear();q['send_block']['enabled']=True
 assert q['submit']('dispatch-wins16').status_code==201
 with concurrent.futures.ThreadPoolExecutor(1) as pool:
  work=pool.submit(process,q);assert q['blocked'].wait(2)
  assert q['c'].post(q['pb']+'/contributions/dispatch-wins16/cancel',json={},headers=q['h']).status_code==409
  q['release'].set();work.result(timeout=3)
 assert len(q['actions'])==1 and receipt(q,'dispatch-wins16').json()['status']=='done'

def test_target_change_branch_change_and_revocation_are_explicit(inbox):
 q=inbox;assert q['submit'](payload={'targetActorId':'guard'}).status_code==201
 q['locations']['guard']='Autre lieu';process(q)
 assert receipt(q,'contribution-alice16').json()['status']=='needs_confirmation' and not q['actions']
 assert q['submit']('branch-change16').status_code==201
 with q['s'].db() as c:c.execute('UPDATE parties SET native=? WHERE id=?',('new-native',q['party']))
 process(q);r=receipt(q,'branch-change16');assert r.status_code==200 and r.json()['status']=='needs_confirmation' and r.json()['historicalBranch']
 with q['s'].db() as c:c.execute('UPDATE parties SET native=? WHERE id=?',('native-a',q['party']))
 assert q['submit']('revoked-bob16',who=q['bob'],headers=q['bh'],actor='actor-bob').status_code==201
 assert q['c'].put(q['pb']+'/participants',json={'user':q['bobid'],'active':False},headers=q['h']).status_code==200
 process(q);assert receipt(q,'revoked-bob16',q['bob']).status_code==403 and not q['actions']
 with q['s'].db() as c:assert c.execute('SELECT status FROM contributions WHERE id=?',('revoked-bob16',)).fetchone()[0]=='needs_confirmation'

def test_private_receipts_author_only_and_no_mutation_on_consult(inbox):
 q=inbox;assert q['submit']('private-alice16',kind='private_question',text='Que sais-je du marqueur PRIVATE16 ?').status_code==201
 process(q);own=receipt(q,'private-alice16');assert own.status_code==200 and 'PRIVATE16' in own.text
 assert receipt(q,'private-alice16',q['bob']).status_code==404
 assert 'PRIVATE16' not in q['bob'].get(q['pb']+'/contributions').text
 n=len(q['actions']);own2=receipt(q,'private-alice16');assert own2.json()==own.json();assert len(q['actions'])==n
 assert q['submit']('wrong-private16',kind='private_question',text='Je frappe le gardien.').status_code==422
 assert q['submit']('unknown-type16',kind='secret_action').status_code==422

def test_ineligible_head_does_not_block_eligible_next_and_control(inbox):
 q=inbox;q['eligible']['actor-bob']=False
 assert q['submit']('waiting-bob16',who=q['bob'],headers=q['bh'],actor='actor-bob').status_code==201
 assert q['submit']('ready-alice16').status_code==201;process(q)
 assert receipt(q,'waiting-bob16',q['bob']).json()['status']=='waiting'
 assert receipt(q,'ready-alice16').json()['status']=='done'
 # Existing control paths still have no inbox head-of-line lock.
 r=q['c'].post(q['pb']+'/engine/api/play/sessions/native-a/roll',json={'actorId':'actor-a','formula':'1d20'},headers={**q['h'],'X-Command-Id':'existing-roll16','X-Expected-Revision':'2'});assert r.status_code==200
 q['eligible']['actor-bob']=True;process(q);assert receipt(q,'waiting-bob16',q['bob']).json()['status']=='done'

def test_lost_native_response_reconciles_without_second_dispatch(inbox):
 q=inbox;assert q['submit']().status_code==201;q['loss']['enabled']=True;process(q)
 r=receipt(q,'contribution-alice16');assert r.status_code==200 and r.json()['status']=='done' and 'reçu natif' in r.json()['reason']
 process(q);assert len(q['actions'])==1

def test_uncertain_without_receipt_is_never_resent_and_saturation_keeps_text(inbox,monkeypatch):
 q=inbox;assert q['submit']().status_code==201
 from beta import contribution_worker as w
 def dropped(*args,**kw):raise httpx.ReadTimeout('Synthetic unknown send')
 monkeypatch.setattr(q['api'],'call_party',dropped);process(q);process(q)
 assert receipt(q,'contribution-alice16').json()['status']=='uncertain' and not q['actions']
 for i in range(19):assert q['submit']('saturation16-'+str(i)).status_code==201
 full=q['submit']('saturation-rejected16',text='DRAFT MUST REMAIN16');assert full.status_code==429 and 'brouillon' in full.text
 with q['s'].db() as c:assert c.execute('SELECT count(*) FROM contributions').fetchone()[0]==20

def test_parallel_consumers_cannot_dispatch_one_contribution_twice(inbox):
 q=inbox;q['send_block']['enabled']=True;assert q['submit']().status_code==201
 with concurrent.futures.ThreadPoolExecutor(2) as pool:
  one=pool.submit(process,q);assert q['blocked'].wait(2)
  two=pool.submit(process,q);assert two.result(timeout=.8) is False
  q['release'].set();assert one.result(timeout=3)
 assert len(q['actions'])==1

def test_confirmed_native_rejection_is_decision_not_retry_or_global_block(inbox,monkeypatch):
 q=inbox;assert q['submit']().status_code==201
 original=q['api'].call_party
 monkeypatch.setattr(q['api'],'call_party',lambda *a,**k:httpx.Response(409,json={'detail':'stale session revision: explicit native refusal'}))
 process(q);assert receipt(q,'contribution-alice16').json()['status']=='needs_confirmation'
 with q['s'].db() as c:assert c.execute('SELECT status FROM party_operations WHERE command LIKE ?',('contribution-%',)).fetchone()[0]=='rejected'
 monkeypatch.setattr(q['api'],'call_party',original)
 assert q['submit']('new-confirmed-intention16').status_code==201;process(q)
 assert len(q['actions'])==1 and receipt(q,'new-confirmed-intention16').json()['status']=='done'

def test_crash_after_prepare_before_dispatch_can_continue_once(inbox,monkeypatch):
 q=inbox;assert q['submit']().status_code==201
 from beta.operations import Operation
 original=Operation.prepare
 def crash(op,plan):original(op,plan);raise SystemExit('Synthetic process exit before dispatch CAS')
 with monkeypatch.context() as patch:
  patch.setattr(Operation,'prepare',crash)
  with pytest.raises(SystemExit):process(q)
 assert not q['actions'] and receipt(q,'contribution-alice16').json()['status']=='received'
 process(q);process(q);assert len(q['actions'])==1 and receipt(q,'contribution-alice16').json()['status']=='done'

def test_restore_missing_binding_does_not_hide_received_receipt_or_reassign(inbox):
 q=inbox;r=q['submit']();assert r.status_code==201;first=r.json()
 with q['s'].db() as c:
  c.execute('UPDATE parties SET native=? WHERE id=?',('new-native',q['party']))
  c.execute("UPDATE participants SET actor='',seat='',cap='' WHERE party=? AND user=(SELECT id FROM users WHERE super=1)",(q['party'],))
  owner=c.execute('SELECT id FROM users WHERE super=1').fetchone()[0]
  c.execute('INSERT INTO participant_state VALUES (?,?,?)',(q['party'],owner,'awaiting_assignment'))
 r=receipt(q,'contribution-alice16');assert r.status_code==200 and r.json()['historicalBranch'] and r.json()['text']==first['text']
 replay=q['submit']();assert replay.status_code==201 and replay.json()['nativeCommandId']==first['nativeCommandId']
 assert q['submit']('new-after-restore16').status_code==409 and not q['actions']

def test_historical_receipt_exposes_only_authorized_player_text(inbox):
 q=inbox;q['view']();assert q['submit']('historical-result16').status_code==201
 result={'state':{'secret':'PRIVATE_NATIVE_STATE16'},'lastResolution':{'conversationBeat':{
  'gmText':'Le registre indique deux journées prévues et une accomplie.',
  'responderText':'Aster confirme la lecture du document.',
  'gmSource':'conversation_provider:fixture','responderSource':'conversation_provider:fixture',
  'privateDebug':'PRIVATE_NATIVE_DEBUG16'}},'providerPrompt':'PRIVATE_PROMPT16'}
 with q['s'].db() as c:
  c.execute("UPDATE contributions SET status='done',result=? WHERE id=?",(json.dumps(result,ensure_ascii=False),'historical-result16'))
  c.execute('UPDATE parties SET native=? WHERE id=?',('replacement-native',q['party']))
 own=receipt(q,'historical-result16');assert own.status_code==200
 body=own.json();assert body['historicalBranch'] is True
 assert body['result']['kind']=='scene_response' and body['result']['provenance']=='simulation'
 assert 'deux journées prévues' in body['result']['text'] and 'Aster confirme' in body['result']['text']
 assert 'PRIVATE_NATIVE_STATE16' not in own.text and 'PRIVATE_NATIVE_DEBUG16' not in own.text and 'PRIVATE_PROMPT16' not in own.text
 assert 'state' not in body['result'] and 'providerPrompt' not in body['result']
 # The browser reloads the authorized author's list, not only the detail endpoint.
 listed=q['c'].get(q['pb']+'/contributions');assert listed.status_code==200
 listed_row=next(row for row in listed.json()['contributions'] if row['id']=='historical-result16')
 assert listed_row['historicalBranch'] is True and listed_row['result']['text']==body['result']['text']
 assert receipt(q,'historical-result16',q['bob']).status_code==404
 assert 'Le registre indique deux journées' not in q['bob'].get(q['pb']+'/contributions').text
 assert q['actions']==[]
