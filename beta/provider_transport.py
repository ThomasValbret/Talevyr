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


def _flex_capacity_error(exc) -> bool:
    text = str(exc or '').lower()
    if 'resource_unavailable' in text or 'flex does not have sufficient' in text:
        return True
    return ('openai_http_429' in text or 'http 429' in text) and 'flex' in text


def _grant_allows_default(context) -> bool:
    from beta import finance
    try:
        with finance.db() as c:
            sel = c.execute(
                'SELECT grant_id FROM selections WHERE party=? AND role=?',
                (str(context.get('party') or ''), str(context.get('phase') or '')),
            ).fetchone()
            if not sel:
                # Share-pool financed roles: any active pool row that allows default.
                row = c.execute(
                    "SELECT 1 FROM share_pools p JOIN grants g ON g.id=p.grant_id WHERE p.party=? AND p.role=? AND g.state='active' AND p.mode='default'",
                    (str(context.get('party') or ''), str(context.get('phase') or '')),
                ).fetchone()
                return bool(row)
            grant = c.execute('SELECT modes FROM grants WHERE id=?', (sel[0],)).fetchone()
            return bool(grant and 'default' in json.loads(grant[0]))
    except Exception:
        return False


def execute(context, payload, sender=None, *, _capacity_recovered=False):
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
        if not isinstance(response, dict):
            raise ValueError('Réponse fournisseur non structurée.')
    except Exception as exc:
        # The error is expurgated by the authoritative store before persistence.
        finished = finance.finish(ident, error=exc)
        # One controlled flex→default recovery when capacity is refused and the
        # grant already authorizes default. Never a blind multi-retry loop.
        if (
            not _capacity_recovered
            and payload.get('service_tier') == 'flex'
            and _flex_capacity_error(exc)
            and _grant_allows_default(context)
        ):
            recovered_context = dict(context)
            recovered_context['capacityRecovery'] = '1'
            recovered_payload = dict(payload)
            recovered_payload['service_tier'] = 'default'
            return execute(recovered_context, recovered_payload, sender=sender, _capacity_recovered=True)
        detail = 'Indisponibilité fournisseur confirmée ; réservation libérée.' if finished.get('definitiveFailure') else 'Envoi engagé, usage non établi ; réservation conservée.'
        raise HTTPException(502, detail) from None
    result = finance.finish(ident, response=response)
    return {'attemptId': ident, 'response': response, **result}


@app.post('/infer')
def infer(body: dict, request: Request):
    if set(body) != {'context','payload'} or not isinstance(body['context'],dict) or not isinstance(body['payload'],dict):
        raise HTTPException(422, 'Contrat de transport invalide.')
    context = body['context']
    if set(context) - (CONTEXT_FIELDS | {'timeoutSeconds','contribution','capacityRecovery'}) or any(not isinstance(context.get(k),str) or not context[k] or len(context[k])>200 for k in CONTEXT_FIELDS):
        raise HTTPException(422, 'Contexte serveur incomplet.')
    if 'contribution' in context and (not isinstance(context['contribution'],str) or not 8<=len(context['contribution'])<=80):
        raise HTTPException(422,'Référence de contribution invalide.')
    if 'capacityRecovery' in context and str(context.get('capacityRecovery') or '') not in {'','0','1'}:
        raise HTTPException(422,'Indicateur de reprise capacité invalide.')
    timeout=context.get('timeoutSeconds',180)
    if isinstance(timeout,bool) or not isinstance(timeout,(int,float)) or not 1<=timeout<=1800:
        raise HTTPException(422,'Timeout technique invalide.')
    authenticate(context['space'], request.headers.get('X-Beta-Bridge',''))
    return execute(context, body['payload'])


@app.on_event('startup')
def identity():
    root = Path(os.environ.get('TALEVYR_BETA_TRANSPORT_ROOT', str(store.ROOT/'transport')))
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    (root/'identity.json').write_text(json.dumps({
        'role': 'provider_transport',
        'sha': os.environ.get('TALEVYR_APP_SHA', ''),
        'pid': os.getpid(),
    }))
