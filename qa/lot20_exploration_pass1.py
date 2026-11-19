"""Lot20 pass 1 — real local Ollama exploratory play on isolated stage.
Usage: /opt/talevyr-beta-env/bin/python qa/lot20_exploration_pass1.py
No live beta mutation. No paid remote provider. No simulation fixture.
"""
from __future__ import annotations
import json,os,re,secrets,subprocess,sys,time,uuid
from datetime import datetime,timezone
from pathlib import Path
import httpx

BASE=Path('/var/lib/talevyr-lot20/stage');CONTROL=BASE/'control'
ART=BASE/'artifacts'/'pass1';ART.mkdir(parents=True,exist_ok=True)
setup=json.loads((CONTROL/'setup-proof.json').read_text())
SHA=setup['sha'];SOURCE=Path(setup['source']);URL='https://localhost:18445'
accounts=json.loads((CONTROL/'qa-accounts.json').read_text())
assert setup.get('simulation') is False and setup.get('realProvider')=='ollama_local'
assert not os.environ.get('TALEVYR_LOT14_SIMULATION')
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
sessions={}
journal=[];anomalies=[];metrics={'humanTurns':0,'gmTurns':0,'companionTurns':0,'npcTurns':0,'prepareCalls':0,'ollamaCalls':0,'estimatedCostUsd':None,'unknownCosts':True}
proof={'sha':SHA,'pass':1,'provider':'ollama_local','model':'qwen3:8b','simulation':False,'paidRemoteCalls':0,'startedAt':datetime.now(timezone.utc).isoformat()}

def utc():return datetime.now(timezone.utc).isoformat()
def dump(name,obj):
    p=ART/(name+'.json');p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str));p.chmod(0o600);return p
def note(kind,detail):
    row={'utc':utc(),'kind':kind,'detail':detail};journal.append(row);print(kind,json.dumps(detail,ensure_ascii=False)[:400],flush=True)
def anomaly(sev,code,detail):
    row={'utc':utc(),'severity':sev,'code':code,'detail':detail};anomalies.append(row);note('ANOMALY_'+sev,{'code':code,'detail':detail})

def login(key):
    body=client.post('/api/beta/login',json={'name':accounts[key]['name'],'password':accounts[key]['password']},headers={'Origin':URL,'Content-Type':'application/json'})
    if body.status_code!=200:raise RuntimeError('login_'+key+':'+body.text[:300])
    data=body.json();sessions[key]={'csrf':data['csrf'],'cookies':dict(body.cookies)};return data

def api(key,path,method='GET',payload=None,status=200,extra=None,timeout=None,allow_statuses=None):
    headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions[key]['csrf'],**(extra or {})}
    r=client.request(method,'/api/beta'+path,json=payload,headers=headers,cookies=sessions[key]['cookies'],timeout=timeout)
    allowed=set(allow_statuses or [])|({status} if status is not None else set())
    if r.status_code not in allowed:
        anomaly('P0' if r.status_code>=500 else 'P1','http_'+str(r.status_code),{'path':path,'body':r.text[:800]})
        raise RuntimeError(f'{method} {path} -> {r.status_code}: {r.text[:500]}')
    if not r.content:return {'_status':r.status_code}
    try:
        data=r.json()
    except Exception:
        return {'_status':r.status_code,'_text':r.text[:500]}
    if isinstance(data,dict):data['_status']=r.status_code
    return data

def wait_space(space,timeout=180):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        d=api('admin','/spaces/'+space)
        if d['space']['status']=='ready':return d
        if d['space']['status']=='failed':raise RuntimeError('space_failed:'+str(d['space'].get('error')))
        time.sleep(1)
    raise RuntimeError('space_ready_timeout')

def context(who,space,party):
    r=client.get('/play',params={'space':space,'party':party},cookies=sessions[who]['cookies'],headers={'Origin':URL})
    if r.status_code!=200:raise RuntimeError('play_context:'+r.text[:300])
    m=re.search(r'const ctx=(\{.*?\});',r.text)
    if not m:raise RuntimeError('play_ctx_parse')
    return json.loads(m.group(1))

def pb(ctx):return '/spaces/'+ctx['space']+'/parties/'+ctx['party']
def ep(ctx):return pb(ctx)+'/engine/api/play/sessions/'+ctx['native']
def view(who,ctx):return api(who,ep(ctx)+'/view')

def set_probe(ident,status,detail):
    fin.write_probe(ident,{'verificationStatus':status,'checkedAt':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'detail':detail,'modelsVisible':status=='verified'})
    # keep readable by portal user
    probe=CONTROL/'finance-secrets'/('probe-'+ident+'.json')
    if probe.exists():
        os.chown(probe,10001,10001);probe.chmod(0o600)

def ollama_log_count():
    log=CONTROL/'supplier-real-ollama.jsonl'
    if not log.exists():return 0
    return sum(1 for _ in log.open())

def finance_snapshot():
    try:
        rows=api('admin','/finance/attempts') if False else None
    except Exception:
        rows=None
    # Prefer direct sqlite read for completeness
    import sqlite3
    out=[]
    db=CONTROL/'finance.sqlite'
    if not db.exists():return out
    with sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True) as c:
        c.row_factory=sqlite3.Row
        for r in c.execute('SELECT a.id,a.phase,a.status,a.bound,a.cost,a.started,a.ended,f.space,f.party FROM attempts a LEFT JOIN financial_context f ON a.id=f.attempt ORDER BY a.started'):
            out.append(dict(r))
    return out

def summarize_view(v):
    st=v.get('state') or {}
    scene=st.get('scene') or {}
    actors=st.get('actors') or {}
    loc=scene.get('location') or scene.get('locationName') or scene.get('sceneLocationId')
    npcs=actors.get('npcs') or actors.get('npc') or []
    ai=actors.get('aiPlayers') or []
    humans=actors.get('humans') or []
    log=st.get('log') or st.get('transcript') or st.get('publicLog') or []
    if isinstance(log,dict):log=log.get('entries') or log.get('items') or []
    recent=[]
    for entry in (log[-12:] if isinstance(log,list) else []):
        if isinstance(entry,dict):
            recent.append({k:entry.get(k) for k in ('speaker','actorId','name','role','text','kind','type','visibility') if k in entry or entry.get(k)})
            if not recent[-1].get('text') and entry.get('content'):recent[-1]['text']=entry.get('content')
        else:
            recent.append({'text':str(entry)[:400]})
    return {
        'location':loc,'sceneStatus':scene.get('status'),'phase':(st.get('lobby') or {}).get('phase'),
        'humans':[{'id':a.get('id'),'name':a.get('name'),'location':a.get('currentLocation'),'bio':(a.get('biography') or '')[:120]} for a in humans],
        'companions':[{'id':a.get('id'),'name':a.get('name'),'role':a.get('role') or a.get('archetype'),'bio':(a.get('biography') or '')[:160],'location':a.get('currentLocation')} for a in ai],
        'npcs':[{'id':a.get('id'),'name':a.get('name'),'role':a.get('role') or a.get('occupation'),'bio':(a.get('biography') or '')[:160],'location':a.get('currentLocation')} for a in npcs],
        'recentLog':recent,
        'authority':v.get('authority'),
        'rawKeys':sorted(st.keys())[:40],
    }

def wait_contribution(who,ctx,ident,seconds=900):
    deadline=time.monotonic()+seconds
    last=None
    while time.monotonic()<deadline:
        last=api(who,pb(ctx)+'/contributions/'+ident)
        if last.get('status') in ('done','needs_confirmation','failed','rejected'):
            return last
        time.sleep(1.5)
    anomaly('P1','contribution_timeout',{'id':ident,'last':last})
    return last

def admit(who,ctx,text,expression='roleplay_utterance',extra_payload=None,kind='scene'):
    rev=view(who,ctx)['authority']['revision']
    ident='lot20-'+uuid.uuid4().hex[:16]
    payload={'expressionClass':expression,**(extra_payload or {})}
    row=api(who,pb(ctx)+'/contributions','POST',{
        'id':ident,'native':ctx['native'],'actorId':ctx['actor'],'type':kind,
        'text':text,'revision':rev,'payload':payload,
        'audience':'table' if kind=='scene' else 'private_self',
    },status=201)
    return row

def prepare_until_ready(party,label,attempts=100,sleep=10):
    last=None
    sticky_cmd=None
    for i in range(attempts):
        metrics['prepareCalls']+=1
        # Keep replaying the same command id after uncertain/503 so finance/ops can reconcile.
        if sticky_cmd is None:
            sticky_cmd=f'lot20-prepare-{label}-{i}-{uuid.uuid4().hex[:8]}'
        try:
            last=api('admin','/spaces/'+space+'/parties/'+party+'/prepare','POST',{},extra={'X-Command-Id':sticky_cmd},timeout=1800.0,allow_statuses={200,409,503})
        except RuntimeError as exc:
            anomaly('P1','prepare_http',{'error':str(exc),'cmd':sticky_cmd});time.sleep(sleep);continue
        st=last.get('_status')
        if st==503:
            note('prepare_503_retry',{'i':i,'cmd':sticky_cmd,'body':str(last)[:240],'ollamaCalls':ollama_log_count()})
            time.sleep(sleep);continue
        if st==409:
            detail=last.get('detail') if isinstance(last.get('detail'),dict) else {}
            opid=detail.get('operationId')
            note('prepare_409',{'i':i,'detail':last.get('detail'),'cmd':sticky_cmd})
            if opid:
                sticky_cmd=opid
            time.sleep(sleep);continue
        note('prepare_tick',{'i':i,'cmd':sticky_cmd,'status':last.get('status'),'percent':last.get('percent'),'completed':last.get('completedTaskCount'),'total':last.get('totalTaskCount'),'guidance':(last.get('guidance') or '')[:240],'ollamaCalls':ollama_log_count()})
        dump('prepare_last',last)
        status=last.get('status')
        if status=='done' and not (last.get('guidance') or '').lower().startswith('bloque'):
            return last
        if status=='failed':
            anomaly('P0','prepare_failed',last);return last
        # Successful tick that advanced work — next tick may use a fresh command id.
        sticky_cmd=None
        time.sleep(sleep)
    anomaly('P0','prepare_timeout',last);return last

def wait_party_idle(path,body,label,tries=60):
    last=None
    for i in range(tries):
        r=client.request('POST','/api/beta'+path,json=body,headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions['admin']['csrf']},cookies=sessions['admin']['cookies'])
        if r.status_code==200:return r.json()
        last={'status':r.status_code,'body':r.text[:400]}
        if r.status_code!=409:
            anomaly('P1',label,last);raise RuntimeError(label+':'+str(last))
        time.sleep(0.5)
    anomaly('P1',label+'_timeout',last);raise RuntimeError(label+'_timeout')

def redact(obj):
    text=json.dumps(obj,ensure_ascii=False,default=str)
    text=re.sub(r'(SYNTHETIC-LOT20-OLLAMA-)[A-Za-z0-9_\-]+',r'\1REDACTED',text)
    text=re.sub(r'("password"\s*:\s*")[^"]+"',r'\1***"',text)
    return json.loads(text)

# --- bootstrap ---
login('admin');login('player')
health=client.get('/healthz').json()
if health.get('sha')!=SHA:raise RuntimeError('health_sha_mismatch:'+str(health))
note('health',health)

space_req=api('admin','/spaces','POST',{'name':'Lot20 Exploration Ollama Réelle'})
space=space_req.get('id')
if not space:
    me=api('admin','/me');spaces=me.get('spaces') or []
    space=next((x['id'] for x in spaces if x.get('name')=='Lot20 Exploration Ollama Réelle'),None)
if not space:raise RuntimeError('space_missing')
note('space',{'id':space})
subprocess.run([sys.executable,'-m','beta.controller',space],cwd=str(SOURCE),env=os.environ,check=True,capture_output=True)
wait_space(space);note('space_ready',{'id':space})
api('admin','/spaces/'+space+'/members','PUT',{'user':accounts['player']['id'],'role':'player','transition':'grant'})

party_body={
    'name':'Table Lot20 Ollama '+uuid.uuid4().hex[:8],
    'requestId':str(uuid.uuid4()),
    'humanPlayers':1,
    'aiPlayers':2,
    'gmMode':'ai_gm',
    'creationPath':'avance',
    'characterProvisionMode':'biography_free',
    'settingGenre':'fantasy',
    # NOTE: free-text French era values are mapped into themeHints and rejected
    # unless they are Python identifiers — observed lot20 P1 before workaround.
    # Failed bootstrap also leaves parties stuck in status=creating with empty native.
    'era':'veiled_city',
    'openingStyle':'mystery',
    'scenarioMode':'generate',
    'prepNotes':'Priorité à une enquête concrète, des relations sociales tendues et des objets matériels interactables. Ne pas livrer une intrigue toute faite à recopier.',
}
# Never reuse a stuck creating party (native empty) — that is itself a discovered defect.
party=api('admin','/spaces/'+space+'/parties','POST',party_body)['id']
note('party',{'id':party,'setup':party_body})
dump('party_setup',party_body)
# Confirm native session exists (creation completed).
with s.db() as c:
    prow=c.execute('SELECT native,status FROM parties WHERE id=?',(party,)).fetchone()
if not prow or not prow[0]:
    anomaly('P0','party_stuck_creating',{'party':party,'row':list(prow) if prow else None})
    raise RuntimeError('party_stuck_creating')
note('party_native',{'native':prow[0],'status':prow[1]})

# Finance: synthetic local-only secret; estimated OpenAI-priced bound, zero paid remote.
syn=api('admin','/finance/connections','POST',{
    'space':space,'alias':'Lot20 Ollama local qwen3:8b',
    'provider':'openai','secret':'SYNTHETIC-LOT20-OLLAMA-qwen3-8b-local-only',
    'ceilingUsd':'40',
})
syn_id=syn['id']
set_probe(syn_id,'verified','Autorisation locale Ollama lot20 — aucun appel distant payant.')
note('credential',{'id':syn_id,'verification':'verified_local','paidRemote':0})
roles=['scenario_plan','npc_and_cast','opening_frame','gm_presenter','companion_director','npc_director','rules_arbiter']
grant=api('admin','/spaces/'+space+'/parties/'+party+'/financing','POST',{
    'credentialId':syn_id,'roles':roles,'models':['gpt-6-luna'],'modes':['flex','default'],
    'ceilingUsd':'40','requestId':str(uuid.uuid4()),
})
for role in roles:
    api('admin','/spaces/'+space+'/parties/'+party+'/financing','PATCH',{'role':role,'grantId':grant['id'],'model':'gpt-6-luna','mode':'flex'})
note('funding',{'grant':grant.get('id'),'roles':roles,'catalogModel':'gpt-6-luna','servedModel':'qwen3:8b'})

# Seat human before prepare
admin_ctx=context('admin',space,party)
api('admin',ep(admin_ctx)+'/lobby/bio','POST',{'seatId':admin_ctx['seat'],'bio':"Je m'appelle Mira Solenne, archiviste municipale curieuse, prudente mais tenace. Je note tout, je doute des récits trop lisses, et je préfère toucher les objets avant de croire les rumeurs."})
api('admin',ep(admin_ctx)+'/lobby/ready','POST',{'seatId':admin_ctx['seat'],'ready':True})
note('lobby_ready',{'actor':admin_ctx['actor']})

prep=prepare_until_ready(party,'main')
dump('prepare_final',prep)
note('prepare_final',{'status':prep.get('status'),'percent':prep.get('percent'),'ollamaCalls':ollama_log_count()})

if prep.get('status')!='done':
    dump('ABORT_prepare',{'prep':prep,'anomalies':anomalies,'journal':journal[-20:],'finance':finance_snapshot()[-30:],'ollama':ollama_log_count()})
    proof.update({'aborted':'prepare','prep':prep,'anomalies':anomalies,'metrics':metrics})
    dump('proof',redact(proof));raise SystemExit(2)

launch=api('admin','/spaces/'+space+'/parties/'+party+'/launch','POST',{},extra={'X-Command-Id':'lot20-launch'})
note('launch',launch if isinstance(launch,dict) else {'raw':launch})
admin_ctx=context('admin',space,party)
v0=view('admin',admin_ctx)
snap0=summarize_view(v0)
dump('world_after_launch',snap0)
note('world',{'companions':len(snap0['companions']),'npcs':len(snap0['npcs']),'location':snap0['location']})
if len(snap0['companions'])<2:anomaly('P0','companions_lt_2',snap0['companions'])
if len(snap0['npcs'])<3:anomaly('P1','npcs_lt_3',snap0['npcs'])

# Extract opening text for journal
proof['world']=snap0
proof['space']=space;proof['party']=party;proof['native']=admin_ctx['native']

# Planned human interventions — adapted lightly to available names.
companions=snap0['companions'];npcs=snap0['npcs']
c1=(companions[0]['name'] if companions else 'compagnon')
c2=(companions[1]['name'] if len(companions)>1 else 'autre compagnon')
n1=(npcs[0]['name'] if npcs else 'premier PNJ')
n2=(npcs[1]['name'] if len(npcs)>1 else 'deuxième PNJ')
n3=(npcs[2]['name'] if len(npcs)>2 else 'troisième PNJ')

turns=[
    ('A','roleplay_utterance',f"Je salue {c1} et {c2}. « On vient d’arriver — qu’est-ce que vous avez déjà compris de la situation, sans rien inventer ? »"),
    ('A','roleplay_utterance',f"Je me tourne vers {n1}. « Qui êtes-vous, et pourquoi êtes-vous ici maintenant ? »"),
    ('A','conversation',f"À voix basse pour le groupe : je veux clarifier la mission. Qu’est-ce qui est réellement attendu de nous ?"),
    ('A','roleplay_utterance',f"J’écoute {n2} s’il veut parler, sinon je lui demande ce qui le préoccupe vraiment."),
    ('A','declared_intent',"J’observe la pièce : lumières, accès, objets à portée, signes de passage récent."),
    ('B','declared_intent',"J’examine le premier objet tangible qui attire mon attention, sans le forcer."),
    ('B','declared_intent',"Je demande à fouiller / inspecter une zone précise de la scène pour chercher une preuve matérielle."),
    ('B','declared_intent',"Je me déplace vers un autre lieu accessible mentionné, en prévenant mes compagnons."),
    ('B','roleplay_utterance',f"« {c1}, tu prends un angle ; {c2}, tu gardes l’autre. Moi je vérifie les détails. Désaccord bienvenu. »"),
    ('B','declared_intent',"J’utilise une compétence d’investigation / d’archives pour croiser un détail observé."),
    ('B','declared_intent',"Action risquée : j’ouvre / je force un accès fermé, en acceptant un jet si nécessaire."),
    ('B','conversation',"Ma formulation est volontairement ambiguë : je pourrais négocier ou menacer — je veux que le MJ clarifie avant d’agir."),
    ('C','roleplay_utterance',f"Je laisse {c1} et {c2} parler entre eux de la stratégie, sans décider à leur place."),
    ('C','roleplay_utterance',f"Je présente {n3} à mes compagnons et j’observe si leurs intérêts divergent."),
    ('C','roleplay_utterance',f"À {n2} : « Si vous nous aidez, qu’attendez-vous en retour ? »"),
    ('C','roleplay_utterance',f"Je confronte poliment {n1} sur une contradiction éventuelle dans ce qu’on m’a dit."),
    ('D','roleplay_utterance',f"Je promets à {n3} de revenir avec une réponse honnête avant la fin de la soirée."),
    ('D','declared_intent',"S’il y a un objet portable pertinent, je propose un échange ou je le prends ouvertement en le déclarant."),
    ('D','roleplay_utterance',"Je résume à haute voix ce que nous avons réellement établi versus ce qui n’est qu’une rumeur."),
    ('D','roleplay_utterance',f"Je demande à {c2} ce qu’il croit vrai — pas ce que le MJ a dit."),
    ('E','declared_intent',"Nous changeons de scène : j’entraîne le groupe vers le prochain lieu logique d’enquête."),
    ('E','roleplay_utterance',"J’observe si le monde a bougé sans nous : rumeurs, absences, réactions de faction."),
    ('E','roleplay_utterance',f"Je reviens sur ma promesse à {n3} : « Je vous avais dit que je reviendrais. Voici où nous en sommes. »"),
    ('E','declared_intent',"Je cherche un contact ou un indice lié à ce que nous avons découvert plus tôt, sans le reformuler au MJ."),
    ('E','roleplay_utterance',"Je demande au MJ ce que Mira perçoit concrètement maintenant — sons, odeurs, tensions — sans monologue."),
    ('F','roleplay_utterance',"Après reprise : je vérifie mes affaires et je demande si quelque chose a changé pendant l’interruption."),
    ('F','roleplay_utterance',f"« {c1}, tu te souviens de l’engagement qu’on a pris ? Rappelle-le avec tes mots. »"),
    ('F','declared_intent',"Je poursuis l’enquête d’un cran : confrontation douce ou inspection d’un nouvel objet."),
]

human_turn=0
save_point=None
for phase,expr,text in turns:
    if phase=='F' and save_point is None:
        # Phase F: save + restart isolated services, then continue
        note('save_begin',{})
        try:
            saved=wait_party_idle(pb(admin_ctx)+'/save',{'commandId':'lot20-save-'+uuid.uuid4().hex[:16]},'save')
            save_point=saved
            dump('save',saved)
            note('save_ok',{'id':saved.get('id')})
            # Restart ONLY lot20 units (not live beta)
            units=['talevyr-lot20-provider-test.service','talevyr-lot20-portal-test.service','talevyr-lot20-contributions-test.service','talevyr-lot20-caddy-test.service']
            subprocess.run(['systemctl','restart',*units],check=True)
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                try:
                    h=client.get('/healthz',timeout=2).json()
                    if h.get('sha')==SHA:break
                except Exception:
                    pass
                time.sleep(0.5)
            login('admin');login('player')
            restored=wait_party_idle(pb(admin_ctx)+'/restore',{'saveId':saved['id'],'commandId':'lot20-restore-'+uuid.uuid4().hex[:16]},'restore')
            dump('restore',restored)
            admin_ctx=context('admin',space,party)
            note('restore_ok',{'native':admin_ctx.get('native'),'restored':restored})
            v_rest=summarize_view(view('admin',admin_ctx))
            dump('world_after_restore',v_rest)
            # Quick integrity checks
            if len(v_rest.get('companions') or [])<2:anomaly('P0','companions_lost_after_restore',v_rest)
            if (v_rest.get('location') or '')!=(snap0.get('location') or '') and not v_rest.get('location'):
                anomaly('P1','location_missing_after_restore',v_rest)
        except Exception as exc:
            anomaly('P0','save_restore_failed',{'error':str(exc)})
            note('save_restore_failed',{'error':str(exc)})
            save_point={'failed':True}

    human_turn+=1
    metrics['humanTurns']=human_turn
    before_calls=ollama_log_count()
    before_fin=len(finance_snapshot())
    v_before=summarize_view(view('admin',admin_ctx))
    note('turn_begin',{'n':human_turn,'phase':phase,'expression':expr,'text':text,'location':v_before.get('location')})
    try:
        row=admit('admin',admin_ctx,text,expression=expr)
        done=wait_contribution('admin',admin_ctx,row['id'],seconds=1200)
        v_after=view('admin',admin_ctx)
        snap=summarize_view(v_after)
        after_calls=ollama_log_count()
        entry={
            'n':human_turn,'phase':phase,'expression':expr,'playerText':text,
            'contribution':{'id':row['id'],'status':done.get('status'),'reason':done.get('reason'),'resultKeys':list((done.get('result') or {}).keys()) if isinstance(done.get('result'),dict) else type(done.get('result')).__name__},
            'locationBefore':v_before.get('location'),'locationAfter':snap.get('location'),
            'recentLog':snap.get('recentLog'),
            'companions':snap.get('companions'),'npcs':snap.get('npcs'),
            'ollamaCallsDelta':after_calls-before_calls,'ollamaCallsTotal':after_calls,
            'financeAttemptsDelta':len(finance_snapshot())-before_fin,
            'durationHint':done.get('updated'),
        }
        # Heuristic counts from recent log speakers
        for logrow in snap.get('recentLog') or []:
            speaker=(logrow.get('role') or logrow.get('kind') or '').lower()
            name=(logrow.get('name') or logrow.get('speaker') or '')
            if 'gm' in speaker or name.lower() in ('mj','gm'):metrics['gmTurns']+=1
            elif any(name==c.get('name') for c in snap.get('companions') or []):metrics['companionTurns']+=1
            elif any(name==n.get('name') for n in snap.get('npcs') or []):metrics['npcTurns']+=1
        dump(f'turn_{human_turn:02d}',redact(entry))
        note('turn_end',{'n':human_turn,'status':done.get('status'),'ollamaDelta':after_calls-before_calls,'loc':snap.get('location')})
        if done.get('status')=='needs_confirmation':
            anomaly('P2','needs_confirmation',{'n':human_turn,'reason':done.get('reason'),'result':done.get('result')})
            # Try to confirm if interpretation question present
            interp=((done.get('result') or {}).get('interpretation') if isinstance(done.get('result'),dict) else None) or done.get('interpretation')
            if isinstance(interp,dict) and done.get('status')=='needs_confirmation':
                note('clarify_seen',interp)
        if done.get('status') not in ('done','needs_confirmation'):
            anomaly('P1','turn_not_done',{'n':human_turn,'status':done.get('status'),'reason':done.get('reason')})
        # Narrative quality heuristics
        texts=' '.join(str(x.get('text') or '') for x in (snap.get('recentLog') or []))
        if texts.count('Je ') > 12:anomaly('P2','possible_voice_confusion_or_verbosity',{'n':human_turn,'sample':texts[:300]})
        if after_calls==before_calls and phase!='F':
            anomaly('P1','no_llm_call_on_turn',{'n':human_turn,'status':done.get('status')})
    except Exception as exc:
        anomaly('P0','turn_exception',{'n':human_turn,'error':str(exc)})
        note('turn_exception',{'n':human_turn,'error':str(exc)})
        dump(f'turn_{human_turn:02d}_error',{'error':str(exc)})
        # continue exploring other turns when possible
        try:
            admin_ctx=context('admin',space,party)
        except Exception:
            break

metrics['ollamaCalls']=ollama_log_count()
fin_rows=finance_snapshot()
costs=[r.get('cost') for r in fin_rows if r.get('cost') is not None]
metrics['financeAttempts']=len(fin_rows)
metrics['estimatedCostUsd']=sum(float(c) for c in costs) if costs else None
metrics['unknownCosts']=True  # local Ollama: finance estimates are OpenAI-priced, not real spend
metrics['paidRemoteCalls']=0

final_view=summarize_view(view('admin',admin_ctx))
proof.update({
    'finishedAt':utc(),
    'metrics':metrics,
    'anomalies':anomalies,
    'save':save_point,
    'finalView':final_view,
    'journalTail':journal[-40:],
    'limitations':[
        'Modèle local qwen3:8b via Ollama — capacité et cohérence inférieures à un grand modèle distant.',
        'Les coûts finance sont estimés au barème OpenAI catalogue; dépense réelle distante = 0.',
        'think:false forcé dans le transport pour éviter contenu vide qwen3.',
    ],
})
dump('proof',redact(proof))
dump('journal',redact(journal))
dump('anomalies',redact(anomalies))
dump('finance_attempts',redact(fin_rows))
# copy ollama log
olog=CONTROL/'supplier-real-ollama.jsonl'
if olog.exists():
    (ART/'supplier-real-ollama.jsonl').write_text(olog.read_text())
print('PASS1_DONE',json.dumps({'humanTurns':metrics['humanTurns'],'anomalies':len(anomalies),'ollamaCalls':metrics['ollamaCalls']},ensure_ascii=False))
