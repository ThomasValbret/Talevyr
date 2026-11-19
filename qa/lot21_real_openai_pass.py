"""Lot21 authorized real-OpenAI narrative pass — ceiling 3.00 USD, isolated stage.
Usage: /opt/talevyr-beta-env/bin/python qa/lot21_real_openai_pass.py
Never prints secrets. Never touches live beta.
"""
from __future__ import annotations
import json,os,re,subprocess,sys,time,uuid
from datetime import datetime,timezone
from pathlib import Path
import httpx

BASE=Path('/var/lib/talevyr-lot21/stage');CONTROL=BASE/'control'
ART=BASE/'artifacts'/'openai-pass';ART.mkdir(parents=True,exist_ok=True)
SECRET=(CONTROL/'openai-ephemeral'/'secret').read_text().strip()
assert SECRET.startswith('sk-') and 'SYNTHETIC' not in SECRET
setup=json.loads((CONTROL/'setup-proof.json').read_text())
SHA=setup['sha'];SOURCE=Path(setup['source']);URL='https://localhost:18446'
accounts=json.loads((CONTROL/'qa-accounts.json').read_text())
CEILING=3.00
os.environ.update(
    TALEVYR_BETA_ROOT=str(CONTROL),TALEVYR_BETA_SPACES=str(BASE/'spaces'),
    TALEVYR_BETA_TRANSPORT_ROOT=str(CONTROL/'transport'),TALEVYR_BETA_IMAGE_POLICY=str(BASE/'approved-image.json'),
    TALEVYR_APP_SHA=SHA,TALEVYR_BETA_URL=URL,DB_PATH=str(CONTROL/'unused.sqlite'),
    TALEVYR_REGIE_DB=str(CONTROL/'unused-regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(CONTROL/'no-real-credentials.json'),
    TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1',
)
for k in ('OPENAI_API_KEY','ANTHROPIC_API_KEY','TALEVYR_LOT14_SIMULATION'):os.environ.pop(k,None)
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from beta import store as s
from beta import finance as fin

client=httpx.Client(base_url=URL,verify=False,trust_env=False,timeout=httpx.Timeout(1800.0,connect=30.0))
sessions={};journal=[];anomalies=[];role_proofs=[]
metrics={'humanTurns':0,'prepareCalls':0,'paidCalls':0,'estimatedCostUsd':0.0,'mode':'flex'}
proof={'sha':SHA,'pass':'lot21_openai_narrative','provider':'openai','model':'gpt-6-luna','preferredTier':'flex','ceilingUsd':CEILING,'authorizedHours':24,'simulation':False,'startedAt':datetime.now(timezone.utc).isoformat(),'lot':21}

def utc():return datetime.now(timezone.utc).isoformat()
def dump(name,obj):
    p=ART/(name+'.json');p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str));p.chmod(0o600);return p
def note(kind,detail):
    row={'utc':utc(),'kind':kind,'detail':detail};journal.append(row);print(kind,json.dumps(detail,ensure_ascii=False)[:600],flush=True)
def anomaly(sev,code,detail):
    row={'utc':utc(),'severity':sev,'code':code,'detail':detail};anomalies.append(row);note('ANOMALY_'+sev,{'code':code,'detail':detail})
def redact(obj):
    text=json.dumps(obj,ensure_ascii=False,default=str)
    text=re.sub(r'sk-[A-Za-z0-9_\-]{10,}','sk-REDACTED',text)
    text=re.sub(r'("password"\s*:\s*")[^"]+"',r'\1***"',text)
    text=re.sub(r'("secret"\s*:\s*")[^"]+"',r'\1***"',text)
    return json.loads(text)
def spend_local():
    p=CONTROL/'openai-ephemeral'/'spend.json'
    return json.loads(p.read_text()) if p.exists() else {'estimatedUsd':0.0,'calls':0}
def openai_log_count():
    log=CONTROL/'supplier-real-openai.jsonl'
    return sum(1 for _ in log.open()) if log.exists() else 0
def budget_left():
    return CEILING-float(spend_local().get('estimatedUsd') or 0)

def login(key):
    body=client.post('/api/beta/login',json={'name':accounts[key]['name'],'password':accounts[key]['password']},headers={'Origin':URL,'Content-Type':'application/json'})
    if body.status_code!=200:raise RuntimeError('login_'+key+':'+body.text[:200])
    data=body.json();sessions[key]={'csrf':data['csrf'],'cookies':dict(body.cookies)};return data

def api(key,path,method='GET',payload=None,status=200,extra=None,allow_statuses=None,timeout=None):
    headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions[key]['csrf'],**(extra or {})}
    r=client.request(method,'/api/beta'+path,json=payload,headers=headers,cookies=sessions[key]['cookies'],timeout=timeout)
    allowed=set(allow_statuses or [])|{status}
    if r.status_code not in allowed:
        anomaly('P0' if r.status_code>=500 else 'P1','http_'+str(r.status_code),{'path':path,'body':r.text[:600]})
        raise RuntimeError(f'{method} {path} -> {r.status_code}: {r.text[:400]}')
    data=r.json() if r.content else {}
    if isinstance(data,dict):data['_status']=r.status_code
    return data

def wait_space(space,timeout=120):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        d=api('admin','/spaces/'+space)
        if d['space']['status']=='ready':return d
        if d['space']['status']=='failed':raise RuntimeError('space_failed')
        time.sleep(1)
    raise RuntimeError('space_timeout')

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

def history_rows(st):
    hist=st.get('history') or []
    out=[]
    for entry in hist[-20:] if isinstance(hist,list) else []:
        if not isinstance(entry,dict):continue
        out.append({k:entry.get(k) for k in ('speaker','type','text','source') if entry.get(k) is not None})
        if out[-1].get('text'):out[-1]['text']=str(out[-1]['text'])[:500]
    return out

def summarize_view(v):
    st=v.get('state') or {};scene=st.get('scene') or {};actors=st.get('actors') or {}
    npcs=actors.get('npcs') or [];ai=actors.get('aiPlayers') or [];humans=actors.get('humans') or []
    return {
        'location':scene.get('location') or scene.get('locationName'),
        'objective':scene.get('objective'),
        'danger':scene.get('danger'),
        'companions':[{'id':a.get('id'),'name':a.get('name'),'role':a.get('role')} for a in ai],
        'npcs':[{'id':a.get('id'),'name':a.get('name'),'role':a.get('role'),'importance':a.get('actorImportance') or ((a.get('ordinaryNpc') or {}).get('simulationTier'))} for a in npcs],
        'humans':[{'id':a.get('id'),'name':a.get('name')} for a in humans],
        'history':history_rows(st),
        'invocationTrace':((st.get('invocationTrace') or {}).get('events') or [])[-12:],
        'authority':v.get('authority'),
    }

def wait_contribution(who,ctx,ident,seconds=700):
    deadline=time.monotonic()+seconds;last=None
    while time.monotonic()<deadline:
        last=api(who,pb(ctx)+'/contributions/'+ident)
        if last.get('status') in ('done','needs_confirmation','failed','rejected','cancelled'):return last
        if budget_left()<0.05:anomaly('P1','budget_near_empty_during_turn',spend_local());return last
        time.sleep(1.2)
    anomaly('P1','contribution_timeout',{'id':ident,'last':last});return last

def admit(who,ctx,text,expression='roleplay_utterance'):
    rev=view(who,ctx)['authority']['revision']
    ident='lot21-'+uuid.uuid4().hex[:14]
    return api(who,pb(ctx)+'/contributions','POST',{
        'id':ident,'native':ctx['native'],'actorId':ctx['actor'],'type':'scene',
        'text':text,'revision':rev,'payload':{'expressionClass':expression},'audience':'table',
    },status=201)

def patch_modes(space,party,grant_id,roles,mode):
    for role in roles:
        api('admin','/spaces/'+space+'/parties/'+party+'/financing','PATCH',{'role':role,'grantId':grant_id,'model':'gpt-6-luna','mode':mode})
    metrics['mode']=mode;note('funding_mode',{'mode':mode})

def prepare_until_ready(space,party,label,attempts=50,sleep=6):
    last=None;sticky=None;mode=metrics['mode']
    roles=['scenario_plan','npc_and_cast','opening_frame','gm_presenter','companion_director','npc_director','rules_arbiter']
    for i in range(attempts):
        if budget_left()<0.20:
            anomaly('P1','budget_too_low_for_prepare',spend_local());return last
        metrics['prepareCalls']+=1
        if sticky is None:sticky=f'lot21-prepare-{label}-{i}-{uuid.uuid4().hex[:8]}'
        last=api('admin','/spaces/'+space+'/parties/'+party+'/prepare','POST',{},extra={'X-Command-Id':sticky},timeout=1800.0,allow_statuses={200,409,503})
        st=last.get('_status')
        note('prepare_tick',{'i':i,'http':st,'status':last.get('status'),'percent':last.get('percent'),'guidance':(last.get('guidance') or '')[:180],'spend':spend_local(),'calls':openai_log_count()})
        dump('prepare_last',redact(last))
        if st==503:
            time.sleep(sleep);continue
        if st==409:
            detail=last.get('detail') if isinstance(last.get('detail'),dict) else {}
            if detail.get('operationId'):sticky=detail['operationId']
            if i>=3 and mode=='flex':
                mode='default';patch_modes(space,party,grant_id,roles,mode)
            time.sleep(sleep);continue
        status=last.get('status')
        if status=='done' and not (last.get('guidance') or '').lower().startswith('bloque'):
            return last
        if status=='failed':
            anomaly('P0','prepare_failed',last)
            if mode=='flex':
                mode='default';patch_modes(space,party,grant_id,roles,mode);sticky=None;continue
            return last
        sticky=None
        time.sleep(sleep)
    anomaly('P0','prepare_timeout',last);return last

def capture_role_differentiation(snap,label):
    events=snap.get('invocationTrace') or []
    roles=sorted({str(e.get('executedRole') or e.get('requestedRole') or '') for e in events if isinstance(e,dict)})
    builders=sorted({str(e.get('contextBuilder') or '') for e in events if isinstance(e,dict) and e.get('contextBuilder')})
    row={'label':label,'rolesSeen':roles,'contextBuilders':builders,'eventCount':len(events),'sample':events[-4:]}
    role_proofs.append(row);note('role_diff',{'label':label,'roles':roles,'builders':builders})
    return row

# --- bootstrap ---
ident=json.loads((CONTROL/'transport'/'simulation-identity.json').read_text())
if ident.get('mode')!='REAL_OPENAI_EPHEMERAL':raise RuntimeError('provider_not_openai:'+str(ident.get('mode')))
login('admin');login('player')
health=client.get('/healthz').json()
if health.get('sha')!=SHA:raise RuntimeError('sha_mismatch:'+str(health))
note('health',health)

me=api('admin','/me');spaces=me.get('spaces') or []
space=next((x['id'] for x in spaces if 'Lot21' in (x.get('name') or '')),None)
if not space:
    space=api('admin','/spaces','POST',{'name':'Lot21 Exploration OpenAI'})['id']
    env=dict(os.environ);env['PYTHONPATH']=str(SOURCE)
    subprocess.run([sys.executable,'-m','beta.controller',space,'--replace'],cwd=str(SOURCE),env=env,check=True,capture_output=True)
else:
    # Ensure engine is up on the pre-provisioned isolated space.
    env=dict(os.environ);env['PYTHONPATH']=str(SOURCE)
    subprocess.run([sys.executable,'-m','beta.controller',space,'--replace'],cwd=str(SOURCE),env=env,check=False,capture_output=True)
wait_space(space);note('space',{'id':space})
try:api('admin','/spaces/'+space+'/members','PUT',{'user':accounts['player']['id'],'role':'player','transition':'grant'})
except Exception:pass

party_body={
    'name':'Table Lot21 Narrative '+uuid.uuid4().hex[:8],
    'requestId':str(uuid.uuid4()),
    'humanPlayers':1,'aiPlayers':2,'gmMode':'ai_gm','creationPath':'avance',
    'characterProvisionMode':'biography_free','settingGenre':'fantasy','era':'veiled_city',
    'openingStyle':'mystery','scenarioMode':'generate',
    'prepNotes':'Port fluvial sous brume. Une quittance aux deux encres manque. Tensions commerciales, un entrepôt scellé, des dockers méfiants. Génération riche, personnages distincts, PNJ ordinaires possibles.',
}
party=api('admin','/spaces/'+space+'/parties','POST',party_body)['id']
with s.db() as c:
    prow=c.execute('SELECT native,status FROM parties WHERE id=?',(party,)).fetchone()
if not prow or not prow[0]:raise RuntimeError('party_stuck_creating:'+str(prow))
note('party',{'id':party,'native':prow[0],'status':prow[1]})
dump('party_setup',party_body)

syn=api('admin','/finance/connections','POST',{
    'space':space,'alias':'Lot21 OpenAI ephemeral 3EUR',
    'provider':'openai','secret':SECRET,'ceilingUsd':'3',
})
syn_id=syn['id']
set_probe(syn_id,'verified','Clé éphémère lot21 autorisée ≤3€ / 24h — OpenAI réel.')
roles=['scenario_plan','npc_and_cast','opening_frame','gm_presenter','companion_director','npc_director','rules_arbiter']
grant=api('admin','/spaces/'+space+'/parties/'+party+'/financing','POST',{
    'credentialId':syn_id,'roles':roles,'models':['gpt-6-luna'],'modes':['flex','default'],
    'ceilingUsd':'3','requestId':str(uuid.uuid4()),
})
grant_id=grant['id']
patch_modes(space,party,grant_id,roles,'flex')
note('funding',{'grant':grant_id,'ceilingUsd':3,'roles':roles})

admin_ctx=context('admin',space,party)
api('admin',ep(admin_ctx)+'/lobby/bio','POST',{'seatId':admin_ctx['seat'],'bio':"Je m'appelle Mira Solenne, greffière du port. Je note les quittances, je me méfie des histoires trop nettes, et je préfère voir les cachets avant de croire."})
api('admin',ep(admin_ctx)+'/lobby/ready','POST',{'seatId':admin_ctx['seat'],'ready':True})

prep=prepare_until_ready(space,party,'main')
dump('prepare_final',redact(prep))
if not prep or prep.get('status')!='done':
    dump('ABORT_prepare',redact({'prep':prep,'anomalies':anomalies,'spend':spend_local()}))
    proof.update({'aborted':'prepare','prep':prep,'anomalies':anomalies,'metrics':metrics,'spend':spend_local()})
    dump('proof',redact(proof));raise SystemExit(2)

launch=api('admin','/spaces/'+space+'/parties/'+party+'/launch','POST',{},extra={'X-Command-Id':'lot21-launch'})
note('launch',launch if isinstance(launch,dict) else {'raw':launch})
admin_ctx=context('admin',space,party)
snap0=summarize_view(view('admin',admin_ctx))
dump('world_after_launch',redact(snap0))
capture_role_differentiation(snap0,'after_launch')
if len(snap0['companions'])<2:anomaly('P0','companions_lt_2',snap0['companions'])
if len(snap0['npcs'])<2:anomaly('P1','npcs_lt_2',snap0['npcs'])
proof['world']=snap0;proof['space']=space;proof['party']=party;proof['native']=admin_ctx['native']

companions=snap0['companions'];npcs=snap0['npcs']
c1=(companions[0]['name'] if companions else 'compagnon')
c2=(companions[1]['name'] if len(companions)>1 else 'autre compagnon')
n1=(npcs[0]['name'] if npcs else 'premier PNJ')
n2=(npcs[1]['name'] if len(npcs)>1 else 'deuxième PNJ')

# Experience C sample: human-assist ordinary NPC spawn via engine route if available
try:
    assist=api('admin',ep(admin_ctx)+'/gm-assist/generate','POST',{
        'kind':'ordinary_npc','name':'Docker à la cale','role':'docker','functionInScene':'a vu sceller l’entrepôt','attitude':'méfiant'
    },allow_statuses={200,404,405,422})
    note('assist_ordinary_npc',{'status':assist.get('_status'),'applied':(assist.get('proposal') or {}).get('applied'),'actor':((assist.get('proposal') or {}).get('actor') or {}).get('name')})
    dump('assist_ordinary_npc',redact(assist))
except Exception as exc:
    note('assist_ordinary_npc_skip',{'error':str(exc)[:200]})

turns=[
    ('A','roleplay_utterance',f"{c1}, qu’as-tu déjà compris de la quittance manquante, sans inventer ?"),
    ('A','roleplay_utterance',f"Je salue {n1}. « Qui êtes-vous, et pourquoi êtes-vous ici maintenant ? »"),
    ('A','roleplay_utterance',f"{c1} et {c2}, donnez chacun votre avis — je veux vos mots, pas un résumé du MJ."),
    ('B','roleplay_utterance',"À voix basse, je négocie : nous cherchons la quittance aux deux encres. Que coûterait une confidence utile ?"),
    ('B','declared_intent',"J’observe le quai : accès, scellés, traces de passage récent, sans forcer."),
    ('B','declared_intent',"Je me dirige vers l’entrepôt mentionné, en prévenant le groupe."),
    ('C','roleplay_utterance',"Je m’adresse au docker ou à un passant : avez-vous vu sceller cet entrepôt, et par qui ?"),
    ('C','roleplay_utterance',f"{c2}, prends une initiative si tu juges qu’on perd du temps — je ne décide pas à ta place."),
    ('C','roleplay_utterance',f"À {n2} : « Si vous nous aidez, qu’attendez-vous en retour ? »"),
    ('D','declared_intent',"J’examine un détail tangible (cachet, corde, registre) trouvé sur place."),
    ('D','roleplay_utterance',"Je résume ce qui est établi versus ce qui n’est que rumeur."),
    ('D','roleplay_utterance',f"{c1}, rappelle ce que {n1} nous a dit, avec tes mots."),
    ('E','declared_intent',"Nous changeons de scène : prochain lieu logique lié à la quittance."),
    ('E','roleplay_utterance',"Je vérifie si le monde a bougé sans nous — rumeurs, scellés, absence."),
    ('E','roleplay_utterance',"Je rappelle un fait antérieur de notre conversation et j’en demande la conséquence concrète maintenant."),
    ('E','roleplay_utterance',f"Je confronte poliment {n1} sur une éventuelle contradiction."),
]

human_turn=0
for phase,expr,text in turns:
    if budget_left()<0.25:
        note('budget_stop',{'left':budget_left(),'spend':spend_local(),'turns':human_turn});break
    human_turn+=1;metrics['humanTurns']=human_turn
    before=openai_log_count();before_spend=spend_local()
    v_before=summarize_view(view('admin',admin_ctx))
    note('turn_begin',{'n':human_turn,'phase':phase,'text':text,'loc':v_before.get('location'),'spend':before_spend})
    try:
        row=admit('admin',admin_ctx,text,expression=expr)
        done=wait_contribution('admin',admin_ctx,row['id'],seconds=700)
        snap=summarize_view(view('admin',admin_ctx))
        after_spend=spend_local()
        diff=capture_role_differentiation(snap,f'turn_{human_turn:02d}')
        speakers=[h.get('speaker') for h in (snap.get('history') or [])[-8:]]
        entry={'n':human_turn,'phase':phase,'expression':expr,'playerText':text,
               'contribution':{'id':row['id'],'status':done.get('status'),'reason':done.get('reason')},
               'locationBefore':v_before.get('location'),'locationAfter':snap.get('location'),
               'history':snap.get('history'),'speakers':speakers,
               'companions':snap.get('companions'),'npcs':snap.get('npcs'),
               'roleDiff':diff,'openaiCallsDelta':openai_log_count()-before,
               'spendBefore':before_spend,'spendAfter':after_spend}
        dump(f'turn_{human_turn:02d}',redact(entry))
        note('turn_end',{'n':human_turn,'status':done.get('status'),'spend':after_spend,'speakers':speakers[-6:],'roles':diff.get('rolesSeen')})
        if done.get('status') not in ('done','needs_confirmation'):
            anomaly('P1','turn_not_done',{'n':human_turn,'status':done.get('status'),'reason':done.get('reason')})
        if openai_log_count()==before:
            anomaly('P1','no_paid_call_on_turn',{'n':human_turn,'status':done.get('status')})
    except Exception as exc:
        anomaly('P0','turn_exception',{'n':human_turn,'error':str(exc)[:400]})
        err=str(exc)
        if '429' in err:
            anomaly('P0','http_429_no_retry',{'n':human_turn});break
        if 'spend_ceiling' in err or 'lot21_spend_ceiling' in err:
            note('ceiling_hit',spend_local());break
        if metrics['mode']=='flex' and any(x in err for x in ('openai_http_','502','timeout','uncertain')):
            try:patch_modes(space,party,grant_id,roles,'default')
            except Exception:pass
        try:admin_ctx=context('admin',space,party)
        except Exception:break

final=summarize_view(view('admin',admin_ctx))
spend=spend_local();metrics['estimatedCostUsd']=float(spend.get('estimatedUsd') or 0);metrics['paidCalls']=int(spend.get('calls') or 0)
# Experience A proof: more than one executed role across the pass when addressees were named
all_roles=sorted({r for row in role_proofs for r in (row.get('rolesSeen') or []) if r})
proof.update({
    'finishedAt':utc(),'metrics':metrics,'anomalies':anomalies,'finalView':final,'spend':spend,
    'roleProofs':role_proofs,'rolesObservedAcrossPass':all_roles,
    'experienceA':{'singleProvider':True,'rolesObserved':all_roles,'contextBuildersObserved':sorted({b for row in role_proofs for b in (row.get('contextBuilders') or []) if b})},
    'experienceB':'partial_single_key_only — share pool APIs exist; second distinct OpenAI key not provided',
    'experienceC':'ordinary_npc assist attempted when route available',
    'authorization':'User-authorized ephemeral OpenAI key, ceiling 3.00, 24h, isolated lot21 only.',
    'journalTail':journal[-60:],
})
dump('proof',redact(proof));dump('journal',redact(journal));dump('anomalies',redact(anomalies));dump('role_proofs',redact(role_proofs))
olog=CONTROL/'supplier-real-openai.jsonl'
if olog.exists():(ART/'supplier-real-openai.jsonl').write_text(olog.read_text());(ART/'supplier-real-openai.jsonl').chmod(0o600)
print('LOT21_OPENAI_PASS_DONE',json.dumps({'humanTurns':metrics['humanTurns'],'anomalies':len(anomalies),'paidCalls':metrics['paidCalls'],'estimatedUsd':metrics['estimatedCostUsd'],'roles':all_roles,'mode':metrics['mode']},ensure_ascii=False))
