"""Release recipe on an already-restored private copy. Never accepts active data."""
import hashlib,json,os,sqlite3,sys,time,urllib.request,urllib.error,subprocess
from pathlib import Path
from admin_access import access,call
BASE=Path('/var/lib/talevyr-j-20261115');cfg=json.loads((BASE/'candidate.json').read_text());DATA=Path(cfg['data']);URL='http://127.0.0.1:18000'
assert DATA.resolve()!=Path('/opt/Talevyr/db').resolve()
mode=sys.argv[1];cfg=json.loads((BASE/'candidate.json').read_text());identity=json.loads((DATA/'identity.json').read_text())
pid=int(subprocess.check_output(['systemctl','show','talevyr-j-'+('candidate' if 'a01c4d9' in cfg['release'] else 'fallback'),'-p','MainPID','--value'],text=True));assert identity['pid']==pid and identity['offline'] and identity['profile']=='rpg'
assert all(Path(r['path']).is_relative_to(Path(cfg['release'])/'app') for r in identity['module_origins'].values())
def req(path,body=None,token=None,headers=None):
 h={'Content-Type':'application/json',**(headers or {})}
 if token:h['X-Table-Capability']=token
 r=urllib.request.Request(URL+path,data=json.dumps(body).encode() if body is not None else None,headers=h)
 with urllib.request.urlopen(r,timeout=20) as v:return json.load(v)
def denied(path,code,body=None,headers=None):
 try:req(path,body,headers=headers);raise AssertionError('Unauthorized request accepted')
 except urllib.error.HTTPError as e:assert e.code==code,(path,e.code)
def raw(sid):
 with sqlite3.connect('file:'+str(DATA/'db/langgraph_builder.db')+'?mode=ro',uri=True) as db:return json.loads(db.execute('SELECT workspace_state FROM sessions WHERE id=?',(sid,)).fetchone()[0])
selection=json.loads((BASE/'selection.json').read_text());sid=selection['sid'];original=selection['original']
def fields(s):return {'ids':{k:[a['id'] for a in v] for k,v in s['actors'].items()},'bios':{a['id']:a.get('biography') for v in s['actors'].values() for a in v},'positions':{a['id']:a.get('currentLocation') for v in s['actors'].values() for a in v},'turn':s.get('turn')}
login=access(URL,str(BASE/'recipe-admin-password'),initialize=True)
assert req('/api/play/admin/status')['delegateCount']==0
# Idempotent normal access: no reset, same password and configured owner.
access(URL,str(BASE/'recipe-admin-password'),initialize=True)
op=req(f'/api/play/sessions/{sid}/authorize-manager',{'managerCode':original['lobby']['managerCode']})['operatorCapability']['token']
bundle=req(f'/api/play/sessions/{sid}',token=op);assert fields(bundle['state'])==fields(original),'Restored identity/biography/business data changed on read'
actor=original['actors']['humans'][0]['id'];view=req(f'/api/play/sessions/{sid}/view?actorId={actor}',token=op)
assert view['view']['actorId']==actor
denied(f'/api/play/sessions/{sid}/view?actorId={actor}',401)
denied('/api/sessions',404)
denied('/api/play/settings/models',422,{'provider':'openai','baseUrl':'https://api.openai.com'},{'X-Talevyr-Settings':'1'})
with urllib.request.urlopen(URL+'/play-assets/table.js') as r:asset=r.read()
# Match served bytes directly against the pinned artifact manifest.
m=json.loads((Path(cfg['release'])/'manifest.json').read_text());assert hashlib.sha256(asset).hexdigest()==m['files']['branch_demo_static/play-assets/table.js']
context_file=BASE/'recipe-context.json'
if mode=='candidate':
 assert view['view']['locations']['playerLocation']==original['actors']['humans'][0].get('currentLocation')
 before_revision=bundle['authority']['revision'];headers={'X-Command-Id':'J-release-control-pacing-v2','X-Expected-Revision':str(before_revision)};body={'actorId':actor,'readingSeconds':75}
 req(f'/api/play/sessions/{sid}/round/pacing',body,op,headers)
 after=req(f'/api/play/sessions/{sid}',token=op)
 req(f'/api/play/sessions/{sid}/round/pacing',body,op,headers)
 duplicate=req(f'/api/play/sessions/{sid}',token=op)
 assert after['authority']['revision']==duplicate['authority']['revision']==before_revision+1
 assert duplicate['state']['tablePacing']['readingSeconds']==75
 assert fields(duplicate['state'])==fields(original)
 # Real player authority is provisioned on a synthetic campaign in the restored DB,
 # preserving every pre-existing occupied seat and capability of the 11 campaigns.
 created=req('/api/play/bootstrap',{'campaignName':'J isolated control','humanPlayers':1,'aiPlayers':0,'gmMode':'human_gm','stagedLaunch':False,'language':'fr','managerCode':'J-control-host','joinCode':'J-control-join','seed':779})
 synthetic=created['sessionId'];joined=req(f'/api/play/sessions/{synthetic}/lobby/join',{'seatName':'J-control','password':'J-control-join'});player=joined['playerCapability']['token']
 req(f'/api/play/sessions/{synthetic}/view?actorId={joined["joinedActorId"]}',token=player)
 try:req(f'/api/play/sessions/{sid}/view?actorId={actor}',token=player);raise AssertionError('Cross-campaign accepted')
 except urllib.error.HTTPError as e:assert e.code==401
 saved=req(f'/api/play/sessions/{sid}/save',{'slotName':'j-release-rehearsal'},op,{'X-Command-Id':'J-release-save','X-Expected-Revision':str(duplicate['authority']['revision'])})
 context_file.write_text(json.dumps({'sid':sid,'actor':actor,'saved':saved['sessionId'],'synthetic':synthetic,'player':player,'syntheticActor':joined['joinedActorId'],'originalFields':fields(original)}))
elif mode=='restore':
 assert (raw(sid).get('tablePacing') or {}).get('readingSeconds')==(original.get('tablePacing') or {}).get('readingSeconds')
 with sqlite3.connect(str(DATA/'db/langgraph_builder.db')) as db:
  assert db.execute("SELECT count(*) FROM session_commands WHERE command_id='J-release-control-pacing-v2'").fetchone()[0]==0
else:
 context=json.loads(context_file.read_text());assert raw(sid)['tablePacing']['readingSeconds']==75
 assert fields(raw(sid))==context['originalFields']
 req(f'/api/play/sessions/{context["synthetic"]}/view?actorId={context["syntheticActor"]}',token=context['player'])
 if mode=='restart':
  req(f'/api/play/sessions/{sid}/load-slot',{'slotName':'j-release-rehearsal','sessionId':context['saved']},op)
  assert raw(sid)['tablePacing']['readingSeconds']==75 and fields(raw(sid))==context['originalFields']
result={'mode':mode,'application_sha':identity['application_sha'],'pid':pid,'profile':identity['profile'],'offline':True,'session_digest':hashlib.sha256(sid.encode()).hexdigest()[:16],'identifiers_bios_positions_turn_preserved':True,'admin':'normal bootstrap on initially unconfigured copy; login repeated without reset','operator':'existing manager code exchanged for capability','player':('pre-control backup restored; original seats preserved' if mode=='restore' else 'legitimate synthetic seat; original seats preserved'),'generic_route':'404','unauthorized':'401; cross campaign 401 (capability absent in target campaign)','assets_hash_verified':True,'pacing':(raw(sid).get('tablePacing') or {}).get('readingSeconds'),'paid_calls':0}
if mode=='candidate':result['command']='one revision increment despite same command replay'
(BASE/f'result-{mode}.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
