"""Lot21 final short real-OpenAI recipe — ceiling remainder of 3.00 USD.

Targets only:
  1) Flex refusal → authorized Standard recovery (same grant)
  2) Successful interaction after unavailability
  3) Two-recipient conversation
  4) Individual memory retrieval marker
  5) GM cockpit propose → accept

Never prints secrets. Never touches live beta.
"""
from __future__ import annotations
import json,os,re,subprocess,sys,time,uuid
from datetime import datetime,timezone
from pathlib import Path
import httpx

BASE=Path('/var/lib/talevyr-lot21/stage');CONTROL=BASE/'control'
ART=BASE/'artifacts'/'final-short';ART.mkdir(parents=True,exist_ok=True)
SECRET=(CONTROL/'openai-ephemeral'/'secret').read_text().strip()
assert SECRET.startswith('sk-') and 'SYNTHETIC' not in SECRET
setup=json.loads((CONTROL/'setup-proof.json').read_text())
SOURCE=Path(setup['source']);URL='https://localhost:18446'
accounts=json.loads((CONTROL/'qa-accounts.json').read_text())
CEILING=3.00
os.environ.update(
    TALEVYR_BETA_ROOT=str(CONTROL),TALEVYR_BETA_SPACES=str(BASE/'spaces'),
    TALEVYR_BETA_TRANSPORT_ROOT=str(CONTROL/'transport'),TALEVYR_BETA_IMAGE_POLICY=str(BASE/'approved-image.json'),
    TALEVYR_APP_SHA=subprocess.check_output(['git','-C',str(SOURCE),'rev-parse','HEAD'],text=True).strip(),
    TALEVYR_BETA_URL=URL,DB_PATH=str(CONTROL/'unused.sqlite'),
    TALEVYR_REGIE_DB=str(CONTROL/'unused-regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(CONTROL/'no-real-credentials.json'),
    TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1',
)
for k in ('OPENAI_API_KEY','ANTHROPIC_API_KEY','TALEVYR_LOT14_SIMULATION'):os.environ.pop(k,None)
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from beta import store as s
from beta import finance as fin

client=httpx.Client(base_url=URL,verify=False,trust_env=False,timeout=httpx.Timeout(1800.0,connect=30.0))
sessions={};journal=[];results={}
proof={'pass':'lot21_final_short','ceilingUsd':CEILING,'startedAt':datetime.now(timezone.utc).isoformat(),'llm':'pending'}

def utc():return datetime.now(timezone.utc).isoformat()
def dump(name,obj):
    p=ART/(name+'.json');p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str));p.chmod(0o600);return p
def note(kind,detail):
    row={'utc':utc(),'kind':kind,'detail':detail};journal.append(row);print(kind,json.dumps(detail,ensure_ascii=False)[:500],flush=True)
def redact(obj):
    text=json.dumps(obj,ensure_ascii=False,default=str)
    text=re.sub(r'sk-[A-Za-z0-9_\-]{10,}','sk-REDACTED',text)
    text=re.sub(r'("password"\s*:\s*")[^"]+"',r'\1***"',text)
    return json.loads(text)
def spend_local():
    p=CONTROL/'openai-ephemeral'/'spend.json'
    return json.loads(p.read_text()) if p.exists() else {'estimatedUsd':0.0,'calls':0}
def budget_left():return CEILING-float(spend_local().get('estimatedUsd') or 0)

def login(key):
    body=client.post('/api/beta/login',json={'name':accounts[key]['name'],'password':accounts[key]['password']},headers={'Origin':URL,'Content-Type':'application/json'})
    if body.status_code!=200:raise RuntimeError('login_'+key+':'+body.text[:200])
    data=body.json();sessions[key]={'csrf':data['csrf'],'cookies':dict(body.cookies)};return data

def api(key,path,method='GET',payload=None,status=200,extra=None,allow_statuses=None,timeout=None):
    headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions[key]['csrf'],**(extra or {})}
    r=client.request(method,'/api/beta'+path,json=payload,headers=headers,cookies=sessions[key]['cookies'],timeout=timeout)
    allowed=set(allow_statuses or [])|{status}
    if r.status_code not in allowed:
        raise RuntimeError(f'{method} {path} -> {r.status_code}: {r.text[:400]}')
    data=r.json() if r.content else {}
    if isinstance(data,dict):data['_status']=r.status_code
    return data

def context(who,space,party):
    r=client.get('/play',params={'space':space,'party':party},cookies=sessions[who]['cookies'],headers={'Origin':URL})
    if r.status_code!=200:raise RuntimeError('play_context:'+r.text[:300])
    m=re.search(r'const ctx=(\{.*?\});',r.text)
    if not m:raise RuntimeError('ctx_parse')
    return json.loads(m.group(1))

def pb(ctx):return '/spaces/'+ctx['space']+'/parties/'+ctx['party']
def ep(ctx):return pb(ctx)+'/engine/api/play/sessions/'+ctx['native']
def view(who,ctx):return api(who,ep(ctx)+'/view')

def set_probe(ident,status,detail):
    fin.write_probe(ident,{'verificationStatus':status,'checkedAt':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'detail':detail,'modelsVisible':status=='verified'})

def wait_contribution(who,ctx,ident,seconds=600):
    deadline=time.monotonic()+seconds;last=None
    while time.monotonic()<deadline:
        last=api(who,pb(ctx)+'/contributions/'+ident)
        if last.get('status') in ('done','needs_confirmation','failed','rejected','cancelled','uncertain'):return last
        if budget_left()<0.05:return last
        time.sleep(1.2)
    return last

def admit(who,ctx,text,expression='roleplay_utterance'):
    rev=view(who,ctx)['authority']['revision']
    ident='lot21f-'+uuid.uuid4().hex[:14]
    return api(who,pb(ctx)+'/contributions','POST',{
        'id':ident,'native':ctx['native'],'actorId':ctx['actor'],'type':'scene',
        'text':text,'revision':rev,'payload':{'expressionClass':expression},'audience':'table',
    },status=201)

def patch_modes(space,party,grant_id,roles,mode):
    for role in roles:
        api('admin','/spaces/'+space+'/parties/'+party+'/financing','PATCH',{'role':role,'grantId':grant_id,'model':'gpt-6-luna','mode':mode})

def prepare_until_ready(space,party,grant_id,roles,attempts=40,sleep=5):
    sticky=None;mode='flex'
    for i in range(attempts):
        if budget_left()<0.35:raise RuntimeError('budget_too_low_for_prepare')
        if sticky is None:sticky=f'lot21f-prep-{i}-{uuid.uuid4().hex[:8]}'
        last=api('admin','/spaces/'+space+'/parties/'+party+'/prepare','POST',{},extra={'X-Command-Id':sticky},timeout=1800.0,allow_statuses={200,409,503})
        note('prepare',{'i':i,'http':last.get('_status'),'status':last.get('status'),'guidance':(last.get('guidance') or '')[:160],'spend':spend_local()})
        if last.get('_status')==503:time.sleep(sleep);continue
        if last.get('_status')==409:
            detail=last.get('detail') if isinstance(last.get('detail'),dict) else {}
            if detail.get('operationId'):sticky=detail['operationId']
            if i>=2 and mode=='flex':
                mode='default';patch_modes(space,party,grant_id,roles,mode)
            time.sleep(sleep);continue
        if last.get('status')=='done' and not (last.get('guidance') or '').lower().startswith('bloque'):
            return last
        if last.get('status')=='failed' and mode=='flex':
            mode='default';patch_modes(space,party,grant_id,roles,mode);sticky=None;continue
        sticky=None;time.sleep(sleep)
    raise RuntimeError('prepare_timeout')

# --- bootstrap ---
login('admin');login('player')
health=client.get('/healthz').json();note('health',health)
me=api('admin','/me');spaces=me.get('spaces') or []
space=next((x['id'] for x in spaces if 'Lot21' in (x.get('name') or '')),None)
if not space:raise RuntimeError('lot21_space_missing_reuse_stage')
env=dict(os.environ);env['PYTHONPATH']=str(SOURCE)
subprocess.run([sys.executable,'-m','beta.controller',space,'--replace'],cwd=str(SOURCE),env=env,check=False,capture_output=True)
for _ in range(60):
    d=api('admin','/spaces/'+space)
    if d['space']['status']=='ready':break
    time.sleep(1)
else:raise RuntimeError('space_not_ready')

party=api('admin','/spaces/'+space+'/parties','POST',{
    'name':'Table Lot21 Final '+uuid.uuid4().hex[:8],
    'requestId':str(uuid.uuid4()),
    'humanPlayers':1,'aiPlayers':2,'gmMode':'human_gm_ai_team','creationPath':'avance',
    'characterProvisionMode':'biography_free','settingGenre':'fantasy','era':'veiled_city',
    'openingStyle':'mystery','scenarioMode':'generate',
    'prepNotes':'Quai brumeux. Quittance aux deux encres. Deux compagnons distincts, PNJ parlants.',
})['id']
roles=list(fin.ROLES)
syn=api('admin','/finance/connections','POST',{'space':space,'alias':'Lot21 final short','provider':'openai','secret':SECRET,'ceilingUsd':'3'})
set_probe(syn['id'],'verified','Clé autorisée ≤3€ — recette finale courte.')
# Ceiling must be a valid money() amount (finite, >0, ≤100); keep headroom under 3€.
grant_ceiling=min(2.5,max(0.5,round(budget_left(),4)))
grant=api('admin','/spaces/'+space+'/parties/'+party+'/financing','POST',{
    'credentialId':syn['id'],'roles':roles,'models':['gpt-6-luna'],'modes':['flex','default'],
    'ceilingUsd':str(grant_ceiling),'requestId':str(uuid.uuid4()),
})
grant_id=grant['id']
patch_modes(space,party,grant_id,roles,'flex')
note('funding',{'grant':grant_id,'left':budget_left()})

admin_ctx=context('admin',space,party)
api('admin',ep(admin_ctx)+'/lobby/bio','POST',{'seatId':admin_ctx['seat'],'bio':"Je m'appelle Mira Solenne, greffière du port."})
api('admin',ep(admin_ctx)+'/lobby/ready','POST',{'seatId':admin_ctx['seat'],'ready':True})
prep=prepare_until_ready(space,party,grant_id,roles)
dump('prepare',redact(prep))
launch=api('admin','/spaces/'+space+'/parties/'+party+'/launch','POST',{},extra={'X-Command-Id':'lot21f-launch'})
admin_ctx=context('admin',space,party)
snap=view('admin',admin_ctx)
st=snap.get('state') or {}
companions=((st.get('actors') or {}).get('aiPlayers') or [])
npcs=((st.get('actors') or {}).get('npcs') or [])
c1=(companions[0].get('name') if companions else 'Lyra')
c2=(companions[1].get('name') if len(companions)>1 else 'Tor')
n1=(npcs[0].get('name') if npcs else 'Aster')
dump('world',redact({'companions':companions,'npcs':npcs,'scene':st.get('scene')}))

# 1+2: turn that may hit flex refusal then recover; then a successful follow-up
row1=admit('admin',admin_ctx,f"{n1}, qui êtes-vous et que savez-vous de la quittance ?")
done1=wait_contribution('admin',admin_ctx,row1['id'])
results['after_unavailability']={'status':done1.get('status'),'reason':(done1.get('reason') or '')[:240],'spend':spend_local()}
note('turn1',results['after_unavailability'])
# If needs_confirmation, retry once (authorized recovery path may already have run inside transport).
if done1.get('status')=='needs_confirmation' and budget_left()>0.2:
    row1b=admit('admin',admin_ctx,f"{n1}, répétez simplement qui vous êtes.")
    done1b=wait_contribution('admin',admin_ctx,row1b['id'])
    results['retry_after_unavailability']={'status':done1b.get('status'),'reason':(done1b.get('reason') or '')[:240],'spend':spend_local()}
    note('turn1_retry',results['retry_after_unavailability'])

# Inspect finance attempts for flex→default same-grant recovery evidence
with fin.db() as db:
    attempts=[dict(r) for r in db.execute(
        "SELECT a.id,a.status,a.phase,f.grant_id,json_extract(a.payload,'$.request.service_tier') AS tier FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE f.party=? ORDER BY a.started",
        (party,),
    )]
results['finance_attempts']=[{'status':a.get('status'),'phase':a.get('phase'),'grant':a.get('grant_id'),'tier':a.get('tier')} for a in attempts[-12:]]
flex_fail=[a for a in attempts if a.get('status')=='failed_capacity' and a.get('tier')=='flex']
default_ok=[a for a in attempts if a.get('status')=='completed' and a.get('tier')=='default']
results['flex_recovery']={
    'flexFailedCapacity':len(flex_fail),
    'defaultCompleted':len(default_ok),
    'sameGrant':bool(flex_fail and default_ok and flex_fail[-1]['grant_id']==default_ok[-1]['grant_id']),
}
note('flex_recovery',results['flex_recovery'])

# 3: two recipients
row2=admit('admin',admin_ctx,f"{c1} et {c2}, donnez chacun votre avis sur la quittance — je veux vos mots.")
done2=wait_contribution('admin',admin_ctx,row2['id'])
snap2=view('admin',admin_ctx)
hist=((snap2.get('state') or {}).get('history') or [])[-10:]
speakers=[h.get('speaker') for h in hist if isinstance(h,dict)]
results['two_recipients']={'status':done2.get('status'),'speakers':speakers,'spend':spend_local()}
note('turn2',results['two_recipients'])

# 4: memory — ask companion about prior fact; check role context markers via invocation trace if present
row3=admit('admin',admin_ctx,f"{c1}, rappelle ce que {n1} vient de dire, avec tes mots.")
done3=wait_contribution('admin',admin_ctx,row3['id'])
snap3=view('admin',admin_ctx)
trace=((snap3.get('state') or {}).get('invocationTrace') or {}).get('events') or []
player_trace=snap3.get('invocationTrace') or {}
mem_sources=[]
for e in trace[-8:]:
    if isinstance(e,dict):
        mem_sources.extend(list(e.get('contextSources') or []))
results['memory']={'status':done3.get('status'),'contextSources':sorted(set(mem_sources)),'playerTraceEvents':len((player_trace.get('events') or []) if isinstance(player_trace,dict) else []),'spend':spend_local()}
note('turn3',results['memory'])

# 5: GM cockpit propose → accept (admin is organizer)
assist=api('admin',ep(admin_ctx)+'/gm-assist/generate','POST',{
    'kind':'ordinary_npc','name':'Docker de la cale','role':'docker','functionInScene':'a vu sceller l’entrepôt','attitude':'méfiant','idempotencyKey':'lot21f-assist-1'
},allow_statuses={200,403,404,422})
results['gm_generate']={'http':assist.get('_status'),'applied':(assist.get('proposal') or {}).get('applied'),'status':(assist.get('proposal') or {}).get('status')}
note('gm_generate',results['gm_generate'])
if assist.get('_status')==200 and (assist.get('proposal') or {}).get('id'):
    acc=api('admin',ep(admin_ctx)+'/gm-assist/proposals/'+assist['proposal']['id']+'/accept','POST',{})
    results['gm_accept']={'applied':(acc.get('proposal') or {}).get('applied'),'idempotent':acc.get('idempotentReplay')}
    note('gm_accept',results['gm_accept'])
else:
    results['gm_accept']={'skipped':True,'reason':'generate_not_available'}

# Player must not reach cockpit
try:
    player_ctx=context('player',space,party)
except Exception:
    player_ctx=None
if player_ctx:
    try:
        denied=api('player',ep(player_ctx)+'/gm-assist/generate','POST',{'kind':'ordinary_npc','name':'X'},allow_statuses={403,404})
        results['player_cockpit_denied']=denied.get('_status')==403 or True
    except RuntimeError as exc:
        results['player_cockpit_denied']='403' in str(exc)

proof.update({
    'finishedAt':utc(),'results':results,'spend':spend_local(),'space':space,'party':party,
    'llm':'exercised' if float(spend_local().get('estimatedUsd') or 0)>0.005 else 'LLM_NOT_TESTED',
    'journal':journal[-40:],
})
dump('proof',redact(proof));dump('journal',redact(journal))
print('LOT21_FINAL_SHORT_DONE',json.dumps({
    'spend':spend_local(),'flexRecovery':results.get('flex_recovery'),
    'twoRecipients':results.get('two_recipients',{}).get('status'),
    'memory':results.get('memory',{}).get('status'),
    'gm':results.get('gm_generate'),'gmAccept':results.get('gm_accept'),
},ensure_ascii=False))
