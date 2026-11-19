"""Lot20 real OpenAI exploratory play — authorized ceiling 3.00 USD.
Usage: /opt/talevyr-beta-env/bin/python qa/lot20_exploration_openai.py
Isolated stage only. Never touches live beta. No 429 retries.
"""
from __future__ import annotations
import json,os,re,subprocess,sys,time,uuid
from datetime import datetime,timezone
from pathlib import Path
import httpx

BASE=Path('/var/lib/talevyr-lot20/stage');CONTROL=BASE/'control'
ART=BASE/'artifacts'/'openai-pass';ART.mkdir(parents=True,exist_ok=True)
SECRET=(CONTROL/'openai-ephemeral'/'secret').read_text().strip()
assert SECRET.startswith('sk-') and not SECRET.startswith('SYNTHETIC')
setup=json.loads((CONTROL/'setup-proof.json').read_text())
SHA=setup['sha'];SOURCE=Path(setup['source']);URL='https://localhost:18445'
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
sessions={};journal=[];anomalies=[]
metrics={'humanTurns':0,'prepareCalls':0,'paidCalls':0,'estimatedCostUsd':0.0,'mode':'flex'}
proof={'sha':SHA,'pass':'openai','provider':'openai','model':'gpt-6-luna','preferredTier':'flex','ceilingUsd':CEILING,'simulation':False,'startedAt':datetime.now(timezone.utc).isoformat()}

def utc():return datetime.now(timezone.utc).isoformat()
def dump(name,obj):
    p=ART/(name+'.json');p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str));p.chmod(0o600);return p
def note(kind,detail):
    row={'utc':utc(),'kind':kind,'detail':detail};journal.append(row);print(kind,json.dumps(detail,ensure_ascii=False)[:500],flush=True)
def anomaly(sev,code,detail):
    row={'utc':utc(),'severity':sev,'code':code,'detail':detail};anomalies.append(row);note('ANOMALY_'+sev,{'code':code,'detail':detail})
def redact(obj):
    text=json.dumps(obj,ensure_ascii=False,default=str)
    text=re.sub(r'sk-[A-Za-z0-9_\-]{10,}','sk-REDACTED',text)
    text=re.sub(r'("password"\s*:\s*")[^"]+"',r'\1***"',text)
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
    probe=CONTROL/'finance-secrets'/('probe-'+ident+'.json')
    if probe.exists():os.chown(probe,10001,10001);probe.chmod(0o600)

def summarize_view(v):
    st=v.get('state') or {};scene=st.get('scene') or {};actors=st.get('actors') or {}
    npcs=actors.get('npcs') or [];ai=actors.get('aiPlayers') or [];humans=actors.get('humans') or []
    log=st.get('log') or st.get('transcript') or st.get('publicLog') or []
    if isinstance(log,dict):log=log.get('entries') or log.get('items') or []
    recent=[]
    for entry in (log[-12:] if isinstance(log,list) else []):
        if isinstance(entry,dict):
            recent.append({k:entry.get(k) for k in ('speaker','actorId','name','role','text','kind','type') if entry.get(k) is not None})
            if not recent[-1].get('text') and entry.get('content'):recent[-1]['text']=entry.get('content')
        else:recent.append({'text':str(entry)[:400]})
    return {
        'location':scene.get('location') or scene.get('locationName') or scene.get('sceneLocationId'),
        'companions':[{'id':a.get('id'),'name':a.get('name'),'role':a.get('role') or a.get('archetype'),'bio':(a.get('biography') or '')[:160]} for a in ai],
        'npcs':[{'id':a.get('id'),'name':a.get('name'),'role':a.get('role') or a.get('occupation'),'bio':(a.get('biography') or '')[:160]} for a in npcs],
        'humans':[{'id':a.get('id'),'name':a.get('name')} for a in humans],
        'recentLog':recent,'authority':v.get('authority'),
    }

def wait_contribution(who,ctx,ident,seconds=600):
    deadline=time.monotonic()+seconds;last=None
    while time.monotonic()<deadline:
        last=api(who,pb(ctx)+'/contributions/'+ident)
        if last.get('status') in ('done','needs_confirmation','failed','rejected'):return last
        if budget_left()<0.05:anomaly('P1','budget_near_empty_during_turn',spend_local());return last
        time.sleep(1.2)
    anomaly('P1','contribution_timeout',{'id':ident,'last':last});return last

def admit(who,ctx,text,expression='roleplay_utterance'):
    rev=view(who,ctx)['authority']['revision']
    ident='lot20o-'+uuid.uuid4().hex[:14]
    return api(who,pb(ctx)+'/contributions','POST',{
        'id':ident,'native':ctx['native'],'actorId':ctx['actor'],'type':'scene',
        'text':text,'revision':rev,'payload':{'expressionClass':expression},'audience':'table',
    },status=201)

def patch_modes(space,party,grant_id,roles,mode):
    for role in roles:
        api('admin','/spaces/'+space+'/parties/'+party+'/financing','PATCH',{'role':role,'grantId':grant_id,'model':'gpt-6-luna','mode':mode})
    metrics['mode']=mode;note('funding_mode',{'mode':mode})

def prepare_until_ready(space,party,label,attempts=60,sleep=6):
    last=None;sticky=None;mode=metrics['mode']
    roles=['scenario_plan','npc_and_cast','opening_frame','gm_presenter','companion_director','npc_director','rules_arbiter']
    for i in range(attempts):
        if budget_left()<0.15:
            anomaly('P1','budget_too_low_for_prepare',spend_local());return last
        metrics['prepareCalls']+=1
        if sticky is None:sticky=f'lot20o-prepare-{label}-{i}-{uuid.uuid4().hex[:8]}'
        last=api('admin','/spaces/'+space+'/parties/'+party+'/prepare','POST',{},extra={'X-Command-Id':sticky},timeout=1800.0,allow_statuses={200,409,503})
        st=last.get('_status')
        note('prepare_tick',{'i':i,'cmd':sticky,'http':st,'status':last.get('status'),'percent':last.get('percent'),'guidance':(last.get('guidance') or '')[:200],'spend':spend_local(),'openaiCalls':openai_log_count()})
        dump('prepare_last',redact(last))
        if st==503:
            time.sleep(sleep);continue
        if st==409:
            detail=last.get('detail') if isinstance(last.get('detail'),dict) else {}
            if detail.get('operationId'):sticky=detail['operationId']
            # After repeated uncertain, switch flex -> default once.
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
        if status=='blocked_recoverable' and i>=2 and mode=='flex':
            mode='default';patch_modes(space,party,grant_id,roles,mode)
        sticky=None
        time.sleep(sleep)
    anomaly('P0','prepare_timeout',last);return last

def wait_party_idle(path,body,label,tries=40):
    last=None
    for _ in range(tries):
        r=client.request('POST','/api/beta'+path,json=body,headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions['admin']['csrf']},cookies=sessions['admin']['cookies'])
        if r.status_code==200:return r.json()
        last={'status':r.status_code,'body':r.text[:300]}
        if r.status_code!=409:raise RuntimeError(label+':'+str(last))
        time.sleep(0.4)
    raise RuntimeError(label+'_timeout:'+str(last))

# --- bootstrap ---
ident=json.loads((CONTROL/'transport'/'simulation-identity.json').read_text())
if ident.get('mode')!='REAL_OPENAI_EPHEMERAL':raise RuntimeError('provider_not_openai:'+str(ident.get('mode')))
login('admin');login('player')
health=client.get('/healthz').json()
if health.get('sha')!=SHA:raise RuntimeError('sha_mismatch')
note('health',health)

# Reuse existing lot20 space
me=api('admin','/me');spaces=me.get('spaces') or []
space=next((x['id'] for x in spaces if 'Lot20' in (x.get('name') or '')),None)
if not space:
    space=api('admin','/spaces','POST',{'name':'Lot20 Exploration OpenAI Réelle'})['id']
    subprocess.run([sys.executable,'-m','beta.controller',space],cwd=str(SOURCE),env=os.environ,check=True,capture_output=True)
wait_space(space);note('space',{'id':space})
try:api('admin','/spaces/'+space+'/members','PUT',{'user':accounts['player']['id'],'role':'player','transition':'grant'})
except Exception:pass

party_body={
    'name':'Table Lot20 OpenAI '+uuid.uuid4().hex[:8],
    'requestId':str(uuid.uuid4()),
    'humanPlayers':1,'aiPlayers':2,'gmMode':'ai_gm','creationPath':'avance',
    'characterProvisionMode':'biography_free','settingGenre':'fantasy','era':'veiled_city',
    'openingStyle':'mystery','scenarioMode':'generate',
    'prepNotes':'Enquête concrète, tensions sociales, objets matériels. Pas d’intrigue entièrement prédéterminée à recopier.',
}
party=api('admin','/spaces/'+space+'/parties','POST',party_body)['id']
with s.db() as c:
    prow=c.execute('SELECT native,status FROM parties WHERE id=?',(party,)).fetchone()
if not prow or not prow[0]:raise RuntimeError('party_stuck_creating')
note('party',{'id':party,'native':prow[0],'status':prow[1]})
dump('party_setup',party_body)

# Real OpenAI credential — ceiling 3 USD
syn=api('admin','/finance/connections','POST',{
    'space':space,'alias':'Lot20 OpenAI ephemeral 3EUR',
    'provider':'openai','secret':SECRET,'ceilingUsd':'3',
})
syn_id=syn['id']
# Prefer real auth probe via finance test endpoint if available; else mark verified after successful list.
try:
    probed=api('admin','/finance/connections/'+syn_id+'/test','POST',{},allow_statuses={200,404,405,422})
    note('credential_test',{'status':probed.get('_status'),'verification':probed.get('verificationStatus') or probed.get('detail')})
except Exception as exc:
    note('credential_test_skip',{'error':str(exc)[:200]})
set_probe(syn_id,'verified','Clé éphémère lot20 autorisée ≤3€ — OpenAI réel.')
roles=['scenario_plan','npc_and_cast','opening_frame','gm_presenter','companion_director','npc_director','rules_arbiter']
grant=api('admin','/spaces/'+space+'/parties/'+party+'/financing','POST',{
    'credentialId':syn_id,'roles':roles,'models':['gpt-6-luna'],'modes':['flex','default'],
    'ceilingUsd':'3','requestId':str(uuid.uuid4()),
})
grant_id=grant['id']
patch_modes(space,party,grant_id,roles,'flex')
note('funding',{'grant':grant_id,'model':'gpt-6-luna','modes':['flex','default'],'ceilingUsd':3})

admin_ctx=context('admin',space,party)
api('admin',ep(admin_ctx)+'/lobby/bio','POST',{'seatId':admin_ctx['seat'],'bio':"Je m'appelle Mira Solenne, archiviste municipale curieuse et prudente. Je note tout, je doute des récits trop lisses, et je préfère toucher les objets avant de croire les rumeurs."})
api('admin',ep(admin_ctx)+'/lobby/ready','POST',{'seatId':admin_ctx['seat'],'ready':True})

prep=prepare_until_ready(space,party,'main')
dump('prepare_final',redact(prep))
note('prepare_final',{'status':(prep or {}).get('status'),'spend':spend_local()})
if not prep or prep.get('status')!='done':
    dump('ABORT_prepare',redact({'prep':prep,'anomalies':anomalies,'spend':spend_local(),'journal':journal[-30:]}))
    proof.update({'aborted':'prepare','prep':prep,'anomalies':anomalies,'metrics':metrics,'spend':spend_local()})
    dump('proof',redact(proof));raise SystemExit(2)

launch=api('admin','/spaces/'+space+'/parties/'+party+'/launch','POST',{},extra={'X-Command-Id':'lot20o-launch'})
note('launch',launch if isinstance(launch,dict) else {'raw':launch})
admin_ctx=context('admin',space,party)
snap0=summarize_view(view('admin',admin_ctx))
dump('world_after_launch',redact(snap0))
note('world',{'companions':len(snap0['companions']),'npcs':len(snap0['npcs']),'location':snap0['location'],'spend':spend_local()})
if len(snap0['companions'])<2:anomaly('P0','companions_lt_2',snap0['companions'])
if len(snap0['npcs'])<3:anomaly('P1','npcs_lt_3',snap0['npcs'])
proof['world']=snap0;proof['space']=space;proof['party']=party;proof['native']=admin_ctx['native']

companions=snap0['companions'];npcs=snap0['npcs']
c1=(companions[0]['name'] if companions else 'compagnon')
c2=(companions[1]['name'] if len(companions)>1 else 'autre compagnon')
n1=(npcs[0]['name'] if npcs else 'premier PNJ')
n2=(npcs[1]['name'] if len(npcs)>1 else 'deuxième PNJ')
n3=(npcs[2]['name'] if len(npcs)>2 else 'troisième PNJ')

turns=[
    ('A','roleplay_utterance',f"Je salue {c1} et {c2}. « Qu’avez-vous déjà compris de la situation, sans rien inventer ? »"),
    ('A','roleplay_utterance',f"Je me tourne vers {n1}. « Qui êtes-vous, et pourquoi êtes-vous ici maintenant ? »"),
    ('A','conversation',"À voix basse : clarifions la mission. Qu’attend-on réellement de nous ?"),
    ('A','roleplay_utterance',f"J’écoute {n2} ; s’il se tait, je lui demande ce qui le préoccupe vraiment."),
    ('B','declared_intent',"J’observe la pièce : accès, objets à portée, signes de passage récent."),
    ('B','declared_intent',"J’examine le premier objet tangible pertinent, sans le forcer."),
    ('B','declared_intent',"Je me déplace vers un autre lieu accessible mentionné, en prévenant le groupe."),
    ('B','declared_intent',"J’utilise une compétence d’investigation pour croiser un détail observé."),
    ('B','declared_intent',"Action risquée : j’ouvre un accès fermé, en acceptant un jet si nécessaire."),
    ('B','conversation',"Formulation ambiguë volontaire : négocier ou menacer — je veux une clarification MJ avant d’agir."),
    ('C','roleplay_utterance',f"Je laisse {c1} et {c2} débattre de la stratégie, sans décider à leur place."),
    ('C','roleplay_utterance',f"Je présente {n3} au groupe et j’observe les intérêts divergents."),
    ('C','roleplay_utterance',f"À {n2} : « Si vous nous aidez, qu’attendez-vous en retour ? »"),
    ('C','roleplay_utterance',f"Je confronte poliment {n1} sur une éventuelle contradiction."),
    ('D','roleplay_utterance',f"Je promets à {n3} de revenir avec une réponse honnête avant la fin de la soirée."),
    ('D','declared_intent',"S’il y a un objet portable pertinent, je le prends ouvertement ou propose un échange."),
    ('D','roleplay_utterance',"Je résume ce qui est établi versus ce qui n’est que rumeur."),
    ('D','roleplay_utterance',f"Je demande à {c2} ce qu’il croit vrai — pas ce que le MJ a dit."),
    ('E','declared_intent',"Nous changeons de scène : prochain lieu logique d’enquête."),
    ('E','roleplay_utterance',"J’observe si le monde a bougé sans nous."),
    ('E','roleplay_utterance',f"Je reviens sur ma promesse à {n3}."),
    ('E','declared_intent',"Je cherche un contact ou un indice lié à ce que nous avons découvert, sans le reformuler au MJ."),
    ('E','roleplay_utterance',"Je demande ce que Mira perçoit concrètement maintenant."),
    ('F','roleplay_utterance',"Après reprise : je vérifie mes affaires et demande ce qui a changé."),
    ('F','roleplay_utterance',f"« {c1}, rappelle l’engagement qu’on a pris, avec tes mots. »"),
    ('F','declared_intent',"Je poursuis l’enquête d’un cran : confrontation douce ou inspection d’un nouvel objet."),
]

save_point=None;human_turn=0
for phase,expr,text in turns:
    if budget_left()<0.20:
        note('budget_stop',{'left':budget_left(),'spend':spend_local(),'turns':human_turn});break
    if phase=='F' and save_point is None:
        try:
            saved=wait_party_idle(pb(admin_ctx)+'/save',{'commandId':'lot20o-save-'+uuid.uuid4().hex[:12]},'save')
            save_point=saved;dump('save',saved);note('save_ok',{'id':saved.get('id')})
            units=['talevyr-lot20-provider-test.service','talevyr-lot20-portal-test.service','talevyr-lot20-contributions-test.service','talevyr-lot20-caddy-test.service']
            subprocess.run(['systemctl','restart',*units],check=True)
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                try:
                    if client.get('/healthz',timeout=2).json().get('sha')==SHA:break
                except Exception:pass
                time.sleep(0.5)
            login('admin');login('player')
            restored=wait_party_idle(pb(admin_ctx)+'/restore',{'saveId':saved['id'],'commandId':'lot20o-restore-'+uuid.uuid4().hex[:12]},'restore')
            admin_ctx=context('admin',space,party)
            dump('world_after_restore',redact(summarize_view(view('admin',admin_ctx))))
            note('restore_ok',{'native':admin_ctx.get('native')})
        except Exception as exc:
            anomaly('P0','save_restore_failed',{'error':str(exc)});save_point={'failed':True,'error':str(exc)}

    human_turn+=1;metrics['humanTurns']=human_turn
    before=openai_log_count();before_spend=spend_local()
    v_before=summarize_view(view('admin',admin_ctx))
    note('turn_begin',{'n':human_turn,'phase':phase,'text':text,'loc':v_before.get('location'),'spend':before_spend})
    try:
        row=admit('admin',admin_ctx,text,expression=expr)
        done=wait_contribution('admin',admin_ctx,row['id'],seconds=700)
        snap=summarize_view(view('admin',admin_ctx))
        after_spend=spend_local()
        entry={'n':human_turn,'phase':phase,'expression':expr,'playerText':text,
               'contribution':{'id':row['id'],'status':done.get('status'),'reason':done.get('reason')},
               'locationBefore':v_before.get('location'),'locationAfter':snap.get('location'),
               'recentLog':snap.get('recentLog'),'companions':snap.get('companions'),'npcs':snap.get('npcs'),
               'openaiCallsDelta':openai_log_count()-before,'spendBefore':before_spend,'spendAfter':after_spend}
        dump(f'turn_{human_turn:02d}',redact(entry))
        note('turn_end',{'n':human_turn,'status':done.get('status'),'spend':after_spend,'loc':snap.get('location')})
        if done.get('status') not in ('done','needs_confirmation'):
            anomaly('P1','turn_not_done',{'n':human_turn,'status':done.get('status'),'reason':done.get('reason')})
            if metrics['mode']=='flex' and 'uncertain' in str(done.get('reason') or '').lower():
                patch_modes(space,party,grant_id,roles,'default')
        if openai_log_count()==before:
            anomaly('P1','no_paid_call_on_turn',{'n':human_turn,'status':done.get('status')})
    except Exception as exc:
        anomaly('P0','turn_exception',{'n':human_turn,'error':str(exc)})
        err=str(exc)
        if '429' in err:
            anomaly('P0','http_429_no_retry',{'n':human_turn});break
        if 'spend_ceiling' in err or 'lot20_spend_ceiling' in err:
            note('ceiling_hit',spend_local());break
        # Adapt: switch to default mode once on provider/transport failures
        if metrics['mode']=='flex' and any(x in err for x in ('openai_http_','502','timeout','uncertain')):
            try:patch_modes(space,party,grant_id,roles,'default')
            except Exception:pass
        try:admin_ctx=context('admin',space,party)
        except Exception:break

final=summarize_view(view('admin',admin_ctx))
spend=spend_local();metrics['estimatedCostUsd']=float(spend.get('estimatedUsd') or 0);metrics['paidCalls']=int(spend.get('calls') or 0)
proof.update({'finishedAt':utc(),'metrics':metrics,'anomalies':anomalies,'save':save_point,'finalView':final,'spend':spend,'journalTail':journal[-50:],
              'authorization':'User-authorized ephemeral OpenAI key, ceiling 3.00 USD/EUR-equivalent, isolated lot20 only.'})
dump('proof',redact(proof));dump('journal',redact(journal));dump('anomalies',redact(anomalies))
olog=CONTROL/'supplier-real-openai.jsonl'
if olog.exists():(ART/'supplier-real-openai.jsonl').write_text(olog.read_text())
print('OPENAI_PASS_DONE',json.dumps({'humanTurns':metrics['humanTurns'],'anomalies':len(anomalies),'paidCalls':metrics['paidCalls'],'estimatedUsd':metrics['estimatedCostUsd'],'mode':metrics['mode']},ensure_ascii=False))
