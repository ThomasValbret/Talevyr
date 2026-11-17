"""One explicitly authorized Luna default availability check, frozen Flex request.
Normal authoritative reserve/engage; private instance-authenticated transport.
Diagnostic response NEVER applied to source fiction. No rerun after uncertainty.
"""
import importlib.util,json,sys,time,uuid,sqlite3,hashlib
from pathlib import Path
spec=importlib.util.spec_from_file_location('r',Path(__file__).with_name('lot17_recipe.py'));r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
assert not r.cfg.get('tierComparison'),'Keep original comparison; no automatic retry'
ledger=r.ledger();assert ledger['knownNusd']+ledger['reservedNusd']<900_000_000
with sqlite3.connect('file:'+str(r.ROOT/'finance.sqlite')+'?mode=ro',uri=True) as c:
 row=c.execute("SELECT a.id,a.payload,f.context FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE status='uncertain' AND f.native=? ORDER BY a.started DESC LIMIT 1",(r.context('bob')['native'],)).fetchone()
 assert row,'Only after observed insufficiency in current branch'
 original=json.loads(row[1]);context=json.loads(row[2]);payload=original['request'];assert payload['model']=='gpt-6-luna' and payload['service_tier']=='flex'
 frozen=json.loads(json.dumps(payload));payload['service_tier']='default';assert {k for k in payload if payload[k]!=frozen[k]}=={'service_tier'}
funding=r.call('alice',r.pb()+'/financing');roles=funding['catalog']['roles']
g=r.call('alice',r.pb()+'/financing','POST',{'credentialId':r.cfg['connection'],'requestId':'lot17-explicit-standard-availability','roles':roles,'models':['gpt-6-luna'],'modes':['default'],'ceilingUsd':'0.10'})
r.cfg['standardGrant']=g['id'];r.persist()
for role in roles:r.call('alice',r.pb()+'/financing','PATCH',{'role':role,'grantId':g['id'],'model':'gpt-6-luna','mode':'default'})
context={k:v for k,v in context.items() if k in {'space','party','sid','account','command','phase','run','step','timeoutSeconds'}}
context.update(command='lot17-tier-diagnostic-'+uuid.uuid4().hex,run='lot17-diagnostic-availability',step=uuid.uuid4().hex)
proof={'startedUtc':r.now(),'sourceAttemptId':row[0],'originalRequestSha256':hashlib.sha256(json.dumps(frozen,sort_keys=True).encode()).hexdigest(),'changedModelInputFields':['service_tier'],'originalTier':'flex','newTier':'default','model':'gpt-6-luna','context':context,'grant':g['id'],'ceilingUsd':'0.10','globalCredentialCeilingUsd':'1','appliedToGame':False,'ledgerBefore':ledger,'policy':'explicit selection, no automatic fallback; single comparison, no blind retry'}
r.cfg['tierComparison']=proof;r.persist();start=time.monotonic()
bridge=(r.s.SPACES_ROOT/r.cfg['space']/'bridge').read_text().strip()
with r.httpx.Client(transport=r.httpx.HTTPTransport(uds=str(r.ROOT/'transport/provider.sock')),base_url='http://provider',timeout=220,trust_env=False) as client:
 response=client.post('/infer',json={'context':context,'payload':payload},headers={'X-Beta-Bridge':bridge})
proof.update(endedUtc=r.now(),durationSeconds=time.monotonic()-start,status=response.status_code)
try:body=response.json()
except ValueError:body={}
if response.status_code==200:
 answer=body.get('response') or {};proof.update(attemptId=body.get('attemptId'),usage=answer.get('usage'),servedModel=answer.get('model'),servedMode=answer.get('service_tier'),finishReason=(answer.get('choices')or[{}])[0].get('finish_reason'),responseAvailable=bool((answer.get('choices')or[{}])[0].get('message',{}).get('content')),financialCost=body.get('cost'))
else:proof['error']=r.clean_technical_error(body.get('detail','Unconfirmed transport'))
proof['ledgerAfter']=r.ledger();r.cfg['tierComparison']=proof;r.persist();r.write(r.ROOT/'tier-comparison.json',proof)
print(json.dumps({k:proof[k]for k in ['status','durationSeconds','appliedToGame','responseAvailable','error','financialCost','attemptId']if k in proof},ensure_ascii=False))
