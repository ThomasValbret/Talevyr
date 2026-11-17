"""Private, instance-authenticated provider boundary; never mounted on the portal.

The only upstream is the fixed textual OpenAI endpoint. Engines have neither
credentials nor network. The authority in finance owns every attempt/reservation.
"""
from __future__ import annotations
import hashlib, json, os, secrets, uuid
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from beta import store

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
OPENAI_URL = 'https://api.openai.com/v1/chat/completions'
CONTEXT_FIELDS = {'space','party','account','sid','command','phase','run','step'}


def authenticate(space, token):
    try:
        if str(uuid.UUID(space)) != space: raise ValueError()
        expected = (store.SPACES_ROOT / space / 'bridge').read_text().strip()
    except (ValueError, OSError):
        raise HTTPException(403, 'Instance non autorisée.') from None
    if len(expected) < 60 or not secrets.compare_digest(token, expected):
        raise HTTPException(403, 'Instance non autorisée.')


def send_once(payload, secret, timeout):
    # urllib has no retry loop. Redirects are forbidden by the existing adapter.
    from branch_demo.providers import _raw_post_json
    return _raw_post_json(OPENAI_URL, payload, {'Authorization': 'Bearer '+secret}, timeout)


def execute(context, payload, sender=None):
    from beta import finance
    sender = sender or send_once
    # Buffer the one real transport. A disconnected engine does not trigger a
    # retry and cannot apply fragments before the authoritative usage is stored.
    payload = dict(payload)
    payload['stream'] = False
    payload.pop('stream_options', None)
    attempt = finance.reserve(context, payload)
    ident = attempt['id']
    if attempt['status'] == 'completed' and attempt.get('response') is not None:
        # Recheck current authority/branch even for a cached result.
        result = finance.recheck(ident)
        return {'attemptId': ident, 'response': attempt['response'], **result}
    if attempt['status'] != 'reserved':
        raise HTTPException(409, 'Issue de cet envoi incertaine ou déjà engagée : aucune réémission automatique.')
    secret = finance.engage(ident)
    try:
        response = sender(payload, secret, min(1800., max(1., float(context.get('timeoutSeconds', 180)))))
        if not isinstance(response,dict):
            raise ValueError('Réponse fournisseur non structurée.')
    except Exception as exc:
        # The error is expurgated by the authoritative store before persistence.
        finance.finish(ident, error=exc)
        raise HTTPException(502, 'Envoi engagé, usage non établi ; réservation conservée.') from None
    result = finance.finish(ident, response=response)
    return {'attemptId': ident, 'response': response, **result}


@app.post('/infer')
def infer(body: dict, request: Request):
    if set(body) != {'context','payload'} or not isinstance(body['context'],dict) or not isinstance(body['payload'],dict):
        raise HTTPException(422, 'Contrat de transport invalide.')
    context = body['context']
    if set(context) - (CONTEXT_FIELDS | {'timeoutSeconds','contribution'}) or any(not isinstance(context.get(k),str) or not context[k] or len(context[k])>200 for k in CONTEXT_FIELDS):
        raise HTTPException(422, 'Contexte serveur incomplet.')
    if 'contribution' in context and (not isinstance(context['contribution'],str) or not 8<=len(context['contribution'])<=80):
        raise HTTPException(422,'Référence de contribution invalide.')
    timeout=context.get('timeoutSeconds',180)
    if isinstance(timeout,bool) or not isinstance(timeout,(int,float)) or not 1<=timeout<=1800:
        raise HTTPException(422,'Timeout technique invalide.')
    authenticate(context['space'], request.headers.get('X-Beta-Bridge',''))
    return execute(context, body['payload'])


@app.on_event('startup')
def identity():
    root = Path(os.environ.get('TALEVYR_BETA_TRANSPORT_ROOT', str(store.ROOT/'transport')))
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    source = Path(__file__).resolve()
    from beta import finance
    from branch_demo import regie, providers
    modules={str(Path(m.__file__).resolve()):hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest() for m in (finance,store,regie,providers)}
    modules[str(source)]=hashlib.sha256(source.read_bytes()).hexdigest()
    (root/'identity.json').write_text(json.dumps({'pid':os.getpid(),'sha':os.environ.get('TALEVYR_APP_SHA','development'),'module':str(source),'moduleSha256':hashlib.sha256(source.read_bytes()).hexdigest(),'modules':modules,'endpoint':'openai-text-only','retries':0}))
