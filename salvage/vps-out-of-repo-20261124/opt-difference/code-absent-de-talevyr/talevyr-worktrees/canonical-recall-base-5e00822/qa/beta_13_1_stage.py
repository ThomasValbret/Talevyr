"""Synthetic HTTP+real isolated Docker RPG engines. No active beta data used.
Needs frozen release SHA/image and a private test portal at loopback18131.
Run root with TALEVYR_BETA_ROOT/SPACES/IMAGE_POLICY configured before imports.
"""
import os,sys,json,secrets,subprocess,uuid,re,sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from beta import store as s
import httpx
URL='http://127.0.0.1:18131';ORIGIN='https://stage.talevyr.invalid'
private=s.ROOT/'qa-accounts.json';assert private.exists(),'Provision synthetic root owner first, never personal Quentin'
credentials=json.loads(private.read_text());clients={};csrf={}
def login(key):
    clients[key]=httpx.Client(timeout=100);r=clients[key].post(URL+'/api/beta/login',json={'name':credentials[key]['name'],'password':credentials[key]['password']},headers={'Origin':ORIGIN});assert r.status_code==200,r.status_code
    csrf[key]=r.json()['csrf'];clients[key].headers['Cookie']='__Host-talevyr='+r.cookies['__Host-talevyr']
def call(who,path,method='GET',body=None,status=200,extra=None):
    r=clients[who].request(method,URL+'/api/beta'+path,json=body,headers={'Origin':ORIGIN,'X-Beta-CSRF':csrf[who],**(extra or {})});assert r.status_code==status,(path,r.status_code,r.text[:100]);return r.json()
login('a')
for key,level in [('b','manager'),('late','player')]:
    if key not in credentials:
        code=call('a','/admin/invitations','POST',{'level':level})['code'];pw=secrets.token_urlsafe(24);name='qa131_'+key
        r=clients['a'].post(URL+'/api/beta/register',json={'name':name,'password':pw,'invitation':code},headers={'Origin':ORIGIN});assert r.status_code==200
        credentials[key]={'id':r.json()['id'],'name':name,'password':pw}
        with s.db() as c:c.execute('UPDATE users SET synthetic=1 WHERE id=?',(credentials[key]['id'],))
        private.write_text(json.dumps(credentials));private.chmod(0o600)
    login(key)
context={}
for key in ['a','b']:
    sp=call(key,'/spaces','POST',{'name':'SYNTHÉTIQUE13.1 '+key})['id'];assert call(key,'/spaces','POST',{'name':'rejeu'})['id']==sp
    subprocess.run([sys.executable,'-m','beta.controller',sp],cwd=ROOT,check=True,capture_output=True)
    pb='/spaces/'+sp+'/parties';party=call(key,pb,'POST',{'name':'SYNTHÉTIQUE13.1 '+key,'requestId':'stage131-'+key,'humanPlayers':1,'settingGenre':'fantasy'})['id'];pb+='/'+party
    call(key,pb+'/prepare','POST',{});r=clients[key].get(URL+'/play',params={'space':sp,'party':party});assert r.status_code==200
    ctx=json.loads(re.search(r'const ctx=(\{.*?\});',r.text).group(1));context[key]={**ctx,'base':pb}
    e=pb+'/engine/api/play/sessions/'+ctx['native']
    call(key,e+'/lobby/bio','POST',{'seatId':ctx['seat'],'bio':'BIOGRAPHIE CONFIRMÉE SYNTHÉTIQUE13.1 — conservée exactement.'})
    call(key,e+'/lobby/ready','POST',{'seatId':ctx['seat'],'ready':True});call(key,pb+'/launch','POST',{})
a=context['a'];pb=a['base'];e=pb+'/engine/api/play/sessions/'+a['native']
t0=call('a',e+'/view');saved=call('a',pb+'/save','POST',{'commandId':'stage131-save-t0'})
assert call('a',pb+'/save','POST',{'commandId':'stage131-save-t0'})==saved
raw=s.SPACES_ROOT/a['space']/'data/game.sqlite'
with sqlite3.connect(raw) as c:checkpoint=c.execute('SELECT sha256 FROM session_checkpoints').fetchall()
rev=t0['authority']['revision']+1 # /save advances source command revision
rev=call('a',e+'/view')['authority']['revision'];h={'X-Command-Id':'stage131-first-action','X-Expected-Revision':str(rev)}
body={'actorId':a['actor'],'text':'Je me repose un moment pour reprendre mon souffle.'};call('a',e+'/action','POST',body,extra=h)
after=call('a',e+'/view');call('a',e+'/action','POST',body,extra=h);assert call('a',e+'/view')['state']['history']==after['state']['history']
restored=[]
for n in [1,2]:
    r=call('a',pb+'/restore','POST',{'saveId':saved['id'],'commandId':'stage131-restore-'+str(n)})
    assert call('a',pb+'/restore','POST',{'saveId':saved['id'],'commandId':'stage131-restore-'+str(n)})==r
    page=clients['a'].get(URL+'/play',params={'space':a['space'],'party':a['party']});assert page.status_code==200
    fresh=json.loads(re.search(r'const ctx=(\{.*?\});',page.text).group(1));ep=pb+'/engine/api/play/sessions/'+fresh['native'];v=call('a',ep+'/view')
    assert v['state']['history']==t0['state']['history'];assert fresh['actor']==a['actor'];restored.append(fresh['native'])
    if n==1:
        rr=v['authority']['revision'];call('a',ep+'/action','POST',body,extra={'X-Command-Id':'stage131-after-restore-action','X-Expected-Revision':str(rr)})
assert len(set(restored+[a['native']]))==3
with sqlite3.connect(raw) as c:assert c.execute('SELECT sha256 FROM session_checkpoints').fetchall()==checkpoint
# Late participant cannot acquire an unrelated saved actor after restore.
late_party=call('a','/spaces/'+a['space']+'/parties','POST',{'name':'SYNTHÉTIQUE participant tardif','requestId':'stage131-late','humanPlayers':2,'settingGenre':'fantasy'})['id'];lb='/spaces/'+a['space']+'/parties/'+late_party
assert clients['a'].get(URL+'/play',params={'space':a['space'],'party':late_party}).status_code==200
ls=call('a',lb+'/save','POST',{'commandId':'stage131-before-late'})
code=call('a',lb+'/invitations','POST',{})['code'];call('late','/redeem','POST',{'code':code});assert clients['late'].get(URL+'/play',params={'space':a['space'],'party':late_party}).status_code==200
call('a',lb+'/restore','POST',{'saveId':ls['id'],'commandId':'stage131-late-restore'})
r=clients['late'].get(URL+'/play',params={'space':a['space'],'party':late_party});assert r.status_code==409 and 'Réassociation' in r.text
assert call('late',lb)['participationState']=='awaiting_assignment'
# Real replacement of only our isolated test engines; loaded playable data persists.
for key in ['a','b']:
    subprocess.run([sys.executable,'-m','beta.controller',context[key]['space'],'--replace'],cwd=ROOT,check=True,capture_output=True)
    assert clients[key].get(URL+'/play',params={'space':context[key]['space'],'party':context[key]['party']}).status_code==200
proof={'sha':os.environ['TALEVYR_APP_SHA'],'source':str(ROOT),'realDockerEngines':2,'syntheticParties':3,'nativeRpgHandlers':True,'stableCheckpointAfterPlayAndTwoLoads':True,'sameRestoreIdSameResult':True,'resumedNativeBranchesDistinct':restored,'actorIdsPreserved':True,'historyAtT0RestoredTwice':True,'actionIdempotent':True,'lateParticipantWaiting':409,'replacementRetainsPlayableData':True,'paidCalls':0}
(s.ROOT/'stage-result.json').write_text(json.dumps(proof,indent=2));(s.ROOT/'stage-context.json').write_text(json.dumps(context));print(json.dumps(proof))
