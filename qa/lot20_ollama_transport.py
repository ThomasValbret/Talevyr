"""Lot20 isolated transport: real local Ollama LLM via finance authority.

Not a simulated fixture. Calls qwen3:8b on 127.0.0.1:11434 after finance
reserve/engage. Rejects live OpenAI secrets. Never retries on failure/429.
"""
from __future__ import annotations
import hashlib,json,os,time,urllib.error,urllib.request,uuid
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(os.environ.get('TALEVYR_BETA_ROOT','')).resolve()
assert ROOT==Path('/var/lib/talevyr-lot20/stage/control')
assert os.environ.get('TALEVYR_LOT20_REAL_OLLAMA')=='1'
assert not os.environ.get('TALEVYR_LOT14_SIMULATION')
assert not os.environ.get('OPENAI_API_KEY') and not os.environ.get('ANTHROPIC_API_KEY')

OLLAMA_CHAT='http://127.0.0.1:11434/api/chat'
OLLAMA_MODEL=os.environ.get('TALEVYR_LOT20_OLLAMA_MODEL','qwen3:8b')
SECRET_PREFIX='SYNTHETIC-LOT20-OLLAMA-'
LOG=ROOT/'supplier-real-ollama.jsonl'

from beta import provider_transport
from branch_demo.regie import clean


def _openai_messages_to_ollama(payload):
    messages=[]
    for row in payload.get('messages') or []:
        if not isinstance(row,dict):continue
        role=str(row.get('role') or 'user')
        content=row.get('content')
        if isinstance(content,list):
            content='\n'.join(str(part.get('text') or '') for part in content if isinstance(part,dict))
        messages.append({'role':role,'content':str(content or '')})
    return messages


def send_once(payload,secret,timeout):
    if not isinstance(secret,str) or not secret.startswith(SECRET_PREFIX):
        raise PermissionError('Lot20 refuse toute clé non marquée SYNTHETIC-LOT20-OLLAMA (pas de clé live).')
    messages=_openai_messages_to_ollama(payload)
    max_tokens=int(payload.get('max_completion_tokens') or payload.get('max_tokens') or 1200)
    max_tokens=max(64,min(4096,max_tokens))
    body={
        'model':OLLAMA_MODEL,
        'messages':messages,
        'stream':False,
        'think':False,
        'options':{'num_predict':max_tokens,'temperature':float(payload.get('temperature') or 0.4)},
    }
    raw=json.dumps(body).encode()
    req=urllib.request.Request(OLLAMA_CHAT,data=raw,headers={'Content-Type':'application/json'},method='POST')
    started=time.monotonic()
    try:
        with urllib.request.urlopen(req,timeout=min(1800.,max(1.,float(timeout)))) as resp:
            data=json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail=exc.read().decode(errors='replace')[:500]
        raise RuntimeError(f'ollama_http_{exc.code}:{detail}') from exc
    elapsed=time.monotonic()-started
    message=data.get('message') if isinstance(data,dict) else {}
    content=str((message or {}).get('content') or '').strip()
    if not content:
        # Fallback: some builds park text under thinking even with think:false.
        content=str((message or {}).get('thinking') or '').strip()
    if not content:
        raise RuntimeError('ollama_empty_content')
    prompt_tokens=int(data.get('prompt_eval_count') or max(1,len(raw)//4))
    completion_tokens=int(data.get('eval_count') or max(1,len(content.encode())//4))
    # Finance only applies responses whose service_tier is in the grant modes
    # (flex/default). Advertise the requested tier; real backend remains Ollama.
    requested_tier=str(payload.get('service_tier') or 'default')
    if requested_tier not in ('flex','default'):
        requested_tier='default'
    response={
        'id':'OLLAMA-LOT20-'+uuid.uuid4().hex,
        'object':'chat.completion',
        'model':str(payload.get('model') or OLLAMA_MODEL),
        'service_tier':requested_tier,
        'choices':[{'index':0,'message':{'role':'assistant','content':content},'finish_reason':'stop'}],
        'usage':{
            'prompt_tokens':prompt_tokens,
            'completion_tokens':completion_tokens,
            'total_tokens':prompt_tokens+completion_tokens,
            'prompt_tokens_details':{'cached_tokens':0},
        },
        '_talevyr_lot20':{
            'realProvider':'ollama_local',
            'requestedModel':payload.get('model'),
            'servedModel':OLLAMA_MODEL,
            'servedTierAdvertised':requested_tier,
            'latencySeconds':round(elapsed,3),
            'simulation':False,
            'paidRemoteCalls':0,
        },
    }
    LOG.parent.mkdir(exist_ok=True,mode=0o700)
    with LOG.open('a') as f:
        f.write(json.dumps(clean({
            'utc':datetime.now(timezone.utc).isoformat(),
            'realProvider':'ollama_local',
            'paidRemoteCalls':0,
            'model':OLLAMA_MODEL,
            'latencySeconds':round(elapsed,3),
            'promptTokens':prompt_tokens,
            'completionTokens':completion_tokens,
            'requestBytes':len(raw),
            'responseChars':len(content),
        }),ensure_ascii=False)+'\n')
    return response


provider_transport.send_once=send_once
app=provider_transport.app

@app.on_event('startup')
def fixture_identity():
    source=Path(__file__).resolve()
    (ROOT/'transport/simulation-identity.json').write_text(json.dumps({
        'pid':os.getpid(),
        'source':str(source),
        'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'mode':'REAL_LOCAL_OLLAMA',
        'model':OLLAMA_MODEL,
        'endpoint':OLLAMA_CHAT,
        'paidRemoteCalls':0,
        'simulation':False,
    }))
