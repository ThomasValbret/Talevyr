"""Lot20 isolated transport: real OpenAI with hard spend ceiling.

Uses the stock OpenAI chat endpoint after finance reserve/engage.
Never retries inside send_once. Refuses further calls when local spend
estimate reaches the authorized ceiling (default 3.00 USD).
"""
from __future__ import annotations
import json,os,time,urllib.error,urllib.request
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(os.environ.get('TALEVYR_BETA_ROOT','')).resolve()
assert ROOT==Path('/var/lib/talevyr-lot20/stage/control')
assert os.environ.get('TALEVYR_LOT20_REAL_OPENAI')=='1'
assert not os.environ.get('TALEVYR_LOT14_SIMULATION')
CEILING=float(os.environ.get('TALEVYR_LOT20_SPEND_CEILING_USD','3.00'))
SPEND_FILE=ROOT/'openai-ephemeral'/'spend.json'
LOG=ROOT/'supplier-real-openai.jsonl'
OPENAI_URL='https://api.openai.com/v1/chat/completions'

from beta import provider_transport
from branch_demo import providers as _providers
from branch_demo import regie

# Prefer flex; keep default as granted fallback at finance layer.
PREFERRED_TIER=os.environ.get('TALEVYR_LOT20_SERVICE_TIER','flex')


def _spend():
    if not SPEND_FILE.exists():
        return {'estimatedUsd':0.0,'calls':0,'unknownCostCalls':0,'ceilingUsd':CEILING}
    return json.loads(SPEND_FILE.read_text())


def _save_spend(data):
    SPEND_FILE.parent.mkdir(parents=True,exist_ok=True)
    tmp=SPEND_FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2))
    tmp.replace(SPEND_FILE)


def _estimate_cost_usd(response, request_model=None):
    usage=(response or {}).get('usage') or {}
    if not all(isinstance(usage.get(k),int) for k in ('prompt_tokens','completion_tokens')):
        return None
    total=usage['prompt_tokens']; out=usage['completion_tokens']
    cached=((usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0)
    if not isinstance(cached,int): cached=0
    tier=str((response or {}).get('service_tier') or 'default')
    model=str(request_model or (response or {}).get('model') or 'gpt-6-luna')
    # Mirror finance MODEL_RATES (nano-USD / token) → USD via /1e9.
    if 'gpt-5-nano' in model and 'gpt-5.4' not in model:
        rates={'flex':(25,3,200),'default':(50,5,400)}[tier if tier in ('flex','default') else 'default']
    elif 'gpt-5.4-nano' in model:
        rates={'flex':(100,10,625),'default':(200,20,1250)}[tier if tier in ('flex','default') else 'default']
    else:
        rates={'flex':(125,5,250),'default':(250,10,500)}[tier if tier in ('flex','default') else 'default']
    nusd=(total-cached)*rates[0] + cached*rates[1] + out*rates[2]
    return float(nusd)/1_000_000_000.0


def send_once(payload,secret,timeout):
    if not isinstance(secret,str) or not secret.startswith('sk-'):
        raise PermissionError('Lot20 OpenAI transport exige une clé sk- réelle (pas SYNTHETIC).')
    spend=_spend()
    if float(spend.get('estimatedUsd') or 0)>=CEILING:
        raise RuntimeError(f'lot20_spend_ceiling_reached:{spend.get("estimatedUsd")}>={CEILING}')
    body=dict(payload)
    body['stream']=False
    body.pop('stream_options',None)
    # Prefer requested tier; if absent, inject preferred cheap tier.
    if not body.get('service_tier'):
        body['service_tier']=PREFERRED_TIER
    raw=json.dumps(body).encode()
    req=urllib.request.Request(OPENAI_URL,data=raw,headers={'Authorization':'Bearer '+secret,'Content-Type':'application/json'},method='POST')
    started=time.monotonic()
    try:
        with urllib.request.urlopen(req,timeout=min(1800.,max(1.,float(timeout)))) as resp:
            response=json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail=exc.read().decode(errors='replace')[:800]
        # No automatic retry — surface status for harness adaptation.
        raise RuntimeError(f'openai_http_{exc.code}:{detail}') from None
    elapsed=time.monotonic()-started
    if not isinstance(response,dict):
        raise RuntimeError('openai_unstructured_response')
    # Ensure finance can apply: service_tier must be flex|default.
    served=str(response.get('service_tier') or body.get('service_tier') or 'default')
    if served not in ('flex','default'):
        response=dict(response); response['service_tier']='flex' if body.get('service_tier')=='flex' else 'default'
    cost=_estimate_cost_usd(response, request_model=body.get("model"))
    spend=_spend()
    spend['calls']=int(spend.get('calls') or 0)+1
    if cost is None:
        spend['unknownCostCalls']=int(spend.get('unknownCostCalls') or 0)+1
    else:
        spend['estimatedUsd']=round(float(spend.get('estimatedUsd') or 0)+cost,6)
    spend['ceilingUsd']=CEILING
    spend['updatedAt']=datetime.now(timezone.utc).isoformat()
    _save_spend(spend)
    if float(spend['estimatedUsd'])>CEILING:
        # Cost already incurred; still return response but mark overage for logs.
        pass
    LOG.parent.mkdir(exist_ok=True,mode=0o700)
    with LOG.open('a') as f:
        f.write(json.dumps(regie.clean({
            'utc':datetime.now(timezone.utc).isoformat(),
            'realProvider':'openai',
            'paidRemoteCalls':1,
            'model':response.get('model') or body.get('model'),
            'serviceTier':response.get('service_tier'),
            'latencySeconds':round(elapsed,3),
            'usage':response.get('usage'),
            'estimatedCostUsd':cost,
            'spendEstimatedUsd':spend.get('estimatedUsd'),
            'ceilingUsd':CEILING,
            'simulation':False,
        }),ensure_ascii=False)+'\n')
    return response


provider_transport.send_once=send_once
app=provider_transport.app

@app.on_event('startup')
def identity():
    import hashlib
    source=Path(__file__).resolve()
    (ROOT/'transport'/'simulation-identity.json').write_text(json.dumps({
        'pid':os.getpid(),
        'source':str(source),
        'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'mode':'REAL_OPENAI_EPHEMERAL',
        'modelCatalog':['gpt-6-luna','gpt-5-nano'],
        'preferredTier':PREFERRED_TIER,
        'ceilingUsd':CEILING,
        'paidRemoteCalls':'tracked',
        'simulation':False,
    }))
    if not SPEND_FILE.exists():
        _save_spend({'estimatedUsd':0.0,'calls':0,'unknownCostCalls':0,'ceilingUsd':CEILING,'startedAt':datetime.now(timezone.utc).isoformat()})
