"""Supplier-only replay for the isolated world-consequence recipe.
No real key, model transport or external network is used. Normal finance, engine,
authority, validation and persistence remain in place. A root-owned fixture text
is selected explicitly between requests, never from player-controlled paths.
"""
import json,os,uuid,hashlib
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(os.environ.get('TALEVYR_BETA_ROOT','')).resolve()
assert ROOT==Path('/var/lib/talevyr-world-consequences/stage/control')
assert os.environ.get('TALEVYR_WORLD_SIMULATION')=='1'
assert not os.environ.get('OPENAI_API_KEY') and not os.environ.get('ANTHROPIC_API_KEY')
from beta import provider_transport
from branch_demo.regie import clean

def send_once(payload,secret,timeout):
    assert secret.startswith('SYNTHETIC-WORLD-'),'Real credentials are forbidden in this recipe'
    fixture=ROOT/'supplier-response.json'
    assert fixture.is_file() and not fixture.is_symlink(),'Select an explicit captured or simulated response before dispatch'
    selected=json.loads(fixture.read_text())
    assert selected.get('kind') in {'captured_replay','simulated_proposal','synthetic_probe'}
    assert isinstance(selected.get('text'),str) and selected['text'].strip()
    # No import or invocation of the real transport, SDK, fallback or preparation
    # generator. The systemd fixture unit independently forbids INET sockets.
    answer=selected['text'];inp=max(1,len(json.dumps(payload,ensure_ascii=False).encode())//4);out=max(1,len(answer.encode())//4)
    response={'id':'SIMULATED-WORLD-'+uuid.uuid4().hex,'object':'chat.completion','model':payload['model'],'service_tier':payload.get('service_tier','default'),'choices':[{'index':0,'message':{'role':'assistant','content':answer},'finish_reason':'stop'}],'usage':{'prompt_tokens':inp,'completion_tokens':out,'total_tokens':inp+out,'prompt_tokens_details':{'cached_tokens':0}},'_talevyr_simulation':True}
    with (ROOT/'supplier-simulation.jsonl').open('a')as f:
        f.write(json.dumps(clean({'utc':datetime.now(timezone.utc).isoformat(),'simulation':True,'realProviderAttempts':0,'fixtureKind':selected['kind'],'fixtureSource':selected.get('source','explicit protected fixture'),'request':payload,'response':response}),ensure_ascii=False)+'\n')
    return response

provider_transport.send_once=send_once
app=provider_transport.app
@app.on_event('startup')
def fixture_identity():
    source=Path(__file__).resolve()
    (ROOT/'transport/simulation-identity.json').write_text(json.dumps({'pid':os.getpid(),'source':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'simulation':'supplier send_once only; no real network transport','realProviderAttempts':0}))
