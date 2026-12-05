"""Private, instance-authenticated provider boundary; never mounted on the portal.

The only upstream is the fixed textual OpenAI endpoint. Engines have neither
credentials nor network. The authority in finance owns every attempt/reservation.
"""
from __future__ import annotations
import json, os, secrets, uuid
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from beta import store

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
OPENAI_URL = 'https://api.openai.com/v1/chat/completions'
CONTEXT_FIELDS = {'space','party','account','sid','command','phase','run','step'}
OPTIONAL_CONTEXT = {'timeoutSeconds','contribution','capacityRecovery','recoveryGrantId'}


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


def classify_provider_issue(exc, *, requested_tier: str = 'flex') -> str:
    """Strict provider-issue classes. Uncertain classes must not auto-retry or zero-cost.

    Classes:
      flex_capacity        — attested Flex capacity refusal, no usable response
      http_refused         — attested HTTP refusal (4xx) without usable response
      quota                — quota / billing refusal
      rate_limit           — rate / throughput limit (not Flex capacity)
      timeout_uncertain    — timeout; outcome unknown
      response_unreceived  — response may have been produced but not received
      unknown_uncertain    — unclassified; treat as uncertain
    """
    text = str(exc or '').lower()
    tier = str(requested_tier or 'flex').lower()
    if 'resource_unavailable' in text or 'flex does not have sufficient' in text:
        return 'flex_capacity'
    if ('openai_http_429' in text or 'http 429' in text) and tier == 'flex' and (
        'resource_unavailable' in text or 'flex' in text
    ):
        return 'flex_capacity'
    if 'insufficient_quota' in text or 'exceeded your current quota' in text:
        return 'quota'
    if 'openai_http_429' in text or 'http 429' in text or 'rate_limit' in text or 'rate limit' in text:
        return 'rate_limit'
    if any(marker in text for marker in (
        'openai_http_400','openai_http_401','openai_http_403','openai_http_404',
        'http 400','http 401','http 403','http 404',
    )):
        return 'http_refused'
    if isinstance(exc, TimeoutError) or 'timeout' in text or 'timed out' in text:
        return 'timeout_uncertain'
    if any(marker in text for marker in (
        'broken pipe','connection reset','connection aborted','remote end closed',
        'incomplete read','chunkedencodingerror','server disconnected',
    )):
        return 'response_unreceived'
    return 'unknown_uncertain'


def _issue_is_definitive(issue: str) -> bool:
    return issue in {'flex_capacity','http_refused','quota','rate_limit'}


def _attempt_grant_id(ident: str) -> str:
    from beta import finance
    with finance.db() as c:
        row = c.execute('SELECT grant_id FROM financial_context WHERE attempt=?', (ident,)).fetchone()
    return str(row['grant_id'] if row else '') or ''


def _grant_allows_default(grant_id: str) -> bool:
    """Whether THIS grant (not another pool member) authorizes Standard recovery."""
    if not grant_id:
        return False
    from beta import finance
    try:
        with finance.db() as c:
            grant = c.execute('SELECT modes FROM grants WHERE id=? AND state=\'active\'', (grant_id,)).fetchone()
            return bool(grant and 'default' in json.loads(grant[0] or '[]'))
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
        issue = classify_provider_issue(exc, requested_tier=str(payload.get('service_tier') or 'flex'))
        definitive = _issue_is_definitive(issue)
        # The error is expurgated by the authoritative store before persistence.
        finished = finance.finish(ident, error=exc, definitive_failure=definitive)
        grant_id = str(finished.get('grantId') or _attempt_grant_id(ident) or '')
        # One controlled flex→default recovery: same grant, same model, only when
        # capacity was refused and that grant already authorizes default. Never
        # rotate the share pool; never auto-retry uncertain outcomes.
        if (
            not _capacity_recovered
            and payload.get('service_tier') == 'flex'
            and issue == 'flex_capacity'
            and finished.get('status') == 'failed_capacity'
            and _grant_allows_default(grant_id)
        ):
            recovered_context = dict(context)
            recovered_context['capacityRecovery'] = '1'
            recovered_context['recoveryGrantId'] = grant_id
            recovered_payload = dict(payload)
            recovered_payload['service_tier'] = 'default'
            # Keep the originally selected model; finance.validate enforces it.
            return execute(recovered_context, recovered_payload, sender=sender, _capacity_recovered=True)
        if definitive:
            detail = {
                'flex_capacity': 'Capacité Flex indisponible ; réservation libérée.',
                'quota': 'Quota fournisseur insuffisant ; réservation libérée.',
                'rate_limit': 'Débit fournisseur limité ; réservation libérée.',
                'http_refused': 'Refus HTTP fournisseur attesté ; réservation libérée.',
            }.get(issue, 'Indisponibilité fournisseur confirmée ; réservation libérée.')
        else:
            detail = 'Envoi engagé, usage non établi ; réservation conservée. Aucun renvoi automatique.'
        raise HTTPException(502, detail) from None
    result = finance.finish(ident, response=response)
    return {'attemptId': ident, 'response': response, **result}


@app.post('/infer')
def infer(body: dict, request: Request):
    if set(body) != {'context','payload'} or not isinstance(body['context'],dict) or not isinstance(body['payload'],dict):
        raise HTTPException(422, 'Contrat de transport invalide.')
    context = body['context']
    if set(context) - (CONTEXT_FIELDS | OPTIONAL_CONTEXT) or any(not isinstance(context.get(k),str) or not context[k] or len(context[k])>200 for k in CONTEXT_FIELDS):
        raise HTTPException(422, 'Contexte serveur incomplet.')
    if 'contribution' in context and (not isinstance(context['contribution'],str) or not 8<=len(context['contribution'])<=80):
        raise HTTPException(422,'Référence de contribution invalide.')
    if 'capacityRecovery' in context and str(context.get('capacityRecovery') or '') not in {'','0','1'}:
        raise HTTPException(422,'Indicateur de reprise capacité invalide.')
    if 'recoveryGrantId' in context:
        rid=str(context.get('recoveryGrantId') or '')
        if not rid or len(rid)>80:
            raise HTTPException(422,'Délégation de reprise invalide.')
    timeout=context.get('timeoutSeconds',180)
    if isinstance(timeout,bool) or not isinstance(timeout,(int,float)) or not 1<=timeout<=1800:
        raise HTTPException(422,'Timeout technique invalide.')
    authenticate(context['space'], request.headers.get('X-Beta-Bridge',''))
    return execute(context, body['payload'])


@app.get('/qualification/{space}')
def qualification_status(space:str,request:Request):
    authenticate(space,request.headers.get('X-Beta-Bridge',''))
    from beta.qualification_mandate import load
    active=load()
    if not active or active[0]['space']!=space:raise HTTPException(403,'Qualification non autorisée.')
    return {'active':True,'sha':active[0]['applicationSha'],'mandateDigest':active[1]}


@app.on_event('startup')
def identity():
    # Same authorization gate as the portal: TestClient/import must not clobber
    # the live transport attestation under /var/lib/talevyr-beta/transport.
    from beta.serving_identity import publish_transport_identity
    root = Path(os.environ.get('TALEVYR_BETA_TRANSPORT_ROOT', str(store.ROOT/'transport')))
    publish_transport_identity(transport_root=root)
