"""Isolated REAL recipe17. Protected context/credentials never printed.
Stage setup first; init; browser creation (or create API explicitly labelled);
configure; prepare; view alice|bob; text alice|bob TEXT; roll; save; restart; restore; costs; revoke.
Only text/prepare/roll may infer; no automatic unknown retry, no new key source.
"""
import os,sys,json,time,uuid,re,sqlite3,subprocess,secrets,hashlib,fcntl
from pathlib import Path
from datetime import datetime,timezone
BASE=Path('/var/lib/talevyr-lot17/stage');ROOT=BASE/'control'
assert BASE.is_dir() and os.geteuid()==0
POLICY=json.loads((BASE/'approved-image.json').read_text());SHA=POLICY['sha'];SOURCE=Path('/opt/talevyr-beta-releases')/SHA
os.environ.update(TALEVYR_BETA_ROOT=str(ROOT),TALEVYR_BETA_SPACES=str(BASE/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(ROOT/'transport'),TALEVYR_BETA_IMAGE_POLICY=str(BASE/'approved-image.json'),TALEVYR_APP_SHA=SHA,TALEVYR_BETA_URL='https://localhost:18438',DB_PATH=str(ROOT/'unused.sqlite'),TALEVYR_REGIE_DB=str(ROOT/'unused-diagnostics.sqlite'),TALEVYR_CREDENTIALS_FILE=str(ROOT/'unused-credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from beta import store as s
from branch_demo.regie import clean,clean_technical_error
import httpx
assert s.ROOT==ROOT and s.SPACES_ROOT==BASE/'spaces'
URL='https://localhost:18438';CTX=ROOT/'recipe.json'
def now():return datetime.now(timezone.utc).isoformat()
def write(p,v):
 p.parent.mkdir(exist_ok=True,parents=True);temp=p.with_suffix('.tmp-'+uuid.uuid4().hex)
 with os.fdopen(os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
 os.replace(temp,p)
accounts=json.loads((ROOT/'qa-accounts.json').read_text());cfg=json.loads(CTX.read_text()) if CTX.exists() else {'shaInitial':SHA,'startedUtc':now(),'budgetUsd':'1','commands':{},'contributions':[],'captures':[]}
clients={};csrf={}
def persist():
 with (ROOT/'recipe-journal.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  old=json.loads(CTX.read_text()) if CTX.exists() else {}
  merged={**old,**cfg};rows={r['id']:r for r in old.get('contributions',[])}
  for row in cfg.get('contributions',[]):
   value={**rows.get(row['id'],{}),**row};row.clear();row.update(value);rows[row['id']]=row
  merged['contributions']=sorted(rows.values(),key=lambda r:r.get('depositedUtc',''))
  merged['commands']={**old.get('commands',{}),**cfg.get('commands',{})}
  merged['captures']=list(dict.fromkeys(old.get('captures',[])+cfg.get('captures',[])))
  cfg.update(merged);write(CTX,merged);write(ROOT/'qa-accounts.json',accounts)

def login(who):
 c=httpx.Client(verify=False,base_url=URL,timeout=400,trust_env=False)
 saved=ROOT/('browser-'+who+'-session.json')
 if saved.exists():
  for cookie in json.loads(saved.read_text()).get('cookies',[]):
   if cookie['name']=='__Host-talevyr' and cookie.get('domain')=='localhost':c.cookies.set(cookie['name'],cookie['value'],domain='localhost.local',path='/')
  probe=c.get('/api/beta/me')
  if probe.status_code==200 and probe.json().get('user',{}).get('id')==accounts[who].get('id'):
   clients[who]=c;csrf[who]=probe.json()['csrf'];return
 r=c.post('/api/beta/login',json={k:accounts[who][k] for k in ('name','password')},headers={'Origin':URL});assert r.status_code==200,('login',who,r.status_code);clients[who]=c;csrf[who]=r.json()['csrf']
def call(who,path,method='GET',body=None,status=200,headers=None):
 if who not in clients:login(who)
 r=clients[who].request(method,'/api/beta'+path,json=body,headers={'Origin':URL,'X-Beta-CSRF':csrf[who],**(headers or {})})
 if r.status_code!=status:raise RuntimeError((path,r.status_code,clean_technical_error(r.text)[:1200]))
 return r.json()
def pb():return '/spaces/'+cfg['space']+'/parties/'+cfg['party']
def context(who):
 if who not in clients:login(who)
 r=clients[who].get('/play',params={'space':cfg['space'],'party':cfg['party']});assert r.status_code==200,(who,r.status_code)
 ctx=json.loads(re.search(r'const ctx=(\{.*?\});',r.text).group(1));cfg[who]=ctx;persist();return ctx

def ep(who):return pb()+'/engine/api/play/sessions/'+context(who)['native']
def view(who):return call(who,ep(who)+'/view')
def ledger():
 if not (ROOT/'finance.sqlite').exists():return {'count':0}
 with sqlite3.connect('file:'+str(ROOT/'finance.sqlite')+'?mode=ro',uri=True) as c:
  c.row_factory=sqlite3.Row
  rows=[dict(r) for r in c.execute('SELECT a.id,a.phase,a.status,f.bound_nusd AS bound,f.cost_nusd AS cost,a.started,a.ended,f.native,f.command FROM attempts a LEFT JOIN financial_context f ON f.attempt=a.id ORDER BY a.started')]
 return {'count':len(rows),'knownNusd':sum(r['cost'] or 0 for r in rows),'reservedNusd':sum(r['bound'] or 0 for r in rows if r['cost'] is None),'unknown':sum(r['cost'] is None for r in rows),'rows':rows}
def snapshot(label):
 values={who:clean(view(who)) for who in ['alice','bob']}
 with sqlite3.connect('file:'+str(BASE/'spaces'/cfg['space']/'data/game.sqlite')+'?mode=ro',uri=True) as c:
  r=c.execute('SELECT workspace_state,revision FROM sessions WHERE id=?',(cfg['alice']['native'],)).fetchone();canon={'state':json.loads(r[0]),'revision':r[1]}
 p=ROOT/'captures'/(label+'.json');write(p,{'utc':now(),'sha':SHA,'kind':'real OpenAI unless stage artifact explicitly marks simulation','views':values,'canonical':clean(canon),'ledger':ledger()});cfg['captures'].append(str(p));persist();return values

def command(key,who,path,body):
 old=cfg['commands'].get(key)
 if old:
  assert old['path']==path and old['body']==body and old['who']==who,'Do not redirect a stored command'
  if 'receipt' in old:return old['receipt']
  raise RuntimeError('Existing command without receipt: reconcile, no blind retry')
 old={'id':'lot17-'+uuid.uuid4().hex,'path':path,'body':body,'who':who,'startedUtc':now()};cfg['commands'][key]=old;persist()
 try:r=call(who,path,'POST',body,headers={'X-Command-Id':old['id']})
 except Exception as e:old['uncertain']=clean_technical_error(str(e));persist();raise
 old.update(receipt=clean(r),endedUtc=now());persist();return r

BRIEF='Dans une petite communauté de passage, une ressource commune suscite des intérêts divergents. Nous souhaitons une aventure de proximité, des discussions, des décisions libres et des engagements dont les conséquences peuvent revenir plus tard. Ton sobre, pas de violence obligatoire.'
def main():
 action=sys.argv[1]
 if action=='init':
  login('admin')
  for who,level in [('alice','manager'),('bob','player')]:
   if who in accounts:continue
   code=call('admin','/admin/invitations','POST',{'level':level})['code'];pw=secrets.token_urlsafe(24);name='qa17_'+who
   r=clients['admin'].post('/api/beta/register',json={'name':name,'password':pw,'invitation':code},headers={'Origin':URL});assert r.status_code==200,r.status_code
   accounts[who]={'id':r.json()['id'],'name':name,'password':pw}
   with s.db() as c:c.execute('UPDATE users SET synthetic=1 WHERE id=?',(r.json()['id'],))
   persist()
  if not cfg.get('space'):
   cfg['space']=call('alice','/spaces','POST',{'name':'RECETTE17 — qualité et continuité'})['id'];persist()
   subprocess.run([sys.executable,'-m','beta.controller',cfg['space']],cwd=SOURCE,env=os.environ,check=True,capture_output=True)
  return {'status':'accounts and isolated space ready','space':cfg['space']}
 if action=='create':
  assert not cfg.get('party'),'Retain first campaign'
  r=call('alice','/spaces/'+cfg['space']+'/parties','POST',{'name':'Recette17 — une communauté et ses engagements','requestId':'lot17-first-campaign','humanPlayers':2,'aiPlayers':0,'settingGenre':'fantasy','gmMode':'ai_gm','prepNotes':BRIEF});cfg['party']=r['id'];cfg['creation']='normal API, pilot-driven recipe';persist();return r
 if action=='configure':
  if not cfg.get('party'):
   with s.db() as c:cfg['party']=c.execute('SELECT id FROM parties WHERE space=? ORDER BY rowid LIMIT 1',(cfg['space'],)).fetchone()[0]
   cfg['creation']='normal browser form';persist()
  a=context('alice')
  if not cfg.get('bobJoined'):
   code=call('alice',pb()+'/invitations','POST',{})['code'];call('bob','/redeem','POST',{'code':code});cfg['bobJoined']=True;persist()
  b=context('bob')
  bios={'alice':'Je suis une voyageuse habituée à réparer les choses utiles et à tenir mes engagements. Je viens chercher un passage et du travail; je refuse de parler au nom de mes compagnons.','bob':'J’ai convoyé des vivres pour de petites communautés. Une promesse rompue m’a appris à demander des preuves avant de m’engager. Je veux négocier équitablement et garder mes compagnons libres de leurs choix.'}
  for who in ['alice','bob']:
   if not cfg.get(who+'Ready'):
    call(who,ep(who)+'/lobby/bio','POST',{'seatId':cfg[who]['seat'],'bio':bios[who]});call(who,ep(who)+'/lobby/ready','POST',{'seatId':cfg[who]['seat'],'ready':True});cfg[who+'Ready']=True;persist()
  if not cfg.get('connection'):
   ref=Path('/var/lib/talevyr-prompt11/recipe-key-reference').read_text().strip();record=json.loads(Path('/var/lib/talevyr-prompt11/host-config/credentials.json').read_text()).get(ref,{})
   assert record.get('provider')=='openai' and record.get('secret'),'Authorized recipe source unavailable; no fallback'
   cfg['connection']=call('alice','/finance/connections','POST',{'space':cfg['space'],'provider':'openai','alias':'Développement autorisé — recette17 seulement','secret':record['secret'],'ceilingUsd':'1'})['id'];del record,ref;persist()
  if not cfg.get('grant'):
   roles=call('alice',pb()+'/financing')['catalog']['roles'];g=call('alice',pb()+'/financing','POST',{'credentialId':cfg['connection'],'requestId':'lot17-first-consent','roles':roles,'models':['gpt-6-luna'],'modes':['flex'],'ceilingUsd':'0.65'});cfg['grant']=g['id'];persist()
   for role in roles:call('alice',pb()+'/financing','PATCH',{'role':role,'grantId':g['id'],'model':'gpt-6-luna','mode':'flex'})
  snapshot('created-before-paid-preparation');return {'status':'new explicit financing; initial 0.65/global1USD; no old grant reactivated','party':cfg['party']}
 if action=='prepare':
  n=sum(k.startswith('prepare-') for k in cfg['commands']);r=command('prepare-'+str(n),'alice',pb()+'/prepare',{});snapshot('preparation-'+str(n));return r
 if action=='launch':
  r=command('launch','alice',pb()+'/launch',{});snapshot('opening');return r
 if action=='collect-browser':
  added=[]
  known={r['id'] for r in cfg['contributions']}
  for file in sorted(ROOT.glob('browser-*.json')):
   for row in json.loads(file.read_text()).get('rows',[]):
    if row.get('action') not in ['actual browser contribution','actual browser reconsideration']:continue
    receipt=row['receipt'].get('contribution',row['receipt']);ident=receipt['id'];who=row['who']
    if ident in known:continue
    current=call(who,pb()+'/contributions/'+ident)
    cfg['contributions'].append({'id':ident,'who':who,'text':receipt['text'],'episode':cfg.get('episode','A'),'depositedUtc':json.loads(file.read_text())['utc'],'kind':'actual Chromium input, Codex limited-view pilot','native':receipt['native'],'receipt':receipt,'result':current});known.add(ident);added.append(ident)
  persist();snapshot('browser-contributions-'+str(len(cfg['contributions'])));return {'added':added}
 if action=='reconcile':
  all_rows=[]
  known={r['id']:r for r in cfg['contributions']}
  for who in ['alice','bob']:
   for row in call(who,pb()+'/contributions')['contributions']:
    item=known.get(row['id'],{'id':row['id'],'who':who,'text':row['text'],'episode':cfg.get('episode','A'),'native':row['native'],'kind':'durable receipt reconciled; no inference'})
    item['result']=row;known[row['id']]=item;all_rows.append({'id':row['id'],'who':who,'seq':row['seq'],'status':row['status'],'resultSummary':row['resultSummary']})
  cfg['contributions']=sorted(known.values(),key=lambda r:r.get('result',{}).get('seq',0));persist();return sorted(all_rows,key=lambda r:r['seq'])
 if action=='view':return view(sys.argv[2])
 if action=='text':
  who=sys.argv[2];text=sys.argv[3];v=view(who);ctx=cfg[who];ident='lot17-'+uuid.uuid4().hex
  row={'id':ident,'who':who,'text':text,'episode':cfg.get('episode','A'),'depositedUtc':now(),'kind':'Codex limited-view pilot','native':ctx['native']};cfg['contributions'].append(row);persist()
  start=time.monotonic();r=call(who,pb()+'/contributions','POST',{'id':ident,'native':ctx['native'],'actorId':ctx['actor'],'type':'scene','text':text,'revision':v['authority']['revision'],'payload':{},'audience':'table'},201);row['ackSeconds']=time.monotonic()-start;row['receipt']=clean(r);persist()
  deadline=time.monotonic()+240
  while time.monotonic()<deadline:
   r=call(who,pb()+'/contributions/'+ident)
   if r['status'] not in ['received','dispatching','waiting'] or r['status']=='waiting':break
   time.sleep(.5)
  row.update(result=clean(r),resultSeconds=time.monotonic()-start);persist();snapshot('contribution-'+str(len(cfg['contributions'])));return row
 if action=='roll':
  who=sys.argv[2];v=view(who);requests=v.get('view',{}).get('pendingRollRequests',[]) or v.get('state',{}).get('rollArbitration',{}).get('pendingRequests',[]);r=next(x for x in reversed(requests) if x.get('actorId')==cfg[who]['actor'] and x.get('status')=='pending');body={'actorId':cfg[who]['actor'],'requestId':r['id']}
  if r.get('formula'):body['formula']=r['formula']
  old=view(who);key='roll-'+r['id'];assert key not in cfg['commands'];cfg['commands'][key]={'id':'lot17-'+uuid.uuid4().hex,'revision':old['authority']['revision']};persist()
  result=call(who,ep(who)+'/roll','POST',body,headers={'X-Command-Id':cfg['commands'][key]['id'],'X-Expected-Revision':str(old['authority']['revision'])});cfg['commands'][key]['receipt']=clean(result);persist();snapshot(key);return clean(result)
 if action=='save':
  snapshot('before-save-'+str(len(cfg['contributions'])));r=command('save-'+str(len(cfg['contributions'])),'alice',pb()+'/save',cfg['commands'].get('save-'+str(len(cfg['contributions'])),{}).get('body') or {'commandId':'lot17-save-'+uuid.uuid4().hex});cfg.setdefault('saves',[]).append(r);persist();return r
 if action=='restore':
  save=cfg['saves'][int(sys.argv[2]) if len(sys.argv)>2 else -1];r=command('restore-'+uuid.uuid4().hex,'alice',pb()+'/restore',{'saveId':save['id'],'commandId':'lot17-restore-'+uuid.uuid4().hex});cfg['episode']='C';persist();snapshot('after-restore-'+str(len(cfg['captures'])));return r
 if action=='restart':
  sp=cfg['space'];assert re.fullmatch('[a-f0-9-]{36}',sp)
  beforePids={role:subprocess.check_output(['systemctl','show','-p','MainPID','--value','talevyr-lot17-'+role+'-test.service'],text=True).strip() for role in ['portal','provider','contributions']};beforeEngine=subprocess.check_output(['docker','inspect','--format','{{.State.Pid}}','talevyr-beta-'+sp],text=True).strip()
  subprocess.run(['systemctl','stop','talevyr-lot17-contributions-test.service','talevyr-lot17-portal-test.service','talevyr-lot17-provider-test.service'],check=True)
  subprocess.run(['docker','restart','talevyr-beta-'+sp],check=True,capture_output=True)
  subprocess.run(['systemctl','start','talevyr-lot17-provider-test.service','talevyr-lot17-portal-test.service','talevyr-lot17-contributions-test.service'],check=True);cfg['episode']='B'
  deadline=time.monotonic()+20
  while True:
   try:
    h=httpx.get(URL+'/healthz',verify=False,timeout=2,trust_env=False)
    if h.status_code==200 and h.json().get('sha')==SHA:break
   except (httpx.HTTPError,ValueError):pass
   assert time.monotonic()<deadline,'Own portal startup not ready; do not send a game command'
   time.sleep(.2)
  cfg.setdefault('restarts',[]).append({'utc':now(),'beforePids':beforePids,'afterPids':{role:subprocess.check_output(['systemctl','show','-p','MainPID','--value','talevyr-lot17-'+role+'-test.service'],text=True).strip()for role in ['portal','provider','contributions']},'beforeEngine':beforeEngine,'afterEngine':subprocess.check_output(['docker','inspect','--format','{{.State.Pid}}','talevyr-beta-'+sp],text=True).strip()});persist();return {'status':'actual own components and Docker restarted; no game command on read','restart':cfg['restarts'][-1]}
 if action=='reconcile-operation':
  key=sys.argv[2];old=cfg['commands'][key]
  assert key.startswith(('restore-','save-')) and old['path'].endswith(('/restore','/save')),'Only explicitly idempotent non-inference operations'
  before=ledger();result=call(old['who'],old['path'],'POST',old['body'],headers={'X-Command-Id':old['id']});old['receipt']=clean(result);old['reconciledUtc']=now();persist();assert before==ledger(),'A save/restore must not infer'
  if key.startswith('restore-'):cfg['episode']='C';persist();snapshot('restore-reconciled')
  return {'operation':key,'sameCommand':old['body']['commandId'],'receipt':result,'noInference':True}
 if action=='costs':return ledger()
 if action=='revoke':
  results=[]
  for ident in dict.fromkeys([cfg['grant']]+([cfg['standardGrant']] if cfg.get('standardGrant') else [])):
   results.append(call('alice','/finance/grants/'+ident,'DELETE',{}))
  cfg['revokedUtc']=now();persist();return {'revoked':results}
 raise ValueError('Unknown recipe command')
if __name__=='__main__':
 try:
  result=main()
  if sys.argv[1]=='text':result={k:result.get(k) for k in ['id','who','text','episode','ackSeconds','resultSeconds']}|{'status':result.get('result',{}).get('status'),'reason':result.get('result',{}).get('reason'),'resultSummary':result.get('result',{}).get('resultSummary')}
  print(json.dumps(result,ensure_ascii=False,default=str))
 except Exception as e:print(json.dumps({'error':clean_technical_error(str(e))},ensure_ascii=False));sys.exit(1)
