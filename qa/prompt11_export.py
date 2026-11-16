"""Export existing recipe evidence; never makes a provider request."""
import json,os,sqlite3,sys,urllib.request,urllib.error,uuid,hashlib
from pathlib import Path
R=Path('/var/lib/talevyr-prompt11');URL='http://127.0.0.1:18031';os.umask(0o077)
c=json.loads((R/'context.json').read_text());OUT=R/'exports';OUT.mkdir(mode=0o700,exist_ok=True)
def call(path,body=None,headers=None):
    req=urllib.request.Request(URL+path,data=json.dumps(body,ensure_ascii=False).encode() if body is not None else None,headers={'Content-Type':'application/json',**(headers or {})})
    with urllib.request.urlopen(req,timeout=120) as r:return r.read()
def jsoncall(path,body=None,headers=None):return json.loads(call(path,body,headers))
admin=jsoncall('/api/play/admin/login',{'password':(R/'admin-password').read_text()})['token'];adminh={'X-Admin-Token':admin};hosth={'X-Table-Capability':c['host']}
# Explicitly stop table automation for the review instance; not a fictional action.
with sqlite3.connect('file:'+str(R/'db/campaign.sqlite')+'?mode=ro',uri=True) as db:
    raw,revision=db.execute('SELECT workspace_state,revision FROM sessions WHERE id=?',(c['sid'],)).fetchone();state=json.loads(raw)
if state.get('tablePacing',{}).get('autoEnabled',True):
    jsoncall(f'/api/play/sessions/{c["sid"]}/round/automation',{'actorId':c['seats'][0]['actor'],'enabled':False},{**hosth,'X-Command-Id':'prompt11-review-stop-automation','X-Expected-Revision':str(revision)})
b=jsoncall('/api/play/regie',headers=adminh)
notes={
1:('utilisable telle quelle','La coursière donne une condition compréhensible de consultation, sans exposer les habitants.','Réponse utile et intérêts distincts.','browser-avant-reprise.json'),
2:('à reprendre','Contribution concomitante refusée 409, non mise en file.','Ne pas assimiler réception HTTP et acceptation; raccordement de file à prévoir.','paired_contributions.py et chronologie serveur'),
3:('utilisable telle quelle','La consultation expurgée est acceptée sous condition.','Aucun transfert d’objet fictif confirmé.','intervention-03-receipt.json'),
4:('utilisable telle quelle','Accès accompagné proposé, avec consignation de chaque consultation.','Autorité fictionnelle distincte des capacités applicatives.','intervention-04-after.json'),
5:('à reprendre','Jet réel 10+3=13 contre 12, progression +1. La proposition clue reste pending: invalid_clue_shape.','Mécanique utilisable; proposition structurée non canonique à raccorder.','roll5-output.json et canonicalConsequenceProposals'),
6:('utilisable telle quelle','Méthode libre de rapprochement des dates acceptée verbalement.','Un propos accepté ne vaut pas mutation mécanique.','intervention-06-after.json'),
7:('à reprendre','Je vais est interprété comme une parole adressée au PNJ; aucune position modifiée.','Priorité de classification ou clarification d’intention à améliorer.','intervention-07-after.json'),
8:('bloquante avant correction','Le modèle narre le déplacement sans evidence dans state_changes. Le validateur retient toute mutation.','Pseudo-exemple de contrat mal formé confirmé; omission fournisseur observée.','tentative a19775145dd54253936e8ecdf58c1cab'),
9:('utilisable telle quelle','Rejeu après correction: déplacement de Jonah et du guide, autres personnages conservés.','Comparaison figée validée sur copie, puis trajet réel confirmé.','contract-comparison.json et intervention-09-after.json'),
10:('utilisable telle quelle','Question personnelle traitée sans jet ni inférence; réponse privée à son auteur.','Le contenu choisi est biographique et déjà public, pas une preuve de secret inédit.','intervention-10-receipt.json'),
11:('utilisable dans ce périmètre','Partage explicite local: acteurs autorisés Jonah et Custodian Thread. Événement absent de l’autre siège.','Valide l’audience locale; ne démontre pas une messagerie privée à distance.','separated-seat-views.json'),
12:('utilisable telle quelle','Après redémarrage, Sable propose une vérification à 02 h 14 sans déplacer Jonah ni décider pour lui.','Continuité de la campagne active vérifiée; le slot a été consulté séparément.','browser-reprise.json et intervention-12-after.json')}
annotations=[]
for row in c['interventions']:
    i=row['index'];matches=[s for s in b['steps'] if isinstance(s['payload'].get('request'),dict) and s['payload']['request'].get('text')==row['text']] if row.get('kind')!='knowledge_share' else [s for s in b['steps'] if s['payload'].get('path','').endswith('/round/share')]
    if not matches:continue
    step=matches[-1];grade,observation,hypothesis,evidence=notes[i];prefix=f'Intervention {i:02d} — '
    annotation={'observation':prefix+observation,'expected':'Parcours jouable, audience correcte, conséquences confirmées avant engagement.','severity':grade,'hypothesis':hypothesis,'evidence':evidence+'; step='+step['id']}
    if not any(x['step']==step['id'] and x['payload'].get('observation','').startswith(prefix) for x in b['annotations']):jsoncall('/api/play/regie/steps/'+step['id']+'/annotations',annotation,adminh)
    annotations.append({'index':i,'step_id':step['id'],'verdict':grade,'observation':observation,'hypothesis':hypothesis,'evidence':evidence})
for name,path,headers in [('regie.json','/api/play/regie/export.json',adminh),('regie.html','/api/play/regie/export.html',adminh),('costs.json',f'/api/play/sessions/{c["sid"]}/ai-costs/export.json',hosth)]:
    (OUT/name).write_bytes(call(path,headers=headers));(OUT/name).chmod(0o600)
# An access value must never be present in either HTML or JSON exports.
values=[c[k] for k in ['host','admin','managerCode','joinCode']]+[s['token'] for s in c['seats']]+[(R/'admin-password').read_text()]+[x['secret'] for x in json.loads((R/'host-config/credentials.json').read_text()).values()]
for p in OUT.glob('*'):
    if p.suffix in {'.html','.json'}:
        content=p.read_text();assert not any(x and x in content for x in values),'Sensitive value: '+p.name
(OUT/'interventions.json').write_text(json.dumps(annotations,ensure_ascii=False,indent=2))
# Demonstrate pure consultation: accounting reads do not change canonical workspaces or attempt count.
def fingerprint():
    with sqlite3.connect('file:'+str(R/'db/campaign.sqlite')+'?mode=ro',uri=True) as db:rows=db.execute('SELECT id,workspace_state FROM sessions ORDER BY id').fetchall()
    with sqlite3.connect(str(R/'regie.sqlite')) as db:n=db.execute('SELECT count(*) FROM attempts').fetchone()[0]
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest(),n
before=fingerprint()
for v in ['overview','roles','models','journal','export.json','page']:
    call(f'/api/play/sessions/{c["sid"]}/ai-costs/'+v,headers=hosth)
assert before==fingerprint()
summary={'interventions':annotations,'read_purity':True,'attempts':before[1],'exports':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in OUT.glob('*') if p.is_file()},'known_access_values_in_exports':False}
(R/'export-proof.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
(R/'manager-code').write_text(c['managerCode']);(R/'manager-code').chmod(0o600)
print(json.dumps({'export_files':list(summary['exports']),'contributions_annotated':len(annotations),'attempts_unchanged':before[1],'read_purity':True,'secret_scan':'passed'}))
