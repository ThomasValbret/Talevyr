"""Explicit staged switch. Use only a reviewed private plan; never switches by default.
Stage on a separate loopback port, validate, then publish on the original port.
"""
import argparse,hashlib,json,os,shutil,sqlite3,subprocess,time,urllib.request,urllib.error
from pathlib import Path
from release_tool import backup,restore,digest
from admin_access import access
os.umask(0o077)

def run(*args):return subprocess.run(list(args),check=True,stdout=subprocess.DEVNULL)
def write(p,value):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(value,indent=2));tmp.chmod(0o600);tmp.replace(p)
def req(port,path,body=None,token=None,headers=None):
 h={'Content-Type':'application/json',**(headers or {})}
 if token:h['X-Table-Capability']=token
 r=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=json.dumps(body).encode() if body is not None else None,headers=h)
 with urllib.request.urlopen(r,timeout=20) as v:return json.load(v)
def inactive(unit):return subprocess.run(['systemctl','is-active','--quiet',unit]).returncode!=0
def wait(port):
 for _ in range(200):
  try:req(port,'/healthz');return
  except Exception:time.sleep(.1)
 raise RuntimeError('Health timeout; writes remain closed on original port')
def raw(data):
 with sqlite3.connect('file:'+str(Path(data)/'db/langgraph_builder.db')+'?mode=ro',uri=True) as c:return c.execute('SELECT id,workspace_state FROM sessions').fetchall()
def choose(data):
 rows=[]
 for sid,s in raw(data):
  try:s=json.loads(s)
  except Exception:continue
  if isinstance(s,dict) and s.get('actors',{}).get('humans') and s.get('lobby',{}).get('managerCode'):rows.append((sid,s))
 assert rows,'No restored campaign with operator authority';return rows[0]
def fields(s):return {'actors':{a['id']:{'biography':a.get('biography'),'currentLocation':a.get('currentLocation')} for v in s['actors'].values() for a in v},'turn':s.get('turn')}
def probe(plan,release,data,port,unit):
 wait(port);identity=json.loads((Path(data)/'identity.json').read_text());manifest=json.loads((Path(release)/'manifest.json').read_text())
 pid=int(subprocess.check_output(['systemctl','show',unit,'-p','MainPID','--value'],text=True))
 assert identity['pid']==pid and identity['application_sha']==manifest['application_sha'] and identity['profile']=='rpg' and identity['offline']
 assert all(Path(row['path']).is_relative_to(Path(release)/'app') for row in identity['module_origins'].values())
 assert all(Path(p).resolve().is_relative_to(Path(data).resolve()) for p in identity['data_paths'].values())
 access(f'http://127.0.0.1:{port}',plan['password_file'],True)
 sid,s=choose(data);before=fields(s);token=req(port,f'/api/play/sessions/{sid}/authorize-manager',{'managerCode':s['lobby']['managerCode']})['operatorCapability']['token']
 read=req(port,f'/api/play/sessions/{sid}',token=token);assert fields(read['state'])==before
 actor=s['actors']['humans'][0]['id'];view=req(port,f'/api/play/sessions/{sid}/view?actorId={actor}',token=token)
 assert view['view']['locations']['playerLocation']==s['actors']['humans'][0].get('currentLocation'), 'Shared location/privacy contract required for rollback too'
 for path,expected in [('/api/sessions',404),(f'/api/play/sessions/{sid}/view?actorId={actor}',401)]:
  try:req(port,path);raise AssertionError('Unexpected authority success')
  except urllib.error.HTTPError as exc:assert exc.code==expected
 return {'sha':identity['application_sha'],'pid':pid,'session_digest':hashlib.sha256(sid.encode()).hexdigest()[:16],'sid':sid,'actor':actor,'token':token,'revision':read['authority']['revision']}
def stage(plan,release,data):
 cfg={'release':release,'data':data,'offline':True};write(plan['config'],cfg)
 unit=plan['unit'].removesuffix('.service')+'-stage';assert inactive(unit+'.service'),'Stage already running'
 run('systemd-run','--unit='+unit,'--property=User=root','--property=Group=root','--property=WorkingDirectory='+release+'/app','--property=Environment=TALEVYR_RELEASE_CONFIG='+plan['config'],'--property=Environment=PYTHONDONTWRITEBYTECODE=1','--property=Environment=DB_PATH='+data+'/db/langgraph_builder.db','--property=Environment=TALEVYR_CREDENTIALS_FILE='+data+'/host-config/credentials.json','--property=UMask=0077','--property=ProtectSystem=strict','--property=ProtectHome=yes','--property=ReadWritePaths='+data,'--property=InaccessiblePaths=/opt/Talevyr','--property=InaccessiblePaths=/opt/Talevyr-release','--property=NoNewPrivileges=yes','--property=CapabilityBoundingSet=',release+'/venv/bin/python','-m','uvicorn','release_runtime:create_app','--factory','--app-dir',release,'--host','127.0.0.1','--port',str(plan['stage_port']),'--workers','1','--no-access-log')
 return probe(plan,release,data,plan['stage_port'],unit+'.service')
def override(plan,release,data):
 unit=plan['unit'];dest=Path('/etc/systemd/system')/(unit+'.d')/'90-qualified-release.conf';dest.parent.mkdir(parents=True,exist_ok=True)
 text=f'''[Service]
WorkingDirectory={release}/app
ExecStart=
ExecStart={release}/venv/bin/python -m uvicorn release_runtime:create_app --factory --app-dir {release} --host 127.0.0.1 --port {plan['port']} --workers 1 --no-access-log
Environment=TALEVYR_RELEASE_CONFIG={plan['config']}
Environment=PYTHONDONTWRITEBYTECODE=1
Environment=TALEVYR_SERVER_PROFILE=rpg
Environment=DB_PATH={data}/db/langgraph_builder.db
Environment=TALEVYR_CREDENTIALS_FILE={data}/host-config/credentials.json
UMask=0077
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths={data}
InaccessiblePaths=/opt/Talevyr /opt/Talevyr-release
NoNewPrivileges=yes
CapabilityBoundingSet=
'''
 dest.write_text(text);dest.chmod(0o600)
 if plan.get('create_unit'):
  base=Path('/etc/systemd/system')/unit
  assert not base.exists(),'Recipe base unit already exists'
  base.write_text('[Unit]\nDescription=Talevyr isolated switch rehearsal\n[Service]\nType=simple\nUser=root\nGroup=root\nRestart=no\n');base.chmod(0o600)
  plan['create_unit']=False
 run('systemctl','daemon-reload')
def publish(plan,release,data):
 stageunit=plan['unit'].removesuffix('.service')+'-stage.service'
 assert not inactive(stageunit),'Validate staged process before publication'
 probe(plan,release,data,plan['stage_port'],stageunit)
 run('systemctl','stop',stageunit);override(plan,release,data);write(plan['config'],{'release':release,'data':data,'offline':True});run('systemctl','start',plan['unit'])
 return probe(plan,release,data,plan['port'],plan['unit'])
def snapshot(plan,data,target):
 config={'database':data+'/db/langgraph_builder.db','host_config':data+'/host-config','user_library':data+'/user-library','registry':data+'/registry','unit':plan['unit']};p=Path(plan['work'])/'snapshot-source.json';write(p,config);backup(p,target,True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('operation',choices=['preflight','stage','publish','rollback-code','restore']);p.add_argument('--execute',action='store_true');p.add_argument('--production',action='store_true');p.add_argument('--control',action='store_true');a=p.parse_args();plan=json.loads(Path(a.plan).read_text());work=Path(plan['work']);work.mkdir(parents=True,exist_ok=True);statepath=work/'switch-state.json';state=json.loads(statepath.read_text()) if statepath.exists() else {};started=time.monotonic()
 if plan['unit']=='talevyr.service' and a.operation!='preflight':assert a.production,'Production requires explicit --production; not used during preparation'
 if a.operation!='preflight':assert a.execute,'Execution requires --execute'
 for release in (plan['candidate'],plan['fallback']):
  root=Path(release);m=json.loads((root/'manifest.json').read_text());assert digest(root/'release_runtime.py')==m['launcher_sha256']
  assert all(digest(root/'app'/name)==value for name,value in m['files'].items())
 assert plan['stage_port']!=plan['port'] and str(plan['data']) not in ('/opt/Talevyr','/opt/Talevyr/db','/opt/Talevyr-release')
 if a.operation=='preflight' and plan['unit']=='talevyr.service':
  source=json.loads(Path(plan['source_config']).read_text());admin=Path(source['database']).with_name('_play_admin_auth.json')
  if admin.exists() and json.loads(admin.read_text()).get('configured'):
   password=Path(plan['password_file']);assert password.exists() and password.stat().st_mode&0o077==0, 'Existing owner password must be supplied via private file; no reset'
   assert hashlib.sha256(password.read_text().strip().encode()).hexdigest()==json.loads(admin.read_text())['passwordHash'], 'Supplied owner password does not match; do not stop production'
 if a.operation=='preflight':print(json.dumps({'release_hashes':'verified','unit':plan['unit'],'data':plan['data'],'stage_port':plan['stage_port'],'port':plan['port'],'will_stop_service':False}));return
 if a.operation=='stage':
  assert not Path(plan['data']).exists() and not Path(plan['final_backup']).exists(), 'Already staged or partial output exists; preserve it and resume/review, never overwrite'
  assert inactive(plan['unit'].removesuffix('.service')+'-stage.service'), 'A staged writer already exists; do not stop production'
  run('systemctl','stop',plan['unit']) if not inactive(plan['unit']) else None
  source=json.loads(Path(plan['source_config']).read_text());source['unit']=plan['unit'];write(work/'source.json',source)
  backup(work/'source.json',plan['final_backup'],True);restore(plan['final_backup'],plan['data'])
  state={'release':plan['candidate'],'data':plan['data'],'before_snapshot':plan['final_backup']}
  write(statepath,state)  # Recoverable even if staged startup/probe subsequently fails.
  result=stage(plan,plan['candidate'],plan['data'])
  if a.control:
   assert plan['unit']!='talevyr.service','No synthetic business control in production'
   headers={'X-Command-Id':'J-switch-control-once','X-Expected-Revision':str(result['revision'])};body={'actorId':result['actor'],'readingSeconds':120};path=f'/api/play/sessions/{result["sid"]}/round/pacing'
   req(plan['stage_port'],path,body,result['token'],headers);req(plan['stage_port'],path,body,result['token'],headers)
   after=req(plan['stage_port'],f'/api/play/sessions/{result["sid"]}',token=result['token']);assert after['authority']['revision']==result['revision']+1 and after['state']['tablePacing']['readingSeconds']==120;state['control_sid']=result['sid'];state['control_value']=120
 elif a.operation=='publish':result=publish(plan,state['release'],state['data'])
 else:
  assert not (work/('preserved-'+a.operation)).exists(), 'Previous post-state backup exists; do not overwrite'
  if a.operation=='restore':assert not Path(plan['recovery_data']).exists(), 'Recovery directory already exists'
  run('systemctl','stop',plan['unit'])
  stageunit=plan['unit'].removesuffix('.service')+'-stage.service'
  subprocess.run(['systemctl','stop',stageunit],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  subprocess.run(['systemctl','reset-failed',stageunit],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  assert inactive(stageunit), 'Staged writer still active'
  preserved=str(work/('preserved-'+a.operation));snapshot(plan,state['data'],preserved);state['preserved_post_data']=preserved
  if a.operation=='restore':restore(state['before_snapshot'],plan['recovery_data']);state['data']=plan['recovery_data']
  state['release']=plan['fallback'];stage(plan,state['release'],state['data']);result=publish(plan,state['release'],state['data'])
  if state.get('control_sid'):
   values={sid:json.loads(raw) for sid,raw in raw_rows(state['data'])};value=(values[state['control_sid']].get('tablePacing') or {}).get('readingSeconds');assert value==(75 if a.operation=='restore' else 120);state['observed_control_value']=value
 result={k:v for k,v in result.items() if k not in ('sid','actor','token')};result.update(operation=a.operation,seconds=time.monotonic()-started,data=state['data']);state['results']=state.get('results',[])+[result];write(statepath,state);write(a.plan,plan);print(json.dumps(result))
def raw_rows(data):return raw(data)
if __name__=='__main__':main()
