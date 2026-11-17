"""Explicit supplier-only simulation for the isolated Lot15 Docker recipe.
Never a production mode. Identity, finance, validation and persistence stay real.
"""
import hashlib,json,os,uuid
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(os.environ.get('TALEVYR_BETA_ROOT','')).resolve()
assert ROOT==Path('/var/lib/talevyr-lot15/stage/control')
assert os.environ.get('TALEVYR_LOT15_SIMULATION')=='1'
from beta import provider_transport
from qa.beta_provider import provider

def send_once(payload,secret,timeout):
 assert secret.startswith('SYNTHETIC-LOT15-'),'Only a synthetic connection is authorized'
 messages=payload.get('messages') or []
 user='\n'.join(str(x.get('content','')) for x in messages if x.get('role')=='user')
 try:task=json.loads(user).get('task','text')
 except (ValueError,AttributeError):task='text'
 # The protected fixture file changes an explicitly authored simulated supplier
 # response, never a validator or engine result. It is not browser selectable.
 replacement=ROOT/'supplier-response.txt'
 if task=='text' and replacement.exists():answer=replacement.read_text()
 else:answer=provider(user_prompt=user,provider='openai',model=payload['model'])['text']
 if 'enrich_or_replace_scenario_plan' in task:
  generated=json.loads(answer);generated.update(hiddenTruth='Le mécanisme du signal est simplement grippé; les habitants peuvent le réparer ensemble.',objective='Comprendre pourquoi le signal est interrompu et choisir si l’on souhaite aider.',leadWeb=[{'id':'signal_observer','playerView':'Le mécanisme de la tour peut être observé depuis la place.','hiddenMeaning':'Le grippage est visible sans ouvrir une serrure.','front':'Veilleurs'},{'id':'signal_question','playerView':'Les veilleurs savent quand le signal a cessé.','hiddenMeaning':'Ils ont entendu le mécanisme se bloquer.','front':'Veilleurs'}]);answer=json.dumps(generated,ensure_ascii=False)
 encoded=json.dumps(payload,ensure_ascii=False).encode();inp=max(1,len(encoded)//4);out=max(1,len(answer.encode())//4)
 usage={'prompt_tokens':inp,'completion_tokens':out,'total_tokens':inp+out,'prompt_tokens_details':{'cached_tokens':0}}
 response={'id':'SIMULATED-LOT15-'+uuid.uuid4().hex,'object':'chat.completion','model':payload['model'],'service_tier':payload.get('service_tier','default'),'choices':[{'index':0,'message':{'role':'assistant','content':answer},'finish_reason':'stop'}],'usage':usage,'_talevyr_simulation':True}
 with (ROOT/'supplier-simulation.jsonl').open('a') as f:f.write(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'simulation':True,'task':task,'request':payload,'response':response},ensure_ascii=False)+'\n')
 return response
provider_transport.send_once=send_once
app=provider_transport.app
@app.on_event('startup')
def fixture_identity():
 source=Path(__file__).resolve();(ROOT/'transport/simulation-identity.json').write_text(json.dumps({'pid':os.getpid(),'source':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'simulation':'supplier send_once only','realProviderAttempts':0}))
