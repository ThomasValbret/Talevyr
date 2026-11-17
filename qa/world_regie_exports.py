"""Authorized selected-instant exports, annotations separate from fiction."""
import importlib.util,json,sqlite3,hashlib
from pathlib import Path
spec=importlib.util.spec_from_file_location('r',Path(__file__).with_name('world_recipe.py'));r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
r.login('admin');before=r.ledger();out=r.ROOT/'exports';out.mkdir(exist_ok=True,mode=0o700)
with sqlite3.connect('file:'+str(r.BASE/'spaces'/r.cfg['space']/'data/diagnostics.sqlite')+'?mode=ro',uri=True)as c:
 c.row_factory=sqlite3.Row;selected=[]
 for command,label,obs in [('world-partial-repair','repair-partial','Appui stabilisé, joint restant; état matériel partiel et accès non rétabli.'),('world-grounded-fulfillment','status-rejected-before-fix','Premier statut seul refusé invalid_commitment_shape, sans publier accomplissement.'),('world-grounded-fulfillment-reviewed','fulfilled-after-fix','Nouvelle confirmation explicite : événement de réparation pertinent, engagement accompli dans ses limites.'),('world-pressure-native-recall','after-restore-recall','Après reprise et sonde synthétique hors échanges récents, faits sélectionnés depuis la connaissance versionnée.')]:
  row=c.execute("SELECT id,sid,payload FROM steps WHERE json_extract(payload,'$.command')=? ORDER BY rowid DESC LIMIT 1",(command,)).fetchone()
  if row:selected.append({'branch':row['sid'],'step':row['id'],'label':label,'observation':obs})
assert len(selected)==4,'Recorded instants only; never reconstruct from current state'
files=[]
for step in selected:
 body={'branch':step['branch'],'step':step['step'],'observation':step['observation'],'expected':'Distinguer proposition, décision, fait appliqué et usage ultérieur; aucune reconstruction historique.','severity':'observation','hypothesis':'Replays historiques et métadonnées simulées explicitement distingués.','evidence':'qa/artifacts/vps/world-consequences/'}
 r.call('admin',r.pb()+'/regie/annotations','POST',body)
 query='?branch='+step['branch']+'&step='+step['step'];data=r.call('admin',r.pb()+'/regie'+query)
 assert len(data['steps'])==1 and data['selectedStep']==step['step']
 for suffix in ['json','html']:
  response=r.clients['admin'].get(r.URL+'/api/beta'+r.pb()+'/regie/export.'+suffix+query);assert response.status_code==200
  p=out/(step['label']+'.'+suffix);p.write_bytes(response.content);p.chmod(0o600);files.append({'label':step['label'],'format':suffix,'privatePath':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size})
assert r.ledger()==before
r.write(r.ROOT/'regie-selection.json',[selected[0],selected[-1]])
Path(__file__).resolve().parents[1].joinpath('qa/artifacts/vps/world-consequences/regie-exports.json').write_text(json.dumps({'sha':r.SHA,'instants':selected,'files':files,'annotationsSeparate':True,'noInference':True,'privateOnly':True},ensure_ascii=False,indent=2));print({'instants':len(selected),'exports':len(files),'noInference':True})
