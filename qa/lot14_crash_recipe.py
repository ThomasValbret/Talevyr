"""Actual stage transport crash and cross-instance availability; upstream SIMULATED.

Only the named isolated provider unit may be stopped/restarted. Run once after
root freezes this recipe with the qualified stage. No production paths or keys.
"""
import concurrent.futures,datetime,json,os,re,secrets,sqlite3,subprocess,sys,time,uuid
from pathlib import Path
import httpx
SOURCE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(SOURCE))
ROOT=Path('/var/lib/talevyr-lot14/stage/control');SPACES=ROOT.parent/'spaces'
assert Path(os.environ['TALEVYR_BETA_ROOT']).resolve()==ROOT
assert Path(os.environ['TALEVYR_BETA_SPACES']).resolve()==SPACES
UNIT='talevyr-lot14-provider-test.service';URL='http://127.0.0.1:18134'
ORIGIN=os.environ['TALEVYR_BETA_URL'];assert ORIGIN in {'https://lot14-stage.talevyr.invalid','https://localhost:18434'}
credentials=json.loads((ROOT/'qa-accounts.json').read_text())
parties=json.loads((ROOT/'lot14-context.json').read_text())
assert not (ROOT/'lot14-crash-result.json').exists(),'Completed crash recipe retained; do not repeat mutations.'
assert not any((ROOT/x).exists() for x in ['hold-next','held-entered','hold-release']),'Another hold fixture may be active; preserve it.'
assert httpx.get(URL+'/healthz').json()['sha']==os.environ['TALEVYR_APP_SHA']
clients={};heads={};ctx={};grants={};commands={};proof={'sha':os.environ['TALEVYR_APP_SHA'],'source':str(SOURCE),'simulation':'Upstream only; genuine portal, two Docker engines, finance and game handlers','paidCalls':0,'startedUtc':datetime.datetime.now(datetime.timezone.utc).isoformat()}

def db():
    c=sqlite3.connect('file:'+str(ROOT/'finance.sqlite')+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;return c

def rows(command=None):
    with db() as c:
        q='SELECT a.id,a.status,a.cost,a.bound,f.cost_nusd,f.bound_nusd,f.context,a.payload FROM attempts a JOIN financial_context f ON f.attempt=a.id'
        return [dict(r) for r in c.execute(q+(' WHERE f.command=?' if command else ''),(command,) if command else ())]

def api(who,path,method='GET',body=None,extra=None):
    r=clients[who].request(method,URL+'/api/beta'+path,json=body,headers={**heads[who],**(extra or {})})
    assert r.status_code==200,(path,r.status_code,r.text[:200]);return r.json()

def context(who):
    p=parties[who]
    r=clients[who].get(URL+'/play',params={'space':p['space'],'party':p['party']});assert r.status_code==200
    return json.loads(re.search(r'const ctx=(\{.*?\});',r.text).group(1))

def base(who):return '/spaces/'+ctx[who]['space']+'/parties/'+ctx[who]['party']
def engine(who):return base(who)+'/engine/api/play/sessions/'+ctx[who]['native']
def count_sends():return len((ROOT/'provider-simulation.jsonl').read_text().splitlines())
def pid():return int(subprocess.check_output(['systemctl','show',UNIT,'--property=MainPID','--value'],text=True))

for who in ['a','b']:
    assert credentials[who]['name'].startswith('qa'), 'Only synthetic QA identities'
    client=httpx.Client(timeout=120);login=client.post(URL+'/api/beta/login',json={k:credentials[who][k] for k in ['name','password']},headers={'Origin':ORIGIN});assert login.status_code==200
    client.headers['Cookie']='__Host-talevyr='+login.cookies['__Host-talevyr'];clients[who]=client;heads[who]={'Origin':ORIGIN,'X-Beta-CSRF':login.json()['csrf']};ctx[who]=context(who)
    connection=api(who,'/finance/connections','POST',{'space':ctx[who]['space'],'provider':'openai','alias':'SIMULATION reprise après crash '+who,'secret':'SYNTHETIC-LOT14-'+secrets.token_urlsafe(24),'ceilingUsd':'0.05'})
    roles=api(who,base(who)+'/financing')['catalog']['roles']
    grant=api(who,base(who)+'/financing','POST',{'credentialId':connection['id'],'requestId':'lot14-crash-consent-'+uuid.uuid4().hex,'roles':roles,'models':['gpt-6-luna'],'modes':['flex'],'ceilingUsd':'0.05'});grants[who]=grant['id']
    for role in roles:api(who,base(who)+'/financing','PATCH',{'role':role,'grantId':grant['id'],'model':'gpt-6-luna','mode':'flex'})
    commands[who]='lot14-crash-'+who+'-'+uuid.uuid4().hex

state={'context':ctx,'grant':grants,'command':commands,'paidCalls':0};(ROOT/'lot14-crash-private.json').write_text(json.dumps(state));(ROOT/'lot14-crash-private.json').chmod(0o600)
view_a=api('a',engine('a')+'/view');rev=view_a['authority']['revision']
body={'actorId':ctx['a']['actor'],'text':'Je demande ce que les habitants ont constaté près du signal, puis j’écoute leur réponse sans décider pour eux.'}
command_headers={'X-Command-Id':commands['a'],'X-Expected-Revision':str(rev)}
old_pid=pid();assert old_pid>0
(ROOT/'hold-next').write_text('SIMULATION protected crash boundary')
started=time.monotonic();pool=concurrent.futures.ThreadPoolExecutor(1)
future=pool.submit(clients['a'].post,URL+'/api/beta'+engine('a')+'/action',json=body,headers={**heads['a'],**command_headers})
crashed=False
try:
    deadline=time.monotonic()+35
    while not (ROOT/'held-entered').exists() and time.monotonic()<deadline:
        if future.done():raise AssertionError(('Action returned before provider hold',future.result().status_code))
        time.sleep(.05)
    assert (ROOT/'held-entered').exists(),'No upstream invocation reached; do not manufacture a financial attempt.'
    held=rows(commands['a']);engaged=[r for r in held if r['status']=='engaged' and r['cost_nusd'] is None]
    assert len(engaged)==1
    original=engaged[0];assert original['bound_nusd']>0
    proof['engagedBeforeCrash']={k:original[k] for k in ['id','status','cost_nusd','bound_nusd']}
    assert json.loads(original['payload']).get('simulation') is True
    assert not future.done()
    # While A is awaiting its real private transport, another real engine and
    # account paths remain available. No SQLite writer lock spans the wait.
    ticks={}
    tick=time.monotonic();assert clients['b'].get(URL+'/api/beta/me').status_code==200;ticks['portalSeconds']=time.monotonic()-tick
    tick=time.monotonic();api('b','/preferences','PATCH',{'language':'fr'});ticks['preferencesSeconds']=time.monotonic()-tick
    view_b=api('b',engine('b')+'/view');tick=time.monotonic()
    response_b=clients['b'].post(URL+'/api/beta'+engine('b')+'/action',json={'actorId':ctx['b']['actor'],'text':'Je me repose quelques instants puis demande si les habitants souhaitent expliquer ce qui est arrivé.'},headers={**heads['b'],'X-Command-Id':commands['b'],'X-Expected-Revision':str(view_b['authority']['revision'])})
    ticks['otherInstanceContributionSeconds']=time.monotonic()-tick
    assert response_b.status_code==200,('B action',response_b.status_code)
    assert max(ticks.values())<5 and not future.done(), 'Availability checked relative to A still deliberately held'
    proof['whileAHeld']=ticks;proof['otherInstanceContributionStatus']=response_b.status_code
    b_rows=rows(commands['b']);assert any(r['status']=='completed' for r in b_rows)
    proof['otherInstanceAttempts']=[{k:r[k] for k in ['id','status','cost_nusd','bound_nusd']} for r in b_rows]
    # Exact owned unit only. Graceful stop gets a brief chance; force stops the
    # deliberately blocked own fixture, preserving the committed engagement.
    subprocess.run(['systemctl','stop','--no-block',UNIT],check=True)
    deadline=time.monotonic()+2
    while pid() and time.monotonic()<deadline:time.sleep(.05)
    if pid():subprocess.run(['systemctl','kill','--kill-whom=all','--signal=SIGKILL',UNIT],check=True)
    subprocess.run(['systemctl','stop',UNIT],check=True);crashed=True
    after_stop=next(r for r in rows(commands['a']) if r['id']==original['id'])
    assert after_stop['status']=='engaged' and after_stop['cost_nusd'] is None and after_stop['bound_nusd']==original['bound_nusd']
    proof['retainedAfterStop']={k:after_stop[k] for k in ['id','status','cost_nusd','bound_nusd']}
    subprocess.run(['systemctl','start',UNIT],check=True)
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
        try:
            identity=json.loads((ROOT/'transport/simulation-identity.json').read_text())
            if identity['pid']==pid() and identity['pid']!=old_pid:break
        except (OSError,ValueError):pass
        time.sleep(.05)
    assert identity['pid']==pid() and pid()!=old_pid
    proof['transportRestart']={'beforePid':old_pid,'afterPid':pid(),'actualProcessChanged':True}
    first=future.result(timeout=40)
    # Same admitted private request: no re-send after uncertainty. Private bridge
    # is consumed only in this root recipe, never placed into the exported proof.
    original_payload=json.loads(original['payload'])
    with httpx.Client(transport=httpx.HTTPTransport(uds=str(ROOT/'transport/provider.sock')),base_url='http://provider',timeout=5) as transport:
        before_repeat=count_sends();before_ids={r['id'] for r in rows()}
        repeated=transport.post('/infer',json={'context':json.loads(original['context']),'payload':original_payload['request']},headers={'X-Beta-Bridge':(SPACES/ctx['a']['space']/'bridge').read_text().strip()})
    assert repeated.status_code==409 and count_sends()==before_repeat and {r['id'] for r in rows()}==before_ids
    proof['privateReplay']={'status':409,'newTransports':0,'newAttempts':0}
    before_ids={r['id'] for r in rows()};before_repeat=count_sends()
    replay=clients['a'].post(URL+'/api/beta'+engine('a')+'/action',json=body,headers={**heads['a'],**command_headers})
    assert replay.status_code in [first.status_code,409] and count_sends()==before_repeat and {r['id'] for r in rows()}==before_ids
    proof['normalCommandReplay']={'firstStatus':first.status_code,'repeatStatus':replay.status_code,'newAttempts':0,'newTransports':0,'commandId':commands['a']}
    for who in ['a','b']:api(who,'/finance/grants/'+grants[who],'DELETE',{})
    final=next(r for r in rows(commands['a']) if r['id']==original['id'])
    assert final['cost_nusd'] is None and final['bound_nusd']==original['bound_nusd'] and final['status'] in ['engaged','uncertain']
    proof.update(reservationAfterRevocation={k:final[k] for k in ['id','status','cost_nusd','bound_nusd']},allNewGrantsRevoked=True,heldSeconds=time.monotonic()-started,endedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),result='passed')
except Exception as exc:
    proof.update(result='failed',errorType=type(exc).__name__,endedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    (ROOT/'lot14-crash-failure.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
    # Only this recipe's two synthetic grants are revoked; existing grants and
    # every outstanding engagement remain untouched.
    for who in ['a','b']:
        try:api(who,'/finance/grants/'+grants[who],'DELETE',{})
        except Exception:pass
    raise
finally:
    if not future.done() and not crashed:(ROOT/'hold-release').write_text('Release own fixture after recipe error')
    pool.shutdown(wait=False)
    for marker in ['hold-next','held-entered','hold-release']:
        source=ROOT/marker
        if source.exists():source.rename(ROOT/('lot14-crash-'+marker))
(ROOT/'lot14-crash-result.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps(proof,ensure_ascii=False))
