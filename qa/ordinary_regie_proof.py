"""Selected captured instants of the ordinary main case, no fiction mutation."""
import importlib.util,json,sqlite3,hashlib
from pathlib import Path
spec=importlib.util.spec_from_file_location('r',Path(__file__).with_name('ordinary_recipe.py'));r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
r.cfg=json.loads((r.ROOT/'cases/ordinary-canonical-completion/recipe.json').read_text())
r.login('admin');before=r.ledger();selected=[]
commands=[('contribution-5b4e3de76b38510b99ecfaf146a2b2c7','partial'),('contribution-a0dba2a7035a5ee798156eff69938883','complete')]
with sqlite3.connect('file:'+str(r.BASE/'spaces'/r.cfg['space']/'data/diagnostics.sqlite')+'?mode=ro',uri=True)as c:
 c.row_factory=sqlite3.Row
 for command,label in commands:
  row=c.execute("SELECT id,sid,payload FROM steps WHERE json_extract(payload,'$.command')=? ORDER BY rowid DESC LIMIT 1",(command,)).fetchone();assert row,label
  p=json.loads(row['payload']);selected.append({'step':row['id'],'branch':row['sid'],'label':label,'capturedSha':p.get('applicationSha')or p.get('appSha')or p.get('sha'),'command':command})
with sqlite3.connect('file:'+str(r.BASE/'spaces'/r.cfg['space']/'data/diagnostics.sqlite')+'?mode=ro',uri=True)as c:
 c.row_factory=sqlite3.Row
 row=c.execute("SELECT id,sid,payload FROM steps WHERE sid=? AND json_extract(payload,'$.path') LIKE '%/preparation/tick' ORDER BY rowid DESC LIMIT 1",(selected[0]['branch'],)).fetchone()
 if row:
  p=json.loads(row['payload']);selected.insert(0,{'step':row['id'],'branch':row['sid'],'label':'accepted-preparation','capturedSha':p.get('applicationSha'),'command':p.get('command')})
files=[];folder=r.ROOT/'exports/ordinary-main';folder.mkdir(parents=True,exist_ok=True,mode=0o700)
for item in selected:
 query='?branch='+item['branch']+'&step='+item['step'];data=r.call('admin',r.pb()+'/regie'+query);assert len(data['steps'])==1
 for fmt in ['json','html']:
  response=r.clients['admin'].get(r.URL+'/api/beta'+r.pb()+'/regie/export.'+fmt+query);assert response.status_code==200
  p=folder/(item['label']+'.'+fmt);p.write_bytes(response.content);p.chmod(0o600);files.append({'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
denials=[]
for who in ['alice','bob']:
 for suffix in ['/regie','/regie/export.json','/regie/export.html']:
  r.call(who,r.pb()+suffix,status=403);denials.append({'who':who,'path':suffix,'status':403})
assert r.ledger()==before
out={'servingSha':r.SHA,'mainCase':r.cfg['party'],'instants':selected,'privateExports':files,'denials':denials,'noInferenceOrGameMutation':True,'historicalContentNotReconstructed':True}
Path(__file__).resolve().parents[1].joinpath('qa/artifacts/vps/ordinary-preparation/regie.json').write_text(json.dumps(out,indent=2));print(json.dumps({'instants':len(selected),'privateExports':len(files),'denials':len(denials),'noInference':True}))
