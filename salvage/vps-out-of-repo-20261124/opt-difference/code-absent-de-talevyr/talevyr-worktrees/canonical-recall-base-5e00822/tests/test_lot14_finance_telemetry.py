"""Existing durable outbox with simulated Chiasme failures; no external delivery."""
import json
from pathlib import Path
from test_lot14_finance import funded
from test_beta_13_1 import world
from test_beta_accounts import env


def complete(funded):
    w,f,key,g,ctx,payload=funded
    ident=f.reserve(ctx,payload)['id'];f.engage(ident)
    f.finish(ident,response={'model':'gpt-6-luna','service_tier':'flex','choices':[{'message':{'content':'PRIVATE-FICTION-MARKER Authorization: Bearer PRIVATE-HEADER-MARKER'}}],'usage':{'prompt_tokens':31,'completion_tokens':7},'_talevyr_simulation':True})
    return ident


def test_offline_retains_exact_authority_and_metadata_only_outbox(funded,monkeypatch):
    monkeypatch.delenv('CHIASME_AI_COST_QUEUE_PATH',raising=False)
    from beta import finance_telemetry as bridge
    ident=complete(funded)
    f=funded[1];before=f.spend(owner=funded[4]['account'])
    results=bridge.synchronize(flush=True,endpoint='https://simulated.invalid/ingest',write_token='SYNTHETIC-CHIASME',sender=lambda *a:(_ for _ in ()).throw(ConnectionError('offline')))
    assert len(results)==1 and results[0]['queued'] and results[0]['reason']=='ConnectionError'
    assert f.spend(owner=funded[4]['account'])==before
    queue=bridge.spool()/'ai_cost_queue.jsonl'
    rows=[json.loads(line) for line in queue.read_text().splitlines()]
    assert len(rows)==1 and rows[0]['schema_version']=='2'
    event=rows[0]['attempts'][0]
    assert event['attempt_id']==ident and event['meta']['finance']['party_id']==funded[4]['party']
    assert event['meta']['finance']['simulation'] is True
    text=''.join(p.read_text() for p in bridge.spool().glob('*') if p.is_file())
    assert 'PRIVATE-FICTION-MARKER' not in text and 'PRIVATE-HEADER-MARKER' not in text
    assert 'SYNTHETIC-CHIASME' not in text and 'synthetic-opaque-key-NOT-REAL' not in text
    assert 'prompt' not in event and 'response' not in event


def test_lost_ack_retry_reuses_batch_and_attempt_without_duplicate_expense(funded,monkeypatch):
    monkeypatch.delenv('CHIASME_AI_COST_QUEUE_PATH',raising=False)
    from beta import finance_telemetry as bridge
    ident=complete(funded);sent=[]
    def sender(endpoint,headers,body):
        value=json.loads(body);sent.append((headers['Idempotency-Key'],value))
        if len(sent)==1:raise TimeoutError('ACK lost after receiver storage')
        return 200,json.dumps({'ok':True,'kind':'run_batch','run_id':value['run_id'],'duplicated':True}).encode()
    before=funded[1].spend(owner=funded[4]['account'])
    first=bridge.synchronize(flush=True,endpoint='https://simulated.invalid/ingest',write_token='SYNTHETIC',sender=sender)
    second=bridge.synchronize(flush=True,endpoint='https://simulated.invalid/ingest',write_token='SYNTHETIC',sender=sender)
    third=bridge.synchronize(flush=True,endpoint='https://simulated.invalid/ingest',write_token='SYNTHETIC',sender=sender)
    assert first[0]['queued'] and second[0]['sent'] and second[0]['duplicated']
    assert third[0]['acknowledged'] and not third[0]['queued']
    assert len(sent)==2 and sent[0]==sent[1]
    assert sent[0][1]['attempts'][0]['attempt_id']==ident
    assert len(list(bridge.spool().glob('*.acked.json')))==1
    assert (bridge.spool()/'ai_cost_queue.jsonl').read_text()==''
    assert funded[1].spend(owner=funded[4]['account'])==before


def test_unknown_later_known_queues_same_attempt_once(funded,monkeypatch):
    monkeypatch.delenv('CHIASME_AI_COST_QUEUE_PATH',raising=False)
    from beta import finance_telemetry as bridge
    w,f,key,g,ctx,payload=funded
    ident=f.reserve(ctx,payload)['id'];f.engage(ident);f.finish(ident,error=TimeoutError('synthetic'))
    unknown=bridge.synchronize()
    assert unknown[0]['reason']=='usage_unknown_retained_locally'
    assert not list(bridge.spool().glob('*.pending.json')) if bridge.spool().exists() else True
    f.finish(ident,response={'model':'gpt-6-luna','service_tier':'flex','usage':{'prompt_tokens':15,'completion_tokens':2}})
    known=bridge.synchronize();again=bridge.synchronize()
    assert known==again and known[0]['queued']
    pending=list(bridge.spool().glob('*.pending.json'));assert len(pending)==1
    assert json.loads(pending[0].read_text())['events'][0]['attempt_id']==ident
    with f.db() as c:assert c.execute('SELECT count(*) FROM attempts').fetchone()[0]==1


def test_metadata_allowlist_drops_secret_arbitrary_keys():
    from qa.cost_telemetry import make_attempt_event,_to_chiasme_batch
    event=make_attempt_event(project='talevyr',runner_id='fixture',run_id='run',attempt_id='attempt',scenario='generic',role='gm_presenter',step_id='step',provider='openai',model='gpt-6-luna',mode='flex',status='completed',provider_request_id=None,usage=None,financial_meta={'currency':'USD','estimated_nusd':12,'prompt':'PRIVATE-FICTION','secret':'SECRET','owner_user_id':'Authorization: Bearer PRIVATE','branch_id':'00000000-0000-4000-8000-000000000001'})
    finance=event['financial_meta'];assert finance=={'currency':'USD','estimated_nusd':12,'branch_id':'00000000-0000-4000-8000-000000000001'}
    wire=_to_chiasme_batch({'events':[event],'run_id':'run'})
    assert wire['attempts'][0]['meta']['finance']==finance

def test_provider_validation_command_step_uses_stable_safe_reference(tmp_path,monkeypatch):
    from beta import store,finance,finance_telemetry
    monkeypatch.setattr(store,'ROOT',tmp_path)
    import json
    with finance.db() as c:
        c.execute("INSERT INTO attempts(id,run,step,sid,phase,status,bound,cost,started,payload) VALUES (?,?,?,?,?,?,?,?,?,?)",('safe-attempt','run','command:provider-validation','native','scenario_plan','completed',.01,.0001,'2026-11-17T00:00:00+00:00',json.dumps({'connectionAlias':'alias','request':{'model':'gpt-6-luna'},'response':{'service_tier':'flex'},'usage':{'prompt_tokens':2,'completion_tokens':1},'currency':'USD'})))
        c.execute('INSERT INTO financial_context(attempt,owner,space,party,native,credential,grant_id,cost_nusd,bound_nusd,command) VALUES (?,?,?,?,?,?,?,?,?,?)',('safe-attempt','owner','space','party','native','credential','grant',100000,10000000,'command'))
    result=finance_telemetry.queue_attempt('safe-attempt');assert result['queued']
    pending=json.loads(next(finance_telemetry.spool().glob('*.pending.json')).read_text())
    assert pending['events'][0]['step_id'].startswith('step-') and ':' not in pending['events'][0]['step_id']
    assert finance_telemetry.queue_attempt('safe-attempt')['run_id']==result['run_id']
