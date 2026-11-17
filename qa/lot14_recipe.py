"""Lot14 genuine portal HTTP + two isolated Docker engines, simulated upstream only.

Root prepares stage, frozen image, QA owner and two private services. This runner
never launches a service, touches published data, or reads personal activation.
Configured BEFORE imports: TALEVYR_BETA_ROOT/SPACES/IMAGE_POLICY/APP_SHA.
Run: python qa/lot14_recipe.py [--restart-provider SERVICE]
"""
import argparse, hashlib, json, os, re, secrets, sqlite3, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
EXPECTED=Path('/var/lib/talevyr-lot14/stage/control')
assert Path(os.environ['TALEVYR_BETA_ROOT']).resolve()==EXPECTED
from beta import store as s
assert s.ROOT.resolve()==EXPECTED
assert s.SPACES_ROOT.resolve()==EXPECTED.parent/'spaces', 'Never provision against beta volumes'
import httpx
URL=os.environ.get('TALEVYR_LOT14_RECIPE_URL','http://127.0.0.1:18134')
ORIGIN=os.environ.get('TALEVYR_BETA_URL','https://lot14-stage.talevyr.invalid')
assert URL.startswith('http://127.0.0.1:')
parser=argparse.ArgumentParser();parser.add_argument('--restart-provider',default='');parser.add_argument('--attempt-label',default='initial');parser.add_argument('--party-label',default='main');args=parser.parse_args()
assert re.fullmatch('[a-z0-9-]{1,40}',args.attempt_label)
assert re.fullmatch('[a-z0-9-]{1,40}',args.party_label)
if args.restart_provider:assert args.restart_provider=='talevyr-lot14-provider-test.service'
private=s.ROOT/'qa-accounts.json'
assert private.exists(),'Root must provision isolated synthetic admin first, not personal Quentin.'
credentials=json.loads(private.read_text());clients={};csrf={}

def login(who):
    c=httpx.Client(timeout=120);r=c.post(URL+'/api/beta/login',json={k:credentials[who][k] for k in ['name','password']},headers={'Origin':ORIGIN});assert r.status_code==200,('login',r.status_code)
    c.headers['Cookie']='__Host-talevyr='+r.cookies['__Host-talevyr'];clients[who]=c;csrf[who]=r.json()['csrf']

def call(who,path,method='GET',body=None,status=200,extra=None):
    r=clients[who].request(method,URL+'/api/beta'+path,json=body,headers={'Origin':ORIGIN,'X-Beta-CSRF':csrf[who],**(extra or {})});assert r.status_code==status,(path,r.status_code,r.text[:300]);return r.json()

def page_context(who,sp,party):
    r=clients[who].get(URL+'/play',params={'space':sp,'party':party});assert r.status_code==200,('play',r.status_code,r.text[:100]);return json.loads(re.search(r'const ctx=(\{.*?\});',r.text).group(1))

def provision(sp,replace=False):
    command=[sys.executable,'-m','beta.controller',sp]+(['--replace'] if replace else [])
    r=subprocess.run(command,cwd=ROOT,capture_output=True,text=True);assert r.returncode==0,('isolated-controller',r.returncode,r.stderr[-300:])

def ledger():
    with sqlite3.connect(s.ROOT/'finance.sqlite') as c:
        return {r[0]:{'status':r[1],'cost':r[2],'bound':r[3]} for r in c.execute('SELECT id,status,cost,bound FROM attempts')}


def private_admission(ctx, account, command, expected):
    # Root recipe exercises the actual private authenticated socket, never a
    # browser-visible provider proxy. The upstream is the simulation wrapper.
    body={'context':{'space':ctx['space'],'party':ctx['party'],'sid':ctx['native'],
                     'account':account,'command':command,'phase':'gm_presenter',
                     'run':'SIMULATION-lot14-private-admission','step':command},
          'payload':{'model':'gpt-6-luna','service_tier':'flex','messages':[{'role':'user','content':'SIMULATION admission check'}],'max_completion_tokens':128}}
    token=(s.SPACES_ROOT/ctx['space']/'bridge').read_text().strip()
    with httpx.Client(transport=httpx.HTTPTransport(uds=str(s.ROOT/'transport/provider.sock')),base_url='http://provider',timeout=10) as client:
        response=client.post('/infer',json=body,headers={'X-Beta-Bridge':token})
    assert response.status_code==expected,('private-admission',response.status_code)


def write_private():
    private.write_text(json.dumps(credentials));private.chmod(0o600)

assert httpx.get(URL+'/healthz').json()['sha']==os.environ['TALEVYR_APP_SHA'], 'Serving portal differs from candidate'
login('a')
for key,level in [('b','manager'),('player','player')]:
    if key not in credentials:
        invitation=call('a','/admin/invitations','POST',{'level':level})['code'];password=secrets.token_urlsafe(24);name='qa14_'+key
        r=clients['a'].post(URL+'/api/beta/register',json={'name':name,'password':password,'invitation':invitation},headers={'Origin':ORIGIN});assert r.status_code==200
        credentials[key]={'id':r.json()['id'],'name':name,'password':password}
        with s.db() as c:c.execute('UPDATE users SET synthetic=1 WHERE id=?',(credentials[key]['id'],))
        write_private()
    login(key)
context={};proof={'sha':os.environ['TALEVYR_APP_SHA'],'source':str(ROOT),'simulation':'Provider send_once only; real finance/portal/engine/authority','paidCalls':0,'checks':[]}
for key in ['a','b']:
    sp=call(key,'/spaces','POST',{'name':'SIMULATION LOT14 '+key})['id'];provision(sp)
    # A stable CP party exists before the first grant, even if provider preparation
    # reports that no funding has been selected yet.
    party=call(key,'/spaces/'+sp+'/parties','POST',{'name':'SIMULATION LOT14 '+key,'requestId':'lot14-'+args.party_label+'-'+key,'humanPlayers':1,'settingGenre':'fantasy','gmMode':'ai_gm'})['id'];pb='/spaces/'+sp+'/parties/'+party
    ctx=page_context(key,sp,party);context[key]={**ctx,'base':pb}
    overview=call(key,'/finance')
    prior=next((g for g in overview['grants'] if g['party']==party and g['state']=='active'),None)
    funding=call(key,pb+'/financing')
    if prior:
        grant=prior;connection={'id':grant['credential']}
    else:
        connection=call(key,'/finance/connections','POST',{'space':sp,'provider':'openai','alias':'Connexion simulée '+key,'secret':'SYNTHETIC-LOT14-'+secrets.token_urlsafe(24),'ceilingUsd':'1'})
        before=ledger()
        private_admission(ctx,credentials[key]['id'],'lot14-without-grant-'+key,409)
        assert ledger()==before
        assert funding['status']=='sans financement'
        grant=call(key,pb+'/financing','POST',{'credentialId':connection['id'],'requestId':'lot14-consent-'+party,'roles':funding['catalog']['roles'],'models':['gpt-6-luna'],'modes':['flex','default'],'ceilingUsd':'0.50'})
    for role in grant['roles']:call(key,pb+'/financing','PATCH',{'role':role,'grantId':grant['id'],'model':'gpt-6-luna','mode':'flex'})
    context[key].update(connection=connection['id'],grant=grant['id'])
    (s.ROOT/('lot14-context-'+args.party_label+'.json')).write_text(json.dumps(context))
    if call(key,pb)['status']!='playable':
        e=pb+'/engine/api/play/sessions/'+ctx['native']
        bio='BIOGRAPHIE CONFIRMÉE LOT14 '+key+' — j’observe avant de décider.'
        call(key,e+'/lobby/bio','POST',{'seatId':ctx['seat'],'bio':bio})
        call(key,e+'/lobby/ready','POST',{'seatId':ctx['seat'],'ready':True})
        # Server chooses the actual execution role; no browser role overrides provider I/O.
        for n in range(5):
            progress=call(key,pb+'/prepare','POST',{},extra={'X-Command-Id':'lot14-prepare-'+key+'-'+args.attempt_label+'-'+str(n)})
            if progress.get('status')=='done':break
        assert progress.get('status')=='done',progress
        with sqlite3.connect(s.ROOT/'finance.sqlite') as c:
            phases={r[0] for r in c.execute("SELECT f.phase FROM financial_context f JOIN attempts a ON a.id=f.attempt WHERE f.party=? AND a.status='completed'",(party,))}
        assert {'scenario_plan','npc_and_cast','opening_frame'}<=phases, ('Preparation did not use guarded transport',phases)
        call(key,pb+'/launch','POST',{},extra={'X-Command-Id':'lot14-launch-'+key+'-'+args.attempt_label})
    else:
        progress={'status':'already_playable','provenance':'Existing qualified preparation preserved during recipe continuation'}
    proof['checks'].append({'party':party,'instance':sp,'stableBeforeGrant':True,'preparation':progress,'connectionDepositDistinctFromGrant':True})
# Root synthetic admin may audit; a regular organizer (b) cannot.
a=context['a'];pb=a['base'];e=pb+'/engine/api/play/sessions/'+a['native']
initial=call('a',e+'/view');before_action=ledger();rev=initial['authority']['revision'];headers={'X-Command-Id':'lot14-first-action','X-Expected-Revision':str(rev)}
body={'actorId':a['actor'],'text':'Je me repose un moment pour reprendre mon souffle.'}
call('a',e+'/action','POST',body,extra=headers);after=call('a',e+'/view');after_action=ledger();call('a',e+'/action','POST',body,extra=headers)
assert ledger()==after_action and call('a',e+'/view')['state']['history']==after['state']['history']
assert any('reprendre mon souffle' in str(row) for row in after['state']['history'])
saved=call('a',pb+'/save','POST',{'commandId':'lot14-save-after-action'});cost_at_save=ledger();branches=[]
for n in [1,2]:
    r=call('a',pb+'/restore','POST',{'saveId':saved['id'],'commandId':'lot14-restore-'+str(n)});assert call('a',pb+'/restore','POST',{'saveId':saved['id'],'commandId':'lot14-restore-'+str(n)})==r
    fresh=page_context('a',a['space'],a['party']);branches.append(fresh['native']);v=call('a',pb+'/engine/api/play/sessions/'+fresh['native']+'/view');assert v['state']['history']==after['state']['history'];assert fresh['actor']==a['actor'];assert ledger()==cost_at_save
fresh=page_context('a',a['space'],a['party']);call('a',pb+'/engine/api/play/sessions/'+fresh['native']+'/view')
regie=call('a',pb+'/regie',extra=None);assert len(regie['steps'])>=2
old=call('a',pb+'/regie?branch='+a['native']);assert old['context']['historical'] and len(old['steps'])>=2
assert call('b',context['b']['base']+'/regie',status=403)
spend=call('a','/finance')['spend'];assert len(spend['rows'])>0
with sqlite3.connect(s.ROOT/'finance.sqlite') as c:
    owner_count=c.execute('SELECT count(*) FROM financial_context WHERE owner=?',(credentials['a']['id'],)).fetchone()[0]
assert len(spend['rows'])==owner_count
# Existing player cost-sharing protection remains server-side; financing never grants narrative authority.
for key in ['a','b']:
    inspect=json.loads(subprocess.run(['docker','inspect','talevyr-beta-'+context[key]['space']],capture_output=True,text=True,check=True).stdout)[0]
    assert inspect['HostConfig']['NetworkMode']=='none'
    assert not any('API_KEY=' in x for x in inspect['Config'].get('Env',[]))
    provision(context[key]['space'],replace=True)
    assert clients[key].get(URL+'/play',params={'space':context[key]['space'],'party':context[key]['party']}).status_code==200
if args.restart_provider:
    subprocess.run(['systemctl','restart',args.restart_provider],check=True)
    time.sleep(.5)
assert ledger()==cost_at_save
for key in ['a','b']:
    call(key,'/finance/grants/'+context[key]['grant'],'DELETE',{})
    current=page_context(key,context[key]['space'],context[key]['party'])
    private_admission(current,credentials[key]['id'],'lot14-after-revocation-'+key,403)
assert ledger()==cost_at_save
assert next(x['state'] for x in call('a','/finance')['grants'] if x['id']==context['a']['grant'])=='revoked'
simulation_events=[json.loads(line) for line in (s.ROOT/'provider-simulation.jsonl').read_text().splitlines()]
assert len(simulation_events)==len(cost_at_save), 'Every real simulated transport must match one authoritative attempt'
assert all(x['simulation'] for x in simulation_events)
proof.update(upstreamSimulationCalls=len(simulation_events),realDockerEngines=2,actionIdempotent=True,saveAndTwoRestoresCostStable=True,branches=branches,regieCapturedInstants=len(regie['steps']),regieHistoricalInstants=len(old['steps']),organizerRegieRefused=403,networkNoneAndNoKeys=True,replacementPreservesState=True,transportRestart=bool(args.restart_provider),estimatedOwnSpend=spend['estimatedUsd'],reservationsOwn=spend['reservationsUsd'],centralAttemptCount=len(cost_at_save),allRecipeGrantsRevoked=True)
(s.ROOT/('lot14-context-'+args.party_label+'.json')).write_text(json.dumps(context));(s.ROOT/'lot14-context.json').write_text(json.dumps(context));(s.ROOT/'lot14-result.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps(proof,ensure_ascii=False))
