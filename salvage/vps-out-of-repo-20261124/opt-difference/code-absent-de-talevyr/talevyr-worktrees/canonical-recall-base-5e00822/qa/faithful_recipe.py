"""Helpers for the isolated, supplier-simulated faithful-intentions recipe.
Setup a qualified frozen release first. All data/identity environment is fixed
before app imports. Functions are usable by the causal recipe; CLI output omits
credentials and capabilities. Campaign creation and preparation use normal public handlers; no fiction import,
operator scene correction or business SQL writes are provided. No historical key, delegation or personal activation is read.
"""
import os,sys,json,time,uuid,re,secrets,sqlite3,subprocess,hashlib,copy
from pathlib import Path
from datetime import datetime,timezone
BASE=Path('/var/lib/talevyr-faithful-intentions/stage');ROOT=BASE/'control'
assert os.geteuid()==0 and BASE.is_dir() and BASE.resolve()==BASE and not BASE.is_symlink()
assert not ROOT.is_symlink() and ROOT.resolve()==ROOT
POLICY=json.loads((BASE/'approved-image.json').read_text());SHA=POLICY['sha'];assert re.fullmatch('[a-f0-9]{40}',SHA)
SOURCE=Path('/opt/talevyr-beta-releases')/SHA;assert (SOURCE/'.release-sha').read_text().strip()==SHA
os.environ.update(TALEVYR_BETA_ROOT=str(ROOT),TALEVYR_BETA_SPACES=str(BASE/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(ROOT/'transport'),TALEVYR_BETA_IMAGE_POLICY=str(BASE/'approved-image.json'),TALEVYR_APP_SHA=SHA,TALEVYR_BETA_URL='https://localhost:18441',DB_PATH=str(ROOT/'unused.sqlite'),TALEVYR_REGIE_DB=str(ROOT/'unused-diagnostics.sqlite'),TALEVYR_CREDENTIALS_FILE=str(ROOT/'no-real-credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
for key in ['OPENAI_API_KEY','ANTHROPIC_API_KEY','TALEVYR_PROVIDER_SOCKET']:os.environ.pop(key,None)
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from beta import store as s
from branch_demo.regie import clean,clean_technical_error
import httpx
assert s.ROOT==ROOT and s.SPACES_ROOT==BASE/'spaces' and Path(s.__file__).resolve().is_relative_to(SOURCE)
URL='https://localhost:18441';CTX=ROOT/'recipe.json';accounts=json.loads((ROOT/'qa-accounts.json').read_text());cfg=json.loads(CTX.read_text())if CTX.exists()else{'sha':SHA,'startedUtc':datetime.now(timezone.utc).isoformat(),'simulation':True,'realProviderAttempts':0,'commands':{},'captures':[]}
clients={};csrf={}
def now():return datetime.now(timezone.utc).isoformat()
def write(path,value,*,service_readable=False):
    path=Path(path);assert path.resolve().is_relative_to(BASE)and not path.is_symlink();path.parent.mkdir(parents=True,exist_ok=True,mode=0o700);temp=path.with_name(path.name+'.tmp-'+uuid.uuid4().hex)
    with os.fdopen(os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w')as f:json.dump(value,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
    if service_readable:os.chown(temp,10001,10001)
    os.replace(temp,path)
def persist():write(CTX,cfg);write(ROOT/'qa-accounts.json',accounts)
def login(who):
    client=httpx.Client(verify=False,base_url=URL,timeout=180,trust_env=False)
    for file in [ROOT/('browser-'+who+'-session.json'),ROOT/('api-'+who+'-session.json')]:
        if file.is_file():
            for cookie in json.loads(file.read_text()).get('cookies',[]):
                if cookie['name']=='__Host-talevyr'and cookie.get('domain')in ['localhost','localhost.local']:client.cookies.set(cookie['name'],cookie['value'],domain='localhost.local',path='/')
            probe=client.get('/api/beta/me')
            if probe.status_code==200 and probe.json().get('user',{}).get('id')==accounts[who]['id']:
                clients[who]=client;csrf[who]=probe.json()['csrf'];return
    response=client.post('/api/beta/login',json={k:accounts[who][k]for k in ['name','password']},headers={'Origin':URL});assert response.status_code==200,('login',who,response.status_code)
    clients[who]=client;csrf[who]=response.json()['csrf'];write(ROOT/('api-'+who+'-session.json'),{'cookies':[{'name':c.name,'value':c.value,'domain':c.domain,'path':c.path}for c in client.cookies.jar]})
def call(who,path,method='GET',body=None,*,status=200,headers=None):
    if who not in clients:login(who)
    assert path.startswith('/')and not path.startswith('//')
    response=clients[who].request(method,'/api/beta'+path,json=body,headers={'Origin':URL,'X-Beta-CSRF':csrf[who],**(headers or {})})
    if response.status_code!=status:
        write(ROOT/'last-http-error.json',{'utc':now(),'who':who,'path':path,'status':response.status_code,'body':clean(response.text)})
        raise RuntimeError((path,response.status_code,'See private last-http-error.json; no automatic replay'))
    return response.json()
def pb():return '/spaces/'+cfg['space']+'/parties/'+cfg['party']
def context(who):
    if who not in clients:login(who)
    response=clients[who].get('/play',params={'space':cfg['space'],'party':cfg['party']});assert response.status_code==200,('play',who,response.status_code)
    result=json.loads(re.search(r'const ctx=(\{.*?\});',response.text).group(1));cfg[who]=result;persist();return result
def ep(who):return pb()+'/engine/api/play/sessions/'+context(who)['native']
def view(who):return call(who,ep(who)+'/view')
def native_state():
    a=context('alice');path=BASE/'spaces'/cfg['space']/'data/game.sqlite'
    with sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True)as c:return json.loads(c.execute('SELECT workspace_state FROM sessions WHERE id=?',(a['native'],)).fetchone()[0])
def ledger():
    path=ROOT/'finance.sqlite'
    if not path.exists():return[]
    with sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True)as c:
        c.row_factory=sqlite3.Row
        return[dict(row)for row in c.execute('SELECT a.id,a.phase,a.status,a.started,a.ended,f.bound_nusd,f.cost_nusd,f.native,f.command FROM attempts a LEFT JOIN financial_context f ON f.attempt=a.id ORDER BY a.started,a.id')]
def snapshot(label):
    assert re.fullmatch('[a-zA-Z0-9_.-]{1,100}',label)
    value={'utc':now(),'sha':SHA,'kind':'New normal campaign, explicitly simulated supplier preparation and actions','views':{who:clean(view(who))for who in ['alice','bob']},'canonical':clean(native_state()),'ledger':ledger()};path=ROOT/'captures'/(label+'.json');write(path,value);cfg['captures'].append(str(path));persist();return value

def select_response(text,*,kind='simulated_proposal',source='Explicit protected supplier fixture',barrier=None,next_text=None):
    assert kind in ['captured_replay','simulated_proposal','synthetic_probe']and isinstance(text,str)and text.strip()
    selected={'kind':kind,'source':source,'text':text}
    if barrier:
        assert isinstance(barrier,str)and re.fullmatch('[a-zA-Z0-9_-]{1,60}',barrier)
        gates=ROOT/'supplier-barriers';gates.mkdir(mode=0o700,exist_ok=True);os.chown(gates,10001,10001)
        gate=gates/barrier;gate.mkdir(mode=0o700,exist_ok=False);os.chown(gate,10001,10001)
        selected['barrier']=barrier;cfg['activeBarrier']=barrier;persist()
    if next_text:
        assert isinstance(next_text,str)and next_text.strip();selected['nextText']=next_text
    write(ROOT/'supplier-response.json',selected,service_readable=True)

def init():
    login('admin');assert clients['admin'].get('/healthz').json()['sha']==SHA
    for who,level in [('alice','manager'),('bob','player')]:
        if who in accounts:continue
        code=call('admin','/admin/invitations','POST',{'level':level})['code'];pw=secrets.token_urlsafe(24)
        response=clients['admin'].post('/api/beta/register',json={'name':'qa_faithful_'+who,'password':pw,'invitation':code},headers={'Origin':URL});assert response.status_code==200,('register',who,response.status_code)
        accounts[who]={'id':response.json()['id'],'name':'qa_faithful_'+who,'password':pw};persist()
    if not cfg.get('space'):
        cfg['space']=call('alice','/spaces','POST',{'name':'SIMULATION — contributions fidèles'})['id'];persist()
        subprocess.run([sys.executable,'-m','beta.controller',cfg['space']],cwd=SOURCE,env=os.environ,check=True,capture_output=True)
    return {'space':cfg['space'],'status':'Synthetic users and isolated space only; create party through browser next','sha':SHA,'realProviderAttempts':0}

def configure():
    if not cfg.get('party'):
        artifacts=sorted(ROOT.glob('browser-create-*.json'))
        assert artifacts,'Normal browser creation must run first'
        rows=json.loads(artifacts[-1].read_text())['rows']
        cfg['party']=next(x['result']['id'] for x in rows if x.get('action')=='actual browser creation');cfg['creation']='Normal browser form, no imported fiction';persist()
    context('alice')
    if not cfg.get('bobJoined'):
        code=call('alice',pb()+'/invitations','POST',{})['code'];call('bob','/redeem','POST',{'code':code});cfg['bobJoined']=True;persist()
    context('bob')
    bios={'alice':'Je suis une voyageuse habituée à entretenir des mécanismes ordinaires. Je cherche un passage et préfère vérifier les travaux avant de les déclarer terminés. Je ne décide jamais à la place de mes compagnons.',
          'bob':'Je suis un convoyeur qui a déjà dû attendre une réparation inachevée. Je viens proposer mon aide et négocier notre passage, tout en gardant mon propre choix de méthode.'}
    for who in ['alice','bob']:
        if not cfg.get(who+'Ready'):
            call(who,ep(who)+'/lobby/bio','POST',{'seatId':cfg[who]['seat'],'bio':bios[who]})
            call(who,ep(who)+'/lobby/ready','POST',{'seatId':cfg[who]['seat'],'ready':True});cfg[who+'Ready']=True;persist()
    if not cfg.get('connection'):
        cfg['connection']=call('alice','/finance/connections','POST',{'space':cfg['space'],'provider':'openai','alias':'SIMULATION contributions fidèles — aucune clé réelle','secret':'SYNTHETIC-FAITHFUL-'+secrets.token_urlsafe(24),'ceilingUsd':'1'})['id'];persist()
    if not cfg.get('grant'):
        catalog=call('alice',pb()+'/financing')['catalog'];grant=call('alice',pb()+'/financing','POST',{'credentialId':cfg['connection'],'requestId':cfg.get('financingRequestId')or'faithful-consent-'+cfg['party'],'roles':catalog['roles'],'models':['gpt-6-luna'],'modes':['flex'],'ceilingUsd':'0.5'});cfg['grant']=grant['id'];persist()
        for role in catalog['roles']:call('alice',pb()+'/financing','PATCH',{'role':role,'grantId':cfg['grant'],'model':'gpt-6-luna','mode':'flex'})
    return {'space':cfg['space'],'party':cfg['party'],'authority':'Normal invited players and organizer; no operator correction','realProviderAttempts':0}

def action(who,text,key,*,payload=None):
    """Explicit public contribution; stable command id, no automatic new retry."""
    old=cfg['commands'].get(key);v=view(who);a=cfg[who]
    body={'id':key,'native':a['native'],'actorId':a['actor'],'type':'scene','text':text,'revision':v['authority']['revision'],'payload':payload or{},'audience':'table'}
    if old:
        assert old['body']['text']==text and old['who']==who,'Command id reused incompatibly'
        return call(who,pb()+'/contributions/'+key)
    cfg['commands'][key]={'who':who,'body':body,'utc':now()};persist();t=time.monotonic()
    result=call(who,pb()+'/contributions','POST',body,status=201);cfg['commands'][key]['receipt']=result;cfg['commands'][key]['ackSeconds']=time.monotonic()-t;persist()
    deadline=time.monotonic()+180
    while time.monotonic()<deadline:
        result=call(who,pb()+'/contributions/'+key)
        if result['status']not in ['received','dispatching']:break
        time.sleep(.2)
    cfg['commands'][key].update(result=result,resultSeconds=time.monotonic()-t);persist();return result

def native_action(who,text,key,*,payload=None):
    v=view(who);body={'actorId':cfg[who]['actor'],'text':text,**(payload or{})};old=cfg['commands'].get(key)
    if old:
        assert old['who']==who and old['body']==body,'Command id reused incompatibly'
        return call(who,old['path'],'POST',old['body'],headers={'X-Command-Id':key,'X-Expected-Revision':str(old['revision'])})
    path=ep(who)+'/action';cfg['commands'][key]={'who':who,'path':path,'body':body,'revision':v['authority']['revision'],'utc':now()};persist()
    result=call(who,path,'POST',body,headers={'X-Command-Id':key,'X-Expected-Revision':str(v['authority']['revision'])});cfg['commands'][key]['receipt']=clean(result);persist();return result

def roll(who,key):
    v=view(who);pending=v.get('view',{}).get('pendingRollRequests',[]);request=next(x for x in reversed(pending)if x.get('actorId')==cfg[who]['actor']and x.get('status')=='pending');body={'actorId':cfg[who]['actor'],'requestId':request['id']}
    if request.get('formula'):body['formula']=request['formula']
    old=cfg['commands'].get(key)
    if old:assert old['body']==body,'A settled or different roll cannot be retried with this key'
    else:cfg['commands'][key]={'who':who,'path':ep(who)+'/roll','body':body,'revision':v['authority']['revision'],'utc':now()};persist()
    row=cfg['commands'][key];result=call(who,row['path'],'POST',row['body'],headers={'X-Command-Id':key,'X-Expected-Revision':str(row['revision'])});row['receipt']=clean(result);persist();return result

def save(key):
    old=cfg['commands'].get(key);body=old['body']if old else{'commandId':key};path=pb()+'/save'
    if not old:cfg['commands'][key]={'who':'alice','path':path,'body':body};persist()
    result=call('alice',path,'POST',body,headers={'X-Command-Id':key});cfg['commands'][key]['receipt']=result;cfg.setdefault('saves',{})[key]=result;persist();return result

def restore(save_key,key):
    body={'saveId':cfg['saves'][save_key]['id'],'commandId':key};old=cfg['commands'].get(key)
    if old:assert old['body']==body
    else:cfg['commands'][key]={'who':'alice','path':pb()+'/restore','body':body};persist()
    before=ledger();result=call('alice',pb()+'/restore','POST',body,headers={'X-Command-Id':key});cfg['commands'][key]['receipt']=result;persist();context('alice');context('bob');assert ledger()==before;return result

def restart():
    ident=cfg['space'];assert re.fullmatch('[a-f0-9-]{36}',ident)
    info=json.loads(subprocess.check_output(['docker','inspect','talevyr-beta-'+ident],text=True))[0]
    assert any(m.get('Source','').startswith(str(BASE/'spaces')+'/')for m in info['Mounts'])
    units=['talevyr-faithful-'+role+'-test.service'for role in ['contributions','portal','provider']];before={u:subprocess.check_output(['systemctl','show','-p','MainPID','--value',u],text=True).strip()for u in units};ledger_before=ledger()
    subprocess.run(['systemctl','stop',*units],check=True);subprocess.run(['docker','restart','talevyr-beta-'+ident],capture_output=True,check=True);subprocess.run(['systemctl','start',units[-1],units[1],units[0]],check=True)
    token=(BASE/'spaces'/ident/'bridge').read_text().strip();deadline=time.monotonic()+30
    while True:
        try:
            with httpx.Client(transport=httpx.HTTPTransport(uds=str(BASE/'spaces'/ident/'run/engine.sock')),base_url='http://engine',timeout=1)as client:client.get('/healthz',headers={'X-Beta-Bridge':token}).raise_for_status()
            response=httpx.get(URL+'/healthz',verify=False,trust_env=False,timeout=1)
            if response.status_code==200 and response.json()['sha']==SHA:break
        except(httpx.HTTPError,OSError):pass
        assert time.monotonic()<deadline,'Own stage not ready; no game command is sent'
        time.sleep(.2)
    result={'utc':now(),'beforePids':before,'afterPids':{u:subprocess.check_output(['systemctl','show','-p','MainPID','--value',u],text=True).strip()for u in units},'oldEnginePid':info['State']['Pid'],'newEnginePid':json.loads(subprocess.check_output(['docker','inspect','talevyr-beta-'+ident],text=True))[0]['State']['Pid'],'ledgerUnchanged':ledger()==ledger_before};cfg.setdefault('restarts',[]).append(result);persist();return result

def revoke():
    result=call('alice','/finance/grants/'+cfg['grant'],'DELETE',{});cfg['revokedUtc']=now();persist();return result

def select_preparation(variant='sluice',separate_second_player=False):
    assert variant in ['sluice','hoist']
    write(ROOT/'supplier-response.json',{'kind':'simulated_proposal','mode':'preparation','text':'Explicit synthetic preparation templates; actual request supplies accepted references only','variant':variant,'separateSecondPlayer':bool(separate_second_player),'source':'New authored synthetic plan, cast and opening; never historical supplier generation'},service_readable=True)
    cfg['preparationFixture']={'variant':variant,'separateSecondPlayer':bool(separate_second_player),'selectedUtc':now()};persist()
    return cfg['preparationFixture']

def collect_browser():
    known={r['id']:r for r in cfg.get('contributions',[])}
    for path in sorted(ROOT.glob('browser-*.json')):
        data=json.loads(path.read_text())
        if data.get('party') and data['party']!=cfg['party']:continue
        for row in [*data.get('rows',[]),*data.get('events',[])]:
            if row.get('action')=='actual browser save':
                cfg.setdefault('saves',{})['browser-save']=row['result'];continue
            if row.get('action')not in ['actual browser contribution','actual browser clarification successor','actual concurrent browser contribution']:continue
            receipt=row['receipt'].get('contribution',row['receipt']);ident=receipt['id']
            if receipt.get('party') and receipt['party']!=cfg['party']:continue
            current=call(row['who'],pb()+'/contributions/'+ident)
            known[ident]={'id':ident,'who':row['who'],'text':receipt['text'],'receipt':receipt,'result':current,'browserUtc':data.get('utc')or data.get('started'),'kind':'Actual Chromium input, Codex pilot'}
    cfg['contributions']=list(known.values());persist()
    return [{'id':x['id'],'who':x['who'],'status':x['result']['status']}for x in known.values()]

def choose_clarification(who):
    rows=call(who,pb()+'/contributions')['contributions']
    row=next(x for x in rows if x['status']=='needs_confirmation'and x.get('canReformulate'))
    cfg['clarification']={'id':row['id'],'text':row['text'],'who':who,'question':row.get('interpretation',{}).get('question')};persist();return cfg['clarification']

def main():
    name=sys.argv[1]
    if name=='init':return init()
    if name=='configure':return configure()
    if name=='choose-clarification':return choose_clarification(sys.argv[2])
    if name=='select-preparation':return select_preparation(sys.argv[2]if len(sys.argv)>2 else'sluice',len(sys.argv)>3 and sys.argv[3]=='separated')
    if name=='collect-browser':return collect_browser()
    if name=='view':
        v=view(sys.argv[2]);return{'actor':v.get('view',{}).get('actorId'),'locations':v.get('view',{}).get('locations'),'pendingRollRequests':v.get('view',{}).get('pendingRollRequests'),'canonicalConsequences':v.get('view',{}).get('canonicalConsequences')}
    if name=='snapshot':snapshot(sys.argv[2]);return{'captured':sys.argv[2],'simulation':True}
    if name=='restart':return restart()
    if name=='save':return save(sys.argv[2])
    if name=='restore':return restore(sys.argv[2],sys.argv[3])
    if name=='revoke':return revoke()
    if name=='ledger':return ledger()
    raise ValueError('Use documented explicit helper functions for supplier responses and actions')
if __name__=='__main__':
    try:print(json.dumps(clean(main()),ensure_ascii=False,default=str))
    except Exception as exc:print(json.dumps({'error':clean_technical_error(str(exc))},ensure_ascii=False));raise SystemExit(1)
