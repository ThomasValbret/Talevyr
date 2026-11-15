"""Isolated real HTTP + console + browser recipe.
python qa/lot_f_recipe.py /tmp/talevyr-f-fresh
"""
import os,sys,json,time,socket,subprocess,urllib.request,contextlib,io,sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];RUN=Path(sys.argv[1]).resolve();RUN.mkdir(parents=True,exist_ok=True)
os.environ.update(DB_PATH=str(RUN/'campaign.sqlite'),TALEVYR_CREDENTIALS_FILE=str(RUN/'credentials.json'),TALEVYR_SERVER_PROFILE='rpg')
sys.path.insert(0,str(ROOT))
if len(sys.argv)>2:
    from fastapi.testclient import TestClient
    import main
    from branch_demo import engine,providers,router
    for m in (main,engine,router):assert Path(m.__file__).resolve().is_relative_to(ROOT)
    def fake(**kw):
        with (RUN/'provider-calls.jsonl').open('a') as f:f.write(json.dumps({'prompt':kw.get('user_prompt','')})+'\n')
        return {'text':(RUN/'reply.txt').read_text() if (RUN/'reply.txt').exists() else 'OK','provider':'ollama','model':'synthetic'}
    def stream(**kw):yield {'type':'token','text':fake(**kw)['text']};yield {'type':'finish'}
    engine.call_chat_provider=providers.call_chat_provider=fake
    engine.call_chat_provider_stream=providers.call_chat_provider_stream=stream
    if sys.argv[2]=='serve':
        import uvicorn
        uvicorn.run(main.app,host='127.0.0.1',port=int(sys.argv[3]),log_level='warning');sys.exit()
    c=TestClient(main.app)
    a=c.post('/api/play/bootstrap',json={'campaignName':'F lieux','humanPlayers':2,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'language':'fr','seed':779,'managerCode':'F-host','joinCode':'F-join','setupVoteCategories':[]}).json()
    sid=a['sessionId'];host=a['operatorCapability']['token'];ctx={'sid':sid,'host':host,'modules':{m.__name__:m.__file__ for m in (main,engine,router)}}
    for name in ('Alice','Bob'):
        r=c.post(f'/api/play/sessions/{sid}/lobby/join',json={'seatName':name,'password':'F-join'});assert r.status_code==200,r.text
        j=r.json();ctx[name]={'actor':j['joinedActorId'],'seat':j['joinedSeatId'],'token':j['playerCapability']['token'],'joinPayload':j}
    from branch_demo.session_authority import authority_snapshot
    r=c.post(f'/api/play/sessions/{sid}/scene/transition',json={'location':'Atelier des cartes','objective':'Lire les cartes','elapsedMinutes':0},headers={'X-Table-Capability':host,'X-Command-Id':'F-scene-transition','X-Expected-Revision':str(authority_snapshot(sid)['revision'])});assert r.status_code==200,r.text
    st=engine._load_session_state(sid);st['scene'].update(location='Salle de débriefing',status='active',flowMode='free',clockTarget=100,progress=0,threat=0);st['runtimeTurnState']['reactionWindow']={'open':False}
    engine._get_actor_by_id(st,ctx['Alice']['actor'])['currentLocation']='Cour des archives'
    engine._get_actor_by_id(st,ctx['Bob']['actor'])['currentLocation']='CHAMBRE_PRIVEE_B'
    engine._sessions_api().update_session_workspace_state(sid,json.dumps(st))
    (RUN/'context.json').write_text(json.dumps(ctx));sys.exit()
assert not (RUN/'campaign.sqlite').exists(),'Use a fresh directory'
subprocess.run([sys.executable,__file__,str(RUN),'setup'],check=True)
ctx=json.loads((RUN/'context.json').read_text());sid=ctx['sid'];server=None
sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close();origin=f'http://127.0.0.1:{port}'
def start():
    global server
    server=subprocess.Popen([sys.executable,__file__,str(RUN),'serve',str(port)],stdout=(RUN/'server.log').open('a'),stderr=subprocess.STDOUT)
    for _ in range(100):
        try:urllib.request.urlopen(origin+'/healthz',timeout=1);return
        except Exception:time.sleep(.1)
    raise AssertionError('Test server unavailable')
def stop():
    if server:server.terminate();server.wait(timeout=10)
def api(suffix,body=None,token=None,command=None):
    headers={'Content-Type':'application/json','X-Table-Capability':token or ctx['host']}
    if command:
        snap=api('',token=ctx['host']);headers.update({'X-Command-Id':command,'X-Expected-Revision':str(snap['authority']['revision'])})
    req=urllib.request.Request(origin+'/api/play/sessions/'+sid+suffix,data=json.dumps(body).encode() if body is not None else None,headers=headers)
    with urllib.request.urlopen(req,timeout=15) as r:return json.load(r)
def persisted():
    with sqlite3.connect('file:'+str(RUN/'campaign.sqlite')+'?mode=ro',uri=True) as db:
        return json.loads(db.execute('SELECT workspace_state FROM sessions WHERE id=?',(sid,)).fetchone()[0])
def view(name):
    p=ctx[name];return api('/view?actorId='+p['actor']+'&seatId='+p['seat'],token=p['token'])
def console(name):
    p=ctx[name];r=subprocess.run([sys.executable,str(ROOT/'talevyr_console.py'),'--server',origin,'--session',sid,'--actor',p['actor'],'--command','/voir'],env={**os.environ,'TALEVYR_TABLE_TOKEN':p['token']},capture_output=True,text=True);assert r.returncode==0,r.stderr;return r.stdout
try:
    start();a=view('Alice');b=view('Bob');loc=a['view']['locations']
    assert loc=={'playerLocation':'Cour des archives','sceneLocation':'Salle de débriefing','lastPassage':{'recorded':True,'location':'Atelier des cartes','text':loc['lastPassage']['text']}}
    assert b['view']['locations']['playerLocation']=='CHAMBRE_PRIVEE_B'
    assert 'CHAMBRE_PRIVEE_B' not in json.dumps(a,ensure_ascii=False)
    first=persisted();calls=(RUN/'provider-calls.jsonl').read_text() if (RUN/'provider-calls.jsonl').exists() else ''
    for _ in range(2):view('Alice');view('Bob');console('Alice')
    assert persisted()==first,'Idle reads changed persistent state'
    assert ((RUN/'provider-calls.jsonl').read_text() if (RUN/'provider-calls.jsonl').exists() else '')==calls
    bob_output=console('Bob')
    assert 'Position de votre personnage : CHAMBRE_PRIVEE_B' in bob_output
    assert 'Position de votre personnage : Cour des archives' not in bob_output
    (RUN/'console-bob.txt').write_text(bob_output)
    output=console('Alice');assert all(x in output for x in ('Position de votre personnage : Cour des archives','Lieu de la scène : Salle de débriefing','Lieu du dernier passage inter-scène : Atelier des cartes'))
    (RUN/'console.txt').write_text(output);(RUN/'view.json').write_text(json.dumps(a,ensure_ascii=False));(RUN/'web-context.json').write_text(json.dumps({'origin':origin,**ctx}))
    # Browser tooling already installed on this VPS; no installation in this recipe.
    browser=subprocess.run(['node',str(ROOT/'qa/lot_f_browser.cjs'),str(RUN)],capture_output=True,text=True,timeout=60)
    (RUN/'browser.log').write_text(browser.stdout+browser.stderr);assert browser.returncode==0,browser.stderr
    # Transport doubles provide a proposal; the normal action validator commits it.
    api('/provider/recover',{'managerCode':'[redacted]','provider':'ollama','model':'synthetic','baseUrl':'http://127.0.0.1:11434'})
    # Provider recovery configures the existing role routing; no checkpoint or authority mock.
    (RUN/'reply.txt').write_text('Alice arrive au Moulin.\n<state_changes>'+json.dumps([{'op':'move','actorId':ctx['Alice']['actor'],'location':'Moulin','evidence':'Alice arrive au Moulin.'}])+'</state_changes>')
    api('/action',{'actorId':ctx['Alice']['actor'],'text':'Je quitte la cour et rejoins le Moulin.'},ctx['Alice']['token'],'F-move-accepted')
    moved=view('Alice')['view']['locations']
    assert moved['playerLocation']=='Moulin',persisted()['lastResolution']
    assert moved['lastPassage']==loc['lastPassage']
    (RUN/'reply.txt').write_text('Le récit mentionne le Port, mais le déplacement ne peut pas être confirmé.')
    before_move=persisted()
    api('/action',{'actorId':ctx['Alice']['actor'],'text':'Je quitte le Moulin pour le Port.'},ctx['Alice']['token'],'F-move-refused')
    refused=view('Alice')['view']['locations']
    assert refused==moved
    assert persisted()['turn']==before_move['turn']
    # A mere spoken mention is not a movement command.
    api('/action',{'actorId':ctx['Alice']['actor'],'text':'Je dis : « Le Port est loin. »'},ctx['Alice']['token'],'F-mention-location')
    assert view('Alice')['view']['locations']==moved
    movement={'accepted':moved,'refused':refused,'narrativeMention':'unchanged'}
    loc=moved
    saved=api('/save',{'slotName':'F-lieux'},command='F-save-locations')
    stop();start()  # New application process, same isolated DB.
    api('/load-slot',{'slotName':'F-lieux','sessionId':saved['sessionId']})
    assert view('Alice')['view']['locations']==loc
    resumed_console=console('Alice')
    assert 'Position de votre personnage : Moulin' in resumed_console
    assert 'Lieu du dernier passage inter-scène : Atelier des cartes' in resumed_console
    # Absence cases are fixture setup only, in a separate process while server is stopped.
    stop()
    code="""import os,sys,json;sys.path.insert(0,sys.argv[1]);from branch_demo import engine
sid=sys.argv[2];s=engine._load_session_state(sid);a=s['actors']['humans'][0];a['currentLocation']=None;s['worldContinuityRuntime']['lastTransition']['locationName']='';engine._sessions_api().update_session_workspace_state(sid,json.dumps(s))"""
    subprocess.run([sys.executable,'-c',code,str(ROOT),sid],check=True,env=os.environ);start()
    missing=view('Alice')['view']['locations'];assert missing['playerLocation'] is None and missing['lastPassage']['recorded'] and missing['lastPassage']['location'] is None
    assert 'Lieu du dernier passage inter-scène : Lieu inconnu' in console('Alice')
    subprocess.run(['node',str(ROOT/'qa/lot_f_browser.cjs'),str(RUN),'unknown'],check=True,timeout=30)
    stop();code=code.replace("a['currentLocation']=None;s['worldContinuityRuntime']['lastTransition']['locationName']=''","s['worldContinuityRuntime']['lastTransition']={};s['scene']['location']=None")
    subprocess.run([sys.executable,'-c',code,str(ROOT),sid],check=True,env=os.environ);start()
    absent=view('Alice')['view']['locations'];assert absent['lastPassage']=={'recorded':False,'location':None,'text':''}
    assert absent['sceneLocation'] is None
    assert 'Lieu de la scène : Lieu inconnu' in console('Alice')
    assert 'Aucun passage enregistré' in console('Alice')
    subprocess.run(['node',str(ROOT/'qa/lot_f_browser.cjs'),str(RUN),'absent'],check=True,timeout=30)
    (RUN/'result.json').write_text(json.dumps({'modules':ctx['modules'],'locations':a['view']['locations'],'movement':movement,'resumedLocations':loc,'missing':missing,'absent':absent,'console':'actual CLI subprocess /voir over HTTP','idleReads':'unchanged state, no provider calls','resume':'new server process + load-slot, location values and console labels retained','browser':json.loads((RUN/'browser-result.json').read_text())},ensure_ascii=False,indent=2))
    print('PASS: HTTP projection, console, web, audiences, absence and process restart')
finally:stop()
