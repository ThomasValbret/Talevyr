"""Six targeted, narrative-authorized private exports, never a full-archive dump.
Run with --annotate to add idempotent diagnostic-only observations. No game RPC,
provider call, key access or personal Quentin activation is used by this helper.
"""
import importlib.util,json,re,hashlib,sqlite3,time,sys,subprocess
from pathlib import Path
from urllib.parse import urlencode
spec=importlib.util.spec_from_file_location('r',Path(__file__).with_name('lot17_recipe.py'));r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
r.login('admin');before=r.ledger();out=r.ROOT/'exports'/('selected17-'+r.now().replace(':','').replace('+',''));out.mkdir(mode=0o700,parents=True)
index_file=r.ROOT/'exports/annotations-index.json';annotated=json.loads(index_file.read_text()) if index_file.exists() else {}
with r.s.db() as c:
 branches=[row[0]for row in c.execute('SELECT native FROM party_sources WHERE party=? ORDER BY rowid',(r.cfg['party'],))]
 current=c.execute('SELECT native FROM parties WHERE id=?',(r.cfg['party'],)).fetchone()[0]
# Only small provenance/text columns are selected to find actual observed instants.
# Historical states and final requests are fetched through authorized HTTP below.
diagnostics=r.BASE/'spaces'/r.cfg['space']/'data/diagnostics.sqlite'
with sqlite3.connect(diagnostics.as_uri()+'?mode=ro',uri=True) as c:
 c.row_factory=sqlite3.Row;placeholders=','.join('?'for _ in branches)
 rows=[dict(row)for row in c.execute("SELECT id,sid,kind,started,json_extract(payload,'$.path') AS path,json_extract(payload,'$.request.text') AS declaration FROM steps WHERE sid IN ("+placeholders+") ORDER BY started,id",branches)]
selections=[];used=set()
def select(label,predicate,observation,expected,evidence,reverse=False):
 row=next((row for row in (reversed(rows) if reverse else rows) if row['id']not in used and predicate(row)),None)
 if row:
  used.add(row['id']);selections.append((label,row,observation,expected,evidence))
select('scenario-initial',lambda row:row['kind']=='checkpoint:scenario_plan','Plan initial réellement produit, conservé avant les décisions des joueurs.','Distinguer préparation envisagée et faits devenus canoniques.','qa/artifacts/vps/lot17/first-preparation.json')
select('first-consequence',lambda row:str(row['declaration']or'').startswith('Je reprends par l’appui seulement'),'Une réparation est annoncée dans la réponse; examiner son inscription et son réemploi ultérieur.','Ne pas confondre événement narratif mémorisé et propriété physique typée.','captures/contribution-7.json')
select('before-interruption',lambda row:str(row['path']or'').endswith('/save'),'État capturé lors de la première sauvegarde avant interruption.','Conserver les biographies, lieux, engagements et la provenance de branche.','recipe.json/saves')
select('after-resume',lambda row:row['sid']==current and str(row['path']or'').endswith('/view'),'Projection relue sur la branche de reprise.','Aucun ancien coût ni droit ne doit être recréé par la reprise.','captures/restore-reconciled.json')
select('delayed-commitment',lambda row:str(row['declaration']or'').startswith('Le banc tient et le canal est dégagé'),'Retour d’un engagement limité déjà exprimé par le joueur; examiner la réponse et les conséquences.','Ne pas transformer une aide ponctuelle en entretien permanent ni engager son compagnon.','captures/paired-17.json')
select('sequence-outcome',lambda row:row['sid']==current and str(row['path']or'').endswith('/action'),'Dernière intervention conservée de la séquence sur la branche courante.','Expliquer ce qui a été résolu, ce qui reste à décider et les limites effectivement observées.','recipe.json/contributions',reverse=True)
assert len(selections)==6,'Six actual distinct instants not found; do not fabricate missing observations.'
indexes={};proof=[];calls=[]
for branch in branches:
 data=r.call('admin',r.pb()+'/regie?'+urlencode({'branch':branch}));assert data['captureMode']=='selected_instant_v1'
 index={k:data.get(k)for k in ('context','timeline','runs','captureMode','exportScope')};indexes[branch]=index;r.write(out/(branch+'-index.json'),index)
for label,row,observation,expected,evidence in selections:
 branch,step=row['sid'],row['id'];query=urlencode({'branch':branch,'step':step});key=branch+':'+step+':'+label
 if '--annotate'in sys.argv and key not in annotated:
  annotated[key]=r.call('admin',r.pb()+'/regie/annotations','POST',{'branch':branch,'step':step,'observation':observation,'expected':expected,'severity':'observation','hypothesis':'Revue liée à cet instant capturé; voir les preuves de recette pour distinguer canon, fournisseur et affichage.','evidence':evidence});r.write(index_file,annotated)
 data=r.call('admin',r.pb()+'/regie?'+query);assert len(data['steps'])==1 and data['steps'][0]['id']==step and len(data['snapshots'])<=2
 response=r.clients['admin'].get(r.URL+'/api/beta'+r.pb()+'/regie/export.html',params={'branch':branch,'step':step});assert response.status_code==200
 json_response=r.clients['admin'].get(r.URL+'/api/beta'+r.pb()+'/regie/export.json',params={'branch':branch,'step':step});assert json_response.status_code==200
 export=json_response.json();assert export['selectedStep']==step and len(export['steps'])==1
 for content in (response.text,json_response.text):
  assert not re.search(r'sk-(?:proj-)?[A-Za-z0-9_-]{12,}|Bearer\s+(?!\[expurgé\])\S+',content)
  assert all(account['password']not in content for account in r.accounts.values())
 jp,hp=out/(label+'.json'),out/(label+'.html');r.write(jp,export);hp.write_text(response.text);hp.chmod(0o600)
 proof.append({'label':label,'branch':branch,'step':step,'indexCount':len(export['timeline']),'loadedSteps':len(export['steps']),'snapshots':len(export['snapshots']),'attempts':len(export['attempts']),'annotations':len(export['annotations']),'scope':export['exportScope'],'files':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}for p in [jp,hp]]})
checks=[]
for who in ['alice','bob']:
 for suffix in ['/regie','/regie/export.json','/regie/export.html']:
  r.call(who,r.pb()+suffix,status=403);checks.append({'who':who,'path':suffix,'status':403})
after=r.ledger();new_ids={row['id']for row in after['rows']}-{row['id']for row in before['rows']}
result={'utc':r.now(),'servingSha':r.SHA,'sources':proof,'access':checks,'ledgerUnchangedDuringWindow':before==after,'concurrentOtherAttemptIds':sorted(new_ids),'auditInferenceCalls':0,'privateOnly':True,'narrativePermissions':'synthetic superadministrator only; organizer/funder/player refused','capture':'Historical snapshots only; other captured instants remain in the index but are not included in each targeted export.','browserObservation':'Not supplied by this API/export recipe; see the separate real-loopback Chromium proof.'}
r.write(out/'result.json',result);r.write(r.ROOT/'regie-targeted-exports-last.json',result)
print(json.dumps({'instants':len(proof),'branches':len(branches),'refusals':len(checks),'auditInferenceCalls':0,'ledgerUnchangedDuringWindow':before==after,'privateExports':str(out)},ensure_ascii=False))
