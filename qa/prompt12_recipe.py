"""Deterministic campaign-frame recipe, two real Python processes, no network inference.
Usage: python qa/prompt12_recipe.py PRIVATE_ROOT [create|resume]
PRIVATE_ROOT must already contain a protected isolated copy or be empty. Never production.
"""
import os,json,sys,uuid,hashlib,subprocess,secrets
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));R=Path(sys.argv[1]).resolve();R.mkdir(parents=True,exist_ok=True);os.umask(0o077)
assert str(R).startswith('/var/lib/talevyr-prompt') or str(R).startswith('/tmp/talevyr-prompt12')
if len(sys.argv)==2:
    assert not (R/'p12-context.json').exists(),'Use resume; never recreate this recipe'
    for mode in ['create','resume']:
        result=subprocess.run([sys.executable,__file__,str(R),mode],capture_output=True,text=True);(R/(mode+'.log')).write_text(result.stdout+result.stderr);assert result.returncode==0,(mode,result.stderr[-3000:])
    print((R/'p12-result.json').read_text());sys.exit()
mode=sys.argv[2]
(R/'db').mkdir(exist_ok=True);(R/'host-config').mkdir(exist_ok=True)
os.environ.update(DB_PATH=str(R/'db/campaign.sqlite'),TALEVYR_CREDENTIALS_FILE=str(R/'host-config/credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_REGIE_DB=str(R/'regie.sqlite'),TALEVYR_REGIE_RUN='prompt12-simulation-20261116',TALEVYR_APP_SHA=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip())
from branch_demo import content,character_assets
from core import artifact_registry
content.USER_LIBRARY_ROOT=R/'library';character_assets.USER_ROOT=R/'library/character_rosters';artifact_registry.REGISTRY_ROOT=R/'registry'
from fastapi.testclient import TestClient
import main
from branch_demo import engine,providers,regie
assert all(Path(m.__file__).resolve().is_relative_to(ROOT) for m in [main,engine,providers,regie])
calls=[];fault={'bad':False}
def supplier(**kw):
    try:p=json.loads(kw['user_prompt'])
    except ValueError:p={}
    task=p.get('task','probe');calls.append(task)
    if 'enrich_or_replace' in task:
        data={'title':'Le signal interrompu','summary':'Comprendre pourquoi le signal ne parvient plus aux voyageurs.','fronts':[{'name':'Veilleurs','pressure':'nuit'}],'beats':[{'label':'Observer','purpose':'comprendre la panne'}],'memorySeeds':['Le signal est interrompu.']}
    elif 'refine_npc_and_cast' in task:data={'npcUpdates':[],'castNotes':['La distribution acceptée conserve ses identités et ses intérêts.'],'memorySeeds':[]}
    elif 'write_opening_frame' in task:
        ref=p['locationContract']['locationRef'];name=ref['label'];npc=(p.get('npcNames') or ['Le veilleur'])[0]
        data={'title':'Le signal à retrouver','locationRef':{'id':'unaccepted-location','label':'Lieu non accepté'} if fault['bad'] else ref,'text':f"À {name}, {npc} attend votre groupe. Le signal ne parvient plus aux voyageurs et la nuit approche. Vous pouvez observer les installations ou demander ce qui a été constaté. Aucun document ne quitte son détenteur et chacun conserve son choix.",'openingPressure':'La nuit approche.','firstChoices':['Observer les installations','Demander les faits connus'],'memorySeeds':[]}
    else:data='OK'
    if 'write_opening_frame' in task and fault.get('replay'):
        data=fault['replay']
    result={'text':json.dumps(data,ensure_ascii=False) if isinstance(data,dict) else data,'provider':kw['provider'],'model':kw['model']}
    sid=regie.CURRENT.get().get('sid','');step=uuid.uuid4().hex
    with regie.db() as db:
        snap=regie.put_snapshot(db,regie.state(sid));db.execute('INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?)',(step,'prompt12-simulation-20261116',sid,'simulation:provider',regie.utc(),regie.utc(),snap,snap,json.dumps(regie.clean({'provenance':'SIMULATION fournisseur; aucun transport ni coût API','request':kw,'response':result,'transportRequest':'non capturé : aucun envoi réel','historicalReplyReplayed':bool(fault.get('replay'))}),ensure_ascii=False)))
    with (R/'p12-calls.jsonl').open('a') as f:f.write(json.dumps({'pid':os.getpid(),'mode':mode,'task':task,'sid':sid,'step':step})+'\n')
    return result
providers.call_chat_provider=engine.call_chat_provider=supplier
c=TestClient(main.app)
def post(path,body,token=''):
    response=c.post('/api/play/'+path,json=body,headers={'X-Table-Capability':token});assert response.status_code==200,(path,response.text[:1000]);return response.json()
def state(x):
    response=c.get('/api/play/sessions/'+x['sid'],headers={'X-Table-Capability':x['host']});assert response.status_code==200,response.text;return response.json()['state']
def snapshot(s):
    out=json.loads(json.dumps({k:s.get(k) for k in ['campaignFrame','actors','content','scene','openingSceneFrame','preparationArtifacts','config']}))
    out.get('config',{}).get('generationCostPolicy',{}).pop('updatedAt',None) # Technical normalization timestamp, not a policy choice.
    return out
def tick(x):post('sessions/'+x['sid']+'/preparation/tick',{'forceComplete':True},x['host']);return state(x)
def create(label,**patch):
    manager=secrets.token_urlsafe(24);join=secrets.token_urlsafe(24)
    v=post('provider/validate',{'provider':'ollama','model':'p12-simulated','baseUrl':'http://127.0.0.1:11434'})
    b=post('bootstrap',{'campaignName':'SIMULATION Prompt12 — '+label,'humanPlayers':1,'aiPlayers':0,'gmMode':'ai_gm','language':'fr','settingGenre':'fantasy','seed':11611,'stagedLaunch':True,'asyncPreparationSpeed':'slow','managerCode':manager,'joinCode':join,'setupVoteCategories':[],'embeddingPlan':{'enabled':False},'provider':'ollama','model':'p12-simulated','baseUrl':'http://127.0.0.1:11434','providerValidationToken':v['token'],'providerStreamingMode':'disabled','generationCostPolicy':{'preGame':{'maxCalls':8,'maxRequestedTokens':60000}},**patch})
    sid=b['sessionId'];j=post('sessions/'+sid+'/lobby/join',{'seatName':'Recette automatisée','password':join})
    x={'managerCode':manager,'sid':sid,'host':b['operatorCapability']['token'],'player':j['playerCapability']['token'],'seat':j['joinedSeatId'],'actor':j['joinedActorId']}
    bio='Je suis une artisane attentive aux voyageurs. Cette biographie confirmée est conservée sans déduction mécanique.'
    post('sessions/'+sid+'/lobby/bio',{'seatId':x['seat'],'bio':bio},x['player']);x['bio']=bio;return x
if mode=='create':
    assert not (R/'p12-context.json').exists()
    contexts={}
    for label,patch in [('reference',{}),('bibliotheque',{'worldId':'emberfall_low_fantasy','rulesetId':'d20_light','castId':'frontier_company','scenarioId':'watchtower_relic','scenarioMode':'library'}),('hybride',{'worldId':'black_lodge_mythos','rulesetId':'d20_light','castId':'void_ops_cell','scenarioId':'breach_at_burn_scar','scenarioMode':'library','allowedCharacterRoles':['Professor','Cartographe atypique'],'playerCharacters':[{'name':'Personnage atypique','archetype':'Cartographe atypique','biography':'Une personne volontairement atypique.'}]}),('ouverture-rejetee',{})]:
        x=create(label,**patch);fault['bad']=label=='ouverture-rejetee'
        if fault['bad']:
            reference=R/'reference-before.json'
            if reference.exists():
                old=json.loads(reference.read_text());fault['replay']=json.loads(old['captured_opening_response']['choices'][0]['message']['content'])
        s=tick(x);fault['bad']=False;fault.pop('replay',None)
        assert s['actors']['humans'][0]['biography']==x['bio']
        assert s['asyncPreparation']['tasks']['opening_frame']['status']==('failed' if label=='ouverture-rejetee' else 'done')
        if label=='reference':
            x['checkpointBeforeEdit']=s['preparationArtifacts']['tasks']['scenario_plan']
            a=s['actors']['humans'][0];role=next(r for r in s['characterCatalog']['roles'] if r['id']!=a['characterBuild']['roleId'])
            post('sessions/'+x['sid']+'/lobby/character/save',{'seatId':x['seat'],'expectedRevision':a['characterBuild']['revision'],'roleId':role['id']},x['player']);s=tick(x)
            assert s['preparationArtifacts']['tasks']['scenario_plan']==x['checkpointBeforeEdit'];assert s['actors']['humans'][0]['biography']==x['bio'];x['chosenRole']=role['id']
        if label=='reference':
            post('sessions/'+x['sid']+'/lobby/ready',{'seatId':x['seat'],'ready':True},x['player'])
            post('sessions/'+x['sid']+'/lobby/advance',{'managerCode':x['managerCode'],'phase':'in_play'},x['host']);s=state(x)
        x['beforeRestart']=snapshot(s);contexts[label]=x
    (R/'p12-context.json').write_text(json.dumps(contexts,ensure_ascii=False));print('Four separate simulated examples persisted; providers only replaced at boundary.')
else:
    contexts=json.loads((R/'p12-context.json').read_text());results={}
    for label,x in contexts.items():
        if label=='ouverture-rejetee': # Do not retry a failed example just to obtain success.
            s=engine._load_session_state(x['sid'])
        else:
            x['host']=post('sessions/'+x['sid']+'/authorize-manager',{'managerCode':x['managerCode']})['operatorCapability']['token'];s=tick(x)
        assert snapshot(s)==x['beforeRestart'],label
        if label=='reference':assert s['actors']['humans'][0]['characterBuild']['roleId']==x['chosenRole']
        response=c.get('/api/play/sessions/'+x['sid']+'/view',params={'seatId':x['seat'],'actorId':x['actor']},headers={'X-Table-Capability':x['player']});assert response.status_code==200,response.text
        denied=c.get('/api/play/sessions/'+x['sid']+'/view',headers={'X-Table-Capability':'outside'});assert denied.status_code in (401,403)
        results[label]={'sessionId':x['sid'],'campaignFrame':s['campaignFrame'],'role':s['actors']['humans'][0]['archetype'],'bioPreserved':s['actors']['humans'][0]['biography']==x['bio'],'openingStatus':s['asyncPreparation']['tasks']['opening_frame']['status'],'opening':s['openingSceneFrame']['text'],'providerCallsAfterRestart':len(calls),'projectionServed':True,'outsider':denied.status_code}
    assert not calls,'Committed checkpoints must not call suppliers on restart'
    allcalls=[json.loads(line) for line in (R/'p12-calls.jsonl').read_text().splitlines()]
    result={'source':'SIMULATION only; no provider transport, no billed attempts','sha':os.environ['TALEVYR_APP_SHA'],'modules':{m.__name__:m.__file__ for m in [main,engine,providers,regie]},'processResume':os.getpid(),'processes':sorted({x['pid'] for x in allcalls}|{os.getpid()}),'examples':results,'calls':allcalls,'realProviderCalls':0,'excludedTechnicalPath':'config.generationCostPolicy.updatedAt'}
    (R/'p12-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print('Cold-process resume preserved exact choices, sheets, accepted frame and checkpoints.')
