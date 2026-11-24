"""Supplier-only simulation/barriers for OWN Lot16 Docker recipe, never production.
Identity, budgets, rules, canonical application and persistence remain real.
"""
import hashlib,json,os,re,time,uuid
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(os.environ.get('TALEVYR_BETA_ROOT','')).resolve()
assert ROOT==Path('/var/lib/talevyr-lot16/stage/control')
assert os.environ.get('TALEVYR_LOT16_SIMULATION')=='1'
from beta import provider_transport
from qa.beta_provider import provider

def send_once(payload,secret,timeout):
 assert secret.startswith('SYNTHETIC-LOT16-'),'Only a synthetic connection is admitted'
 user='\n'.join(str(x.get('content','')) for x in payload.get('messages',[]) if x.get('role')=='user')
 try:task=json.loads(user).get('task','text')
 except (ValueError,AttributeError):task='text'
 arm=ROOT/'supplier-barrier.arm'
 if task=='text' and arm.exists():
  try:label=arm.read_text().strip();assert re.fullmatch('[A-Za-z0-9_-]{1,60}',label);arm.rename(ROOT/('supplier-barrier-'+label+'.claimed'))
  except FileNotFoundError:label=None
  if label:
   entered=ROOT/('supplier-barrier-'+label+'.entered');release=ROOT/('supplier-barrier-'+label+'.release')
   entered.write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'label':label,'requestSha256':hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest(),'simulation':True}))
   start=time.monotonic()
   while not release.exists():
    if time.monotonic()-start>min(float(timeout)-1,85):raise TimeoutError('SIMULATION Lot16 supplier barrier expired without release')
    time.sleep(.05)
 replacement=ROOT/'supplier-response.txt'
 if task=='text' and replacement.exists():answer=replacement.read_text()
 else:answer=provider(user_prompt=user,provider='openai',model=payload['model'])['text']
 if 'enrich_or_replace_scenario_plan' in task:
  generated=json.loads(answer);generated.update(hiddenTruth='Le mécanisme du signal est grippé; les habitants peuvent le réparer.',objective='Comprendre pourquoi le signal est interrompu et choisir si l’on souhaite aider.',leadWeb=[{'id':'signal_observer','playerView':'Le mécanisme peut être observé depuis la place.','hiddenMeaning':'Le grippage est visible sans ouvrir de serrure.','front':'Veilleurs'},{'id':'signal_question','playerView':'Les veilleurs savent quand le signal a cessé.','hiddenMeaning':'Ils ont entendu le mécanisme se bloquer.','front':'Veilleurs'}]);answer=json.dumps(generated,ensure_ascii=False)
 encoded=json.dumps(payload,ensure_ascii=False).encode();inp=max(1,len(encoded)//4);out=max(1,len(answer.encode())//4)
 response={'id':'SIMULATED-LOT16-'+uuid.uuid4().hex,'object':'chat.completion','model':payload['model'],'service_tier':payload.get('service_tier','default'),'choices':[{'index':0,'message':{'role':'assistant','content':answer},'finish_reason':'stop'}],'usage':{'prompt_tokens':inp,'completion_tokens':out,'total_tokens':inp+out,'prompt_tokens_details':{'cached_tokens':0}},'_talevyr_simulation':True}
 with (ROOT/'supplier-simulation.jsonl').open('a') as f:f.write(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'simulation':True,'task':task,'requestSha256':hashlib.sha256(encoded).hexdigest(),'responseSha256':hashlib.sha256(answer.encode()).hexdigest()})+'\n')
 return response
provider_transport.send_once=send_once
app=provider_transport.app
@app.on_event('startup')
def fixture_identity():
 source=Path(__file__).resolve();(ROOT/'transport/simulation-identity.json').write_text(json.dumps({'pid':os.getpid(),'source':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'simulation':'supplier send_once only; protected-file controlled barriers','realProviderAttempts':0}))
