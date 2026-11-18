"""Export only via the existing narrative-authorized API to protected recipe files.
No inference, no capability URL and no change to fiction. Synthetic audit account.
"""
import importlib.util,json,urllib.parse
from pathlib import Path
repo=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('q',repo/'qa/autonomous_recipe.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
data=q.call('admin',q.pb()+'/regie')
branches=[]
# Current and historical native IDs are read from own immutable captures, not
# guessed from a directory name or a reconstructed historical state.
for path in sorted((q.ROOT/'captures').glob('*.json')):
 capture=json.loads(path.read_text());native=capture.get('canonical',{}).get('sessionId')
 if native and native not in branches:branches.append(native)
proof=[]
for branch in branches:
 query='?branch='+urllib.parse.quote(branch,safe='')
 bundle=q.call('admin',q.pb()+'/regie'+query)
 out=q.ROOT/'exports'/branch;out.mkdir(parents=True,exist_ok=True,mode=0o700)
 q.write(out/'regie.json',q.call('admin',q.pb()+'/regie/export.json'+query))
 response=q.clients['admin'].get('/api/beta'+q.pb()+'/regie/export.html'+query)
 assert response.status_code==200
 path=out/'regie.html';path.write_text(response.text);path.chmod(0o600)
 assert 'PRIVATE_SYNTHETIC_NPC_'not in response.text
 proof.append({'branch':branch,'privateDirectory':str(out),'selectedStep':bundle.get('selectedStep'),'capturedInstants':len(bundle.get('timeline',[])),'authorizedExport':True})
# Access boundaries are exercised directly, including narrative exports.
for who in ['alice','bob']:
 for suffix in ['/regie','/regie/export.json','/regie/export.html']:
  q.call(who,q.pb()+suffix,status=403)
print(json.dumps({'exports':proof,'ordinaryOrganizerFunderAndPlayerDenied':True,'inferenceCalls':0},ensure_ascii=False))
q.write(q.ROOT/'export-proof.json',{'utc':q.now(),'exports':proof,'ordinaryOrganizerFunderAndPlayerDenied':True,'inferenceCalls':0})
