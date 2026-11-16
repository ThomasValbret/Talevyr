"""Real, budgeted recipe client. Synthetic seats are driven by Codex, not independent humans.
Commands: init, status, advance, text SEAT TEXT, roll SEAT, save, resume.
All private capabilities remain in the recipe directory, never stdout.
"""
import json,os,secrets,sys,time,urllib.request,urllib.error,uuid
from pathlib import Path
ROOT=Path('/var/lib/talevyr-prompt11');URL='http://127.0.0.1:18031';CTX=ROOT/'context.json'
os.umask(0o077)
def req(path,body=None,token='',command=False):
    headers={'Content-Type':'application/json','X-Talevyr-Settings':'1'}
    if token:headers['X-Table-Capability']=token
    if command:
        headers['X-Command-Id']='p11-'+uuid.uuid4().hex
        ctx=context();v=req('sessions/'+ctx['sid'],token=ctx['host']);headers['X-Expected-Revision']=str(v['authority']['revision'])
    r=urllib.request.Request(URL+'/api/play/'+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
    try:
        with urllib.request.urlopen(r,timeout=300) as response:return json.load(response)
    except urllib.error.HTTPError as e:
        detail=json.loads(e.read());sys.path.insert(0,str(Path(__file__).resolve().parents[1]));from branch_demo.regie import clean;raise RuntimeError(str(e.code)+' '+json.dumps(clean(detail),ensure_ascii=False)[:1500])
def context():return json.loads(CTX.read_text())
def bundle(c):return req('sessions/'+c['sid'],token=c['host'])
def save_ctx(c):CTX.write_text(json.dumps(c,ensure_ascii=False));CTX.chmod(0o600)
def snapshot(c,label):
    v=bundle(c);(ROOT/(label+'.json')).write_text(json.dumps(v,ensure_ascii=False));return v
mode=sys.argv[1]
if mode=='init':
    assert not CTX.exists(),'Campaign already exists; use its durable context'
    password=(ROOT/'admin-password').read_text() if (ROOT/'admin-password').exists() else secrets.token_urlsafe(32);(ROOT/'admin-password').write_text(password)
    if not req('admin/status')['configured']:req('admin/configure',{'password':password})
    admin=req('admin/login',{'password':password})['token']
    creds=json.loads((ROOT/'host-config/credentials.json').read_text());key=(ROOT/'recipe-key-reference').read_text() if (ROOT/'recipe-key-reference').exists() else next(k for k,v in creds.items() if v.get('provider')=='openai' and v.get('secret'))
    validation=req('provider/validate',{'provider':'openai','model':'gpt-6-luna','apiKeyEnv':key})
    phases={}
    for phase in ['scenario_plan','npc_and_cast','opening_frame','gm_presenter','npc_director','companion_director','rules_arbiter']:
        prep=phase in ['scenario_plan','npc_and_cast','opening_frame'];phases[phase]={'acceptedWaitSeconds':1800 if prep else 900,'requestTimeoutSeconds':180 if prep else 90,'maxOutputTokens':6000 if prep else 1600,'serviceTier':'flex','reasoningEffort':'none'}
    body={'campaignName':'Recette réelle — Les promesses du passage','humanPlayers':2,'aiPlayers':1,'npcEnabled':True,'npcDensity':'normal','language':'fr','settingGenre':'fantasy','openingStyle':'social','stagedLaunch':True,'provider':'openai','model':'gpt-6-luna','apiKeyEnv':key,'providerValidationToken':validation['token'],'managerCode':secrets.token_urlsafe(16),'joinCode':secrets.token_urlsafe(16),'seed':11611,'setupVoteCategories':[],'characterAuthorshipMode':'player_authored_only','playerBiographySubmissionMode':'full_biography','embeddingPlan':{'enabled':False},'providerStreamingMode':'disabled','generationCostPolicy':{'profile':'balanced','preGame':{'maxCalls':3,'maxRequestedTokens':14000,'maxTokensPerCall':8192},'live':{'maxCallsPerTurn':5,'maxCallsPerRound':120,'maxRequestedTokensPerTurn':8000,'maxProviderAttemptsPerRole':1,'roleMaxTokens':{'gm_presenter':1400,'npc_director':1000,'companion_director':900,'rules_arbiter':700,'narrator':1000}},'phases':phases},'prepNotes':'Une situation sociale française jouable, deux PNJ aux intérêts distincts et un compagnon qui propose sans décider à la place des humains. Proposer un enjeu concret, une voie de négociation et une voie libre. Ne pas rendre toutes les informations communes.'}
    result=req('bootstrap',body);c={'sid':result['sessionId'],'host':result['operatorCapability']['token'],'admin':admin,'joinCode':body['joinCode'],'managerCode':body['managerCode'],'seats':[],'interventions':[]};save_ctx(c)
    for i,name in enumerate(['Recette A','Recette B']):
        join=req(f'sessions/{c["sid"]}/lobby/join',{'seatName':name,'password':body['joinCode']});seat={'seat':join['joinedSeatId'],'actor':join['joinedActorId'],'token':join['playerCapability']['token']}
        seat['bio']=('Je suis une éclaireuse attentive aux traces et aux passages. Je tiens mes promesses, mais refuse de condamner quelqu’un sans preuve.' if i==0 else 'Je suis un artisan habitué aux réparations et aux négociations. Je veux protéger les voyageurs sans confisquer leurs choix.')
        c['seats'].append(seat);save_ctx(c)
        req(f'sessions/{c["sid"]}/lobby/bio',{'seatId':seat['seat'],'bio':seat['bio']},seat['token'])
    snapshot(c,'created');print('Campagne créée, deux sièges et biographies confirmés. Contexte privé enregistré.')
elif mode=='status':
    c=context();v=snapshot(c,'latest');s=v['state'];print(json.dumps({'phase':s.get('lobby',{}).get('phase'),'preparation':s.get('asyncPreparation'),'recovery':s.get('providerRecovery'),'scene':s.get('scene'),'actors':{k:[{q:a.get(q) for q in ['id','name','biography','currentLocation','goals','motivations','skills','inventory']} for a in rows] for k,rows in s.get('actors',{}).items()},'lastNarration':(s.get('history') or [])[-3:],'pendingRoll':s.get('pendingRoll'),'lastResolution':s.get('lastResolution')},ensure_ascii=False))
elif mode=='advance':
    c=context()
    for i in range(5):
        v=bundle(c);phase=v['state'].get('lobby',{}).get('phase')
        if phase=='in_play':break
        if phase=='ready_check':
            for seat in c['seats']:req(f'sessions/{c["sid"]}/lobby/ready',{'seatId':seat['seat'],'ready':True},seat['token'])
        req(f'sessions/{c["sid"]}/lobby/advance',{'managerCode':c['managerCode'],'phase':'ready_check' if phase=='character_build' else 'in_play'},c['host'])
    print('Phase',bundle(c)['state'].get('lobby',{}).get('phase'))
elif mode=='text':
    c=context();seat=c['seats'][int(sys.argv[2])];text=sys.argv[3];n=len(c['interventions'])+1
    v=snapshot(c,f'intervention-{n:02d}-before');start=time.time()
    body={'actorId':seat['actor'],'text':text}
    if os.environ.get('P11_EXPRESSION'):body['expressionClass']=os.environ['P11_EXPRESSION']
    if os.environ.get('P11_RECIPIENT'):body['addressedToActorId']=os.environ['P11_RECIPIENT']
    try:r=req(f'sessions/{c["sid"]}/action',body,seat['token'],True);error=None
    except Exception as e:r={};error=str(e)
    row={'index':n,'seat':int(sys.argv[2]),'text':text,'durationSeconds':time.time()-start,'response':r,'error':error}
    c['interventions'].append(row);save_ctx(c);snapshot(c,f'intervention-{n:02d}-after')
    (ROOT/f'intervention-{n:02d}-receipt.json').write_text(json.dumps(row,ensure_ascii=False));print(json.dumps(row,ensure_ascii=False))
elif mode=='roll':
    c=context();seat=c['seats'][int(sys.argv[2])];s=bundle(c)['state'];requests=(s.get('rollArbitration') or {}).get('pendingRequests',[])
    own=next((r for r in reversed(requests) if r.get('actorId')==seat['actor'] and r.get('status')=='pending'),None)
    assert own,'No pending roll; never roll automatically or invent an action'
    result=req(f'sessions/{c["sid"]}/roll',{'actorId':seat['actor'],'requestId':own['id'],'formula':own['formula']},seat['token'],True)
    (ROOT/('roll-'+uuid.uuid4().hex+'.json')).write_text(json.dumps(result,ensure_ascii=False));print(json.dumps(result,ensure_ascii=False))
elif mode=='save':
    c=context();c['saved']=req(f'sessions/{c["sid"]}/save',{'slotName':'prompt11-continuite'},c['host'],True);save_ctx(c);snapshot(c,'before-shutdown');print('Sauvegarde durable créée')
elif mode=='resume':
    c=context();c['host']=req(f'sessions/{c["sid"]}/authorize-manager',{'managerCode':c['managerCode']})['operatorCapability']['token'];save_ctx(c)
    r=req(f'sessions/{c["sid"]}/load-slot',{'slotName':'prompt11-continuite','sessionId':c['saved']['sessionId']},c['host']);(ROOT/'loaded-slot.json').write_text(json.dumps(r,ensure_ascii=False));snapshot(c,'after-restart');print('Campagne active relue après redémarrage; slot de sauvegarde consulté séparément')
