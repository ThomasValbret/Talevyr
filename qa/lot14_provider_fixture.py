"""SIMULATION upstream for the isolated lot14 Docker recipe, never a public mode.

Start ONLY on the recipe's private provider.sock. The real transport performs
identity, admission, atomic finance, usage storage and application checks. Only
send_once is replaced; no authority, engine, checkpoint or renderer is patched.
"""
import json, os, uuid
from datetime import datetime, timezone
from pathlib import Path
from beta import provider_transport
from qa.beta_provider import provider


def send_once(payload, secret, timeout):
    assert os.environ.get('TALEVYR_LOT14_SIMULATION') == '1', 'Explicit isolated simulation required'
    root = Path(os.environ['TALEVYR_BETA_ROOT']).resolve()
    assert root == Path('/var/lib/talevyr-lot14/stage/control') or str(root).startswith('/var/lib/talevyr-lot14/fixture-'), 'Never point simulation at published beta'
    assert secret.startswith('SYNTHETIC-LOT14-'), 'No real credentials in simulation'
    # Protected root-created fixture marker, never a browser-selectable behavior.
    # It holds only the next upstream invocation after real financial engagement.
    marker=root/'hold-next'
    if marker.exists():
        marker.unlink()
        (root/'held-entered').write_text(json.dumps({'pid':os.getpid(),'at':datetime.now(timezone.utc).isoformat(),'simulation':True,'position':'send_once entry after financial engagement'}))
        import time
        while not (root/'hold-release').exists():time.sleep(.05)
    messages=payload.get('messages') or []
    user='\n'.join(x['content'] for x in messages if x.get('role')=='user')
    try:task=json.loads(user).get('task','')
    except (ValueError, AttributeError):task='text'
    answer=provider(user_prompt=user, provider='openai', model=payload['model'])['text']
    if 'enrich_or_replace_scenario_plan' in task:
        generated=json.loads(answer)
        generated.update(hiddenTruth='Le mécanisme du signal est simplement grippé; les habitants peuvent le réparer ensemble.',
                         objective='Comprendre pourquoi le signal est interrompu et choisir si l’on souhaite aider.',
                         leadWeb=[{'id':'signal_observer','playerView':'Le mécanisme de la tour peut être observé depuis la place.','hiddenMeaning':'Le grippage est visible sans ouvrir une serrure.','front':'Veilleurs'},
                                  {'id':'signal_question','playerView':'Les veilleurs savent quand le signal a cessé.','hiddenMeaning':'Ils ont entendu le mécanisme se bloquer.','front':'Veilleurs'}])
        answer=json.dumps(generated,ensure_ascii=False)
    # Plain narration has no synthetic mechanical success. Canonical resolution
    # still belongs to the real engine/rules; preparation uses its real validators.
    encoded=json.dumps(payload,ensure_ascii=False).encode()
    usage={'prompt_tokens':max(1,len(encoded)//4),'completion_tokens':max(1,len(answer.encode())//4),'total_tokens':max(1,len(encoded)//4)+max(1,len(answer.encode())//4),'prompt_tokens_details':{'cached_tokens':0}}
    response={'id':'SIMULATED-'+uuid.uuid4().hex,'object':'chat.completion','model':payload['model'],'service_tier':payload.get('service_tier','default'),'choices':[{'index':0,'message':{'role':'assistant','content':answer},'finish_reason':'stop'}],'usage':usage,'_talevyr_simulation':True}
    log=root/'provider-simulation.jsonl'
    fd=os.open(log,os.O_WRONLY|os.O_APPEND|os.O_CREAT,0o600)
    with os.fdopen(fd,'a') as stream:stream.write(json.dumps({'at':datetime.now(timezone.utc).isoformat(),'pid':os.getpid(),'task':task,'simulation':True,'usage':usage,'model':payload['model'],'mode':payload.get('service_tier','default')})+'\n')
    return response

provider_transport.send_once=send_once
app=provider_transport.app

@app.on_event('startup')
def simulation_identity():
    import hashlib
    assert os.environ.get('TALEVYR_LOT14_SIMULATION') == '1'
    path=Path(__file__).resolve()
    root=Path(os.environ['TALEVYR_BETA_ROOT'])/'transport'
    root.mkdir(mode=0o750,exist_ok=True)
    (root/'simulation-identity.json').write_text(json.dumps({'pid':os.getpid(),'mode':'SIMULATION-UPSTREAM-ONLY','source':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'paidCalls':0}))
