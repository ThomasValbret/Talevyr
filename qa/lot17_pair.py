"""Two accepted pilot texts, two authenticated sessions, same observed revision.
Never auto-selects actions, rolls, or repeats an uncertain command.
"""
import importlib.util,sys,time,json,uuid
from pathlib import Path
spec=importlib.util.spec_from_file_location('r',Path(__file__).with_name('lot17_recipe.py'));r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
views={who:r.view(who) for who in ['alice','bob']};rows=[]
for who,text in zip(['alice','bob'],sys.argv[1:3],strict=True):
 ctx=r.cfg[who];ident='lot17-'+uuid.uuid4().hex;start=time.monotonic();row={'id':ident,'who':who,'text':text,'episode':r.cfg.get('episode','A'),'depositedUtc':r.now(),'kind':'separate limited-view Codex pilot, authenticated API, paired reception','native':ctx['native']};r.cfg['contributions'].append(row);r.persist()
 receipt=r.call(who,r.pb()+'/contributions','POST',{'id':ident,'native':ctx['native'],'actorId':ctx['actor'],'type':'scene','text':text,'revision':views[who]['authority']['revision'],'payload':{},'audience':'table'},201)
 row.update(receipt=receipt,ackSeconds=time.monotonic()-start);rows.append(row);r.persist()
 print(json.dumps({'who':who,'id':ident,'receivedAt':receipt['receivedAt'],'status':receipt['status'],'ackSeconds':row['ackSeconds']}),flush=True)
end=time.monotonic()+240
while time.monotonic()<end:
 for row in rows:row['result']=r.call(row['who'],r.pb()+'/contributions/'+row['id'])
 if all(row['result']['status'] not in ['received','dispatching'] for row in rows):break
 time.sleep(.5)
r.persist();r.snapshot('paired-'+str(len(r.cfg['contributions'])))
print(json.dumps([{'who':row['who'],'id':row['id'],'status':row['result']['status'],'resultSummary':row['result']['resultSummary']}for row in rows],ensure_ascii=False))
