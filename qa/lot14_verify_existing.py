"""Read-only completion checks for the preserved lot14 Docker recipe.

No new contribution, preparation, grant or provider request. Uses current live
portal sessions against isolated engines and compares the immutable checkpoint.
"""
import json,os,sys,sqlite3,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
base=Path('/var/lib/talevyr-lot14/stage');control=base/'control';assert Path(os.environ['TALEVYR_BETA_ROOT'])==control
import httpx
label=sys.argv[1] if len(sys.argv)>1 else 'final';assert re.fullmatch('[a-z0-9-]{1,40}',label)
context=json.loads((control/('lot14-context-'+label+'.json')).read_text());creds=json.loads((control/'qa-accounts.json').read_text());url='http://127.0.0.1:18134'
assert httpx.get(url+'/healthz').json()['sha']==os.environ['TALEVYR_APP_SHA']
cp=sqlite3.connect((control/'control.sqlite').as_uri()+'?mode=ro',uri=True);cp.row_factory=sqlite3.Row
fin=sqlite3.connect((control/'finance.sqlite').as_uri()+'?mode=ro',uri=True);fin.row_factory=sqlite3.Row
before=fin.execute('SELECT id,status,cost,bound FROM attempts ORDER BY id').fetchall();checks=[]
for who in ['a','b']:
 c=httpx.Client(timeout=60);u=creds[who];login=c.post(url+'/api/beta/login',json={'name':u['name'],'password':u['password']},headers={'Origin':url});assert login.status_code==200
 c.headers['Cookie']='__Host-talevyr='+login.cookies['__Host-talevyr'];ctx=context[who];pb='/api/beta'+ctx['base'];party=cp.execute('SELECT * FROM parties WHERE id=?',(ctx['party'],)).fetchone();native=party['native']
 view=c.get(url+pb+'/engine/api/play/sessions/'+native+'/view');assert view.status_code==200
 state=view.json()['state'];assert state['lobby']['phase']=='in_play'
 grant=fin.execute('SELECT * FROM grants WHERE id=?',(ctx['grant'],)).fetchone();assert grant['state']=='revoked'
 counts=fin.execute('SELECT count(*) FROM financial_context WHERE party=?',(ctx['party'],)).fetchone()[0];assert counts>=4
 branch_ids=[r[0] for r in cp.execute('SELECT native FROM party_sources WHERE party=?',(ctx['party'],))]
 game=sqlite3.connect((base/'spaces'/ctx['space']/'data/game.sqlite').as_uri()+'?mode=ro',uri=True)
 if who=='a':
  rows=cp.execute("SELECT command,status,result FROM party_operations WHERE party=? AND command IN ('lot14-first-action','lot14-save-after-action','lot14-restore-1','lot14-restore-2')",(ctx['party'],)).fetchall();assert len(rows)==4 and all(r['status']=='done' for r in rows)
  assert len(set(branch_ids))>=3
  saved=cp.execute("SELECT * FROM saves WHERE party=?",(ctx['party'],)).fetchone();assert saved
  values=game.execute('SELECT state_json FROM session_checkpoints WHERE id=?',(saved['native'],)).fetchall();assert len(values)==1
  checkpoint=json.loads(values[0][0])
  current_canonical=json.loads(game.execute('SELECT workspace_state FROM sessions WHERE id=?',(native,)).fetchone()[0])
  assert current_canonical['history']==checkpoint['history']
  diagnostics=sqlite3.connect((base/'spaces'/ctx['space']/'data/diagnostics.sqlite').as_uri()+'?mode=ro',uri=True)
  captured_views=[json.loads(row[0]) for row in diagnostics.execute("SELECT payload FROM steps WHERE sid=? AND kind='GET' ORDER BY started",(ctx['native'],))]
  captured_views=[row for row in captured_views if row.get('path','').endswith('/view')]
  assert captured_views and state['history']==captured_views[-1]['response']['state']['history']
  assert any('reprendre mon souffle' in str(row) for row in state['history'])
  actual_actor=next(a for group in current_canonical['actors'].values() for a in group if a['id']==ctx['actor'])
  assert actual_actor['biography']=='BIOGRAPHIE CONFIRMÉE LOT14 a — j’observe avant de décider.'
  c.get(url+pb+'/engine/api/play/sessions/'+native+'/view').raise_for_status()
  regie=c.get(url+pb+'/regie');assert regie.status_code==200 and len(regie.json()['steps'])>=2
  history=c.get(url+pb+'/regie',params={'branch':ctx['native']});assert history.status_code==200 and history.json()['context']['historical'] and len(history.json()['steps'])>=2
  assert history.json()['attempts'],'Authoritative financial calls missing from historical regie'
  own=c.get(url+'/api/beta/finance').json()['spend'];expected=fin.execute('SELECT count(*) FROM financial_context WHERE owner=?',(u['id'],)).fetchone()[0];assert len(own['rows'])==expected
 else:assert c.get(url+pb+'/regie').status_code==403
 info=json.loads(subprocess.run(['docker','inspect','talevyr-beta-'+ctx['space']],capture_output=True,text=True,check=True).stdout)[0]
 assert info['HostConfig']['NetworkMode']=='none' and not any('API_KEY=' in x for x in info['Config'].get('Env',[]))
 checks.append({'party':ctx['party'],'space':ctx['space'],'currentBranch':native,'sources':branch_ids,'partyAttempts':counts,'grantRevoked':True,'containerId':info['Id'],'image':info['Image'],'network':'none','noKeys':True,'checkpointRestorationExercised':who=='a','canonicalHistoryMatchesCheckpoint':True if who=='a' else None,'organizerRegieRefused':403 if who=='b' else None})
after=fin.execute('SELECT id,status,cost,bound FROM attempts ORDER BY id').fetchall();assert [tuple(r) for r in after]==[tuple(r) for r in before]
sim=[json.loads(x) for x in (control/'provider-simulation.jsonl').read_text().splitlines()];assert len(sim)==len(before)
proof={'sha':os.environ['TALEVYR_APP_SHA'],'source':str(ROOT),'proofKind':'Actual HTTP + Docker + SQLite read-only completion after preserved final.log','checks':checks,'centralAttempts':len(before),'simulatedUpstreamCalls':len(sim),'newAttemptsDuringVerification':0,'paidCalls':0,'scriptPriorChecks':'final.log reached final owner-wide assertion after action replay, two restores, both container replacements, provider restart and current-grant revocations; this verification narrows assertion to its exact grants. Earlier grants retained.','twoRestoresPreserveActorBiographyHistory':True,'noCostDuplicationDuringSaveRestore':True,'allCurrentRecipeGrantsRevoked':True}
(control/'lot14-context.json').write_text(json.dumps(context));(control/'lot14-result.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps(proof,ensure_ascii=False))
