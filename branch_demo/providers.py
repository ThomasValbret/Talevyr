from __future__ import annotations

import json
import os
import math
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Any
from branch_demo.provider_credentials import resolve_key, endpoint

from core.provider_contracts import (
    normalize_provider,
    openai_compatible_provider_families,
    provider_default_api_base_url,
    provider_default_api_key_env,
)


class ProviderCallError(RuntimeError):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _urlopen(request, *, timeout):
    # Never forward a stored bearer credential to a redirect destination.
    return urllib.request.build_opener(_NoRedirect).open(request, timeout=timeout)


def _safe_http_error(exc):
    messages = {401: 'Clé refusée par le fournisseur.', 403: 'Accès refusé : vérifiez les droits de la clé et du modèle.',
                404: 'Modèle ou route introuvable chez ce fournisseur.', 429: 'Quota ou limite de débit atteint chez le fournisseur.',
                400: 'Le fournisseur refuse les paramètres de ce modèle. Essayez un autre modèle compatible texte.'}
    detail = ''
    try:
        body = exc.read().decode('utf-8', errors='replace')[:800]
        if body:
            detail = ':' + body
    except Exception:
        detail = ''
    # Preserve a machine-readable prefix so transport/finance can classify definitive
    # capacity refusals (flex resource_unavailable) without treating them as uncertain.
    return f'openai_http_{exc.code}:{detail or messages.get(exc.code, "Le fournisseur n’a pas pu traiter la requête.")}'


def _key(provider, base_url='', api_key_env=''):
    if os.environ.get('TALEVYR_PROVIDER_SOCKET'):
        if normalize_provider(provider) != 'openai':
            raise ProviderCallError('Ce fournisseur ne dispose pas de transport délégué.')
        return 'controlled-transport-no-credential'
    try:
        from branch_demo.regie import identify_connection
        identify_connection(provider,api_key_env or '')
        return resolve_key(provider, base_url or '', api_key_env or '')
    except ValueError as exc:
        raise ProviderCallError(str(exc)) from None


def _openai_payload(model, system_prompt, user_prompt, temperature, token_limit, *, stream=False):
    payload = {'model': model, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_prompt}]}
    if stream:
        payload['stream'] = True
    # Recent reasoning models reject temperature and the legacy max_tokens.
    reasoning = model.startswith(('o1', 'o3', 'o4', 'gpt-5', 'gpt-6'))
    if not reasoning:
        payload['temperature'] = temperature
    if token_limit > 0:
        payload['max_completion_tokens'] = token_limit
    return payload


def _raw_post_json(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None, timeout: float = 12.0) -> dict[str, Any]:
    data = json.dumps(payload).encode('utf-8')
    request = urllib.request.Request(url, data=data, method='POST')
    request.add_header('Content-Type', 'application/json')
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with _urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        raise ProviderCallError(_safe_http_error(exc)) from None
    except urllib.error.URLError as exc:
        raise ProviderCallError(str(exc.reason)) from exc
    except (TimeoutError, ValueError):
        raise ProviderCallError('Le fournisseur n’a pas répondu à temps ou sa réponse est illisible.') from None


OPENAI_COMPAT_FAMILIES = set(openai_compatible_provider_families()) | {'openai_compat', 'lm_studio', 'llama_cpp'}


def _ollama_api_url(base_url: str, endpoint: str) -> str:
    base = str(base_url or '').rstrip('/')
    suffix = str(endpoint or '').strip('/')
    if base.endswith('/api'):
        return f"{base}/{suffix}"
    return f"{base}/api/{suffix}"


def _ollama_headers(normalized_provider: str, api_key_env: str | None = None, base_url: str = '') -> dict[str, str]:
    if normalized_provider != 'ollama_cloud' and not api_key_env:
        return {}
    env_name = api_key_env or provider_default_api_key_env(normalized_provider)
    api_key = _key(normalized_provider, base_url, env_name)
    if not api_key and normalized_provider == 'ollama_cloud':
        raise ProviderCallError(f'Missing API key environment variable: {env_name}')
    return {'Authorization': f'Bearer {api_key}'} if api_key else {}


def _raw_post_json_lines(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None, timeout: float = 12.0) -> Iterator[str]:
    data = json.dumps(payload).encode('utf-8')
    request = urllib.request.Request(url, data=data, method='POST')
    request.add_header('Content-Type', 'application/json')
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with _urlopen(request, timeout=timeout) as response:
            for raw in response:
                line = raw.decode('utf-8', errors='ignore').strip()
                if line:
                    yield line
    except urllib.error.HTTPError as exc:
        raise ProviderCallError(_safe_http_error(exc)) from None
    except urllib.error.URLError as exc:
        raise ProviderCallError(str(exc.reason)) from exc
    except (TimeoutError, ValueError):
        raise ProviderCallError('Le flux du fournisseur a été interrompu ou sa réponse est illisible.') from None


def _controlled_post_json(url, payload, timeout):
    if url != 'https://api.openai.com/v1/chat/completions':
        raise ProviderCallError('Endpoint hors du transport autorisé.')
    import http.client, socket, uuid
    from pathlib import Path
    from branch_demo import regie
    ctx = regie.CURRENT.get()
    beta = ctx.get('beta') or {}
    phase = ctx.get('phase')
    if phase not in regie.PHASES:
        raise ProviderCallError('Fonction serveur non identifiée : aucun envoi.')
    policy = ctx.get('policy') or regie.policy(phase)
    payload = dict(payload)
    # Financed role selection is authoritative for model + tier (normal game path).
    payload['model']=policy['model']
    payload.update(service_tier=policy['serviceTier'], reasoning_effort=policy['reasoningEffort'])
    payload['max_completion_tokens'] = min(int(payload.get('max_completion_tokens') or policy['maxOutputTokens']),int(policy['maxOutputTokens']))
    context = {k:str(beta.get(k) or '') for k in ('space','party','account')}
    if beta.get('contribution'):context['contribution']=str(beta['contribution'])[:80]
    context.update(sid=str(ctx.get('sid') or ''), command=str(ctx.get('command') or ''), phase=phase,
                   run=os.environ.get('TALEVYR_REGIE_RUN',''),step=str(ctx.get('step') or ''),timeoutSeconds=float(policy['requestTimeoutSeconds']))
    # Share-pool financing is bound atomically inside finance.reserve/validate.
    # Do not preview-pick here: that would advance the pool cursor twice.
    class UnixConnection(http.client.HTTPConnection):
        def connect(self):
            self.sock = socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
            self.sock.settimeout(self.timeout)
            self.sock.connect(os.environ['TALEVYR_PROVIDER_SOCKET'])
    conn = UnixConnection('provider',timeout=float(policy['requestTimeoutSeconds'])+15)
    try:
        conn.request('POST','/infer',json.dumps({'context':context,'payload':payload}),{'Content-Type':'application/json','X-Beta-Bridge':Path(os.environ.get('TALEVYR_BRIDGE_FILE','/run/secrets/bridge')).read_text().strip()})
        result = conn.getresponse()
        value = json.loads(result.read())
        if result.status != 200:
            raise ProviderCallError(str(value.get('detail','Transport refusé.')))
    except (OSError, http.client.HTTPException, ValueError):
        raise ProviderCallError('Réponse du transport perdue : ne pas réémettre une tentative incertaine.') from None
    finally:
        conn.close()
    response = value.get('response') or {}
    allowed = value.get('applicationAllowed') is True
    if ctx.get('dependencies') and ctx['dependencies'] != regie.signature(regie.state(context['sid'])):
        allowed = False
    if policy.get('acceptedWaitSeconds') is not None and ctx.get('acceptedAt') and regie.p_wait_expired(policy,ctx['acceptedAt']):
        allowed = False
    if regie.enabled():
        with regie.db() as c:
            snap = regie.put_snapshot(c,regie.state(context['sid']))
            c.execute('INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?)',(uuid.uuid4().hex,context['run'],context['sid'],'transport:'+phase,regie.utc(),regie.utc(),snap,snap,json.dumps(regie.clean({'attemptId':value.get('attemptId'),'request':payload,'response':response,'applicationAllowed':allowed,'policy':policy}),ensure_ascii=False)))
    if not allowed:
        raise ProviderCallError('Réponse conservée sans application : droits ou branche devenus incompatibles.')
    return response


def _post_json(url, payload, headers=None, timeout=12.0):
    if os.environ.get('TALEVYR_PROVIDER_SOCKET'):
        return _controlled_post_json(url,payload,timeout)
    from branch_demo import regie
    attempt, timeout = regie.begin_attempt(payload, url, timeout)
    try:
        result = _raw_post_json(url, payload, headers, timeout)
    except Exception as exc:
        regie.finish_attempt(attempt, error=exc)
        raise
    regie.finish_attempt(attempt, response=result)
    return result


def _post_json_lines(url, payload, headers=None, timeout=12.0):
    if os.environ.get('TALEVYR_PROVIDER_SOCKET'):
        response = _controlled_post_json(url,payload,timeout)
        for choice in response.get('choices',[]):
            yield 'data: '+json.dumps({'choices':[{'delta':{'content':choice.get('message',{}).get('content','')},'finish_reason':choice.get('finish_reason')}],'usage':response.get('usage'),'model':response.get('model'),'service_tier':response.get('service_tier')})
        yield 'data: [DONE]'
        return
    from branch_demo import regie
    attempt, timeout = regie.begin_attempt(payload, url, timeout)
    chunks = []
    try:
        for line in _raw_post_json_lines(url, payload, headers, timeout):
            if attempt and line.startswith('data:') and line[5:].strip() != '[DONE]':
                try:
                    chunks.append(json.loads(line[5:]))
                except ValueError:
                    pass
            yield line
    except Exception as exc:
        regie.finish_attempt(attempt, error=exc)
        raise
    result = {'chunks': chunks}
    for chunk in chunks:
        for key in ('usage', 'model', 'service_tier', 'id'):
            if chunk.get(key) is not None:
                result[key] = chunk[key]
    regie.finish_attempt(attempt, response=result)


def _iter_openai_sse_chunks(lines: Iterator[str]) -> Iterator[dict[str, Any]]:
    for line in lines:
        if not line.startswith('data:'):
            continue
        data = line[5:].strip()
        if not data:
            continue
        if data == '[DONE]':
            yield {'type': 'done'}
            return
        try:
            payload = json.loads(data)
        except Exception:
            yield {'type': 'warning', 'warning': f'unparseable_sse_line:{data[:120]}'}
            continue
        choices = payload.get('choices') if isinstance(payload.get('choices'), list) else []
        if not choices:
            continue
        first = choices[0] if isinstance(choices[0], dict) else {}
        delta = first.get('delta') if isinstance(first.get('delta'), dict) else {}
        content = str(delta.get('content') or '')
        if content:
            yield {'type': 'token', 'text': content}
        finish_reason = first.get('finish_reason')
        if finish_reason:
            yield {'type': 'finish', 'finishReason': str(finish_reason)}


def call_chat_provider_stream(*, provider: str, model: str, system_prompt: str, user_prompt: str, temperature: float = 0.4, base_url: str | None = None, api_key_env: str | None = None, timeout_seconds: float | None = None, max_tokens: int | None = None) -> Iterator[dict[str, Any]]:
    """Yield provider token/progress events for local/OpenAI-compatible chat endpoints.

    This is intentionally a thin adapter. The game engine decides whether a
    failed stream should suspend launch preparation for provider recovery.
    """
    normalized = normalize_provider(provider)
    if not normalized:
        raise ProviderCallError('No provider configured')
    if not model.strip():
        raise ProviderCallError('No model configured')
    timeout = max(1.0, float(timeout_seconds or 12.0))
    token_limit = int(max_tokens or 0)
    yield {'type': 'start', 'provider': normalized, 'model': model}

    if normalized in {'ollama', 'ollama_cloud'}:
        resolved_base = endpoint(normalized, base_url or '')
        payload: dict[str, Any] = {
            'model': model,
            'stream': True,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
            'options': {'temperature': temperature},
        }
        if token_limit > 0:
            payload['options']['num_predict'] = token_limit
        if model.lower().split('/')[-1].split(':')[0] == 'qwen3':
            payload['think'] = False
        for line in _post_json_lines(_ollama_api_url(resolved_base, 'chat'), payload, headers=_ollama_headers(normalized, api_key_env, resolved_base), timeout=timeout):
            try:
                data = json.loads(line)
            except Exception:
                yield {'type': 'warning', 'warning': f'unparseable_ollama_line:{line[:120]}'}
                continue
            message = data.get('message') if isinstance(data.get('message'), dict) else {}
            content = str(message.get('content') or '')
            if content:
                yield {'type': 'token', 'text': content}
            if data.get('done'):
                yield {'type': 'done', 'provider': normalized, 'model': model, 'baseUrl': resolved_base}
                return
        yield {'type': 'done', 'provider': normalized, 'model': model, 'baseUrl': resolved_base}
        return

    if normalized == 'openai':
        resolved_base = endpoint('openai')
        env_name = api_key_env or provider_default_api_key_env('openai') or 'OPENAI_API_KEY'
        api_key = _key(normalized, resolved_base, env_name)
        if not api_key:
            raise ProviderCallError(f'Missing API key environment variable: {env_name}')
        payload = _openai_payload(model, system_prompt, user_prompt, temperature, token_limit, stream=True)
        yield from _iter_openai_sse_chunks(_post_json_lines(f'{resolved_base}/chat/completions', payload, headers={'Authorization': f'Bearer {api_key}'}, timeout=timeout))
        yield {'type': 'done', 'provider': normalized, 'model': model, 'baseUrl': resolved_base}
        return

    if normalized in OPENAI_COMPAT_FAMILIES:
        resolved_base = (base_url or provider_default_api_base_url(normalized) or 'http://127.0.0.1:1234/v1').rstrip('/')
        env_name = api_key_env or provider_default_api_key_env(normalized) or 'OPENAI_API_KEY'
        api_key = _key(normalized, resolved_base, env_name) or 'demo-key'
        payload: dict[str, Any] = {
            'model': model,
            'temperature': temperature,
            'stream': True,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
        }
        if token_limit > 0:
            payload['max_tokens'] = token_limit
        yield from _iter_openai_sse_chunks(_post_json_lines(f'{resolved_base}/chat/completions', payload, headers={'Authorization': f'Bearer {api_key}'}, timeout=timeout))
        yield {'type': 'done', 'provider': normalized, 'model': model, 'baseUrl': resolved_base}
        return

    raise ProviderCallError(f'Unsupported streaming provider for play branch: {normalized}')


_PROVIDER_VALIDATION_TOKENS: dict[str, dict[str, Any]] = {}


def _provider_validation_fingerprint(*, provider: str, model: str, base_url: str = '', api_key_env: str = '') -> str:
    normalized = normalize_provider(provider)
    return '|'.join([normalized, str(model or '').strip(), str(base_url or '').rstrip('/'), str(api_key_env or '').strip()])


def validate_provider_for_ai_mj(*, provider: str, model: str, base_url: str = '', api_key_env: str = '', temperature: float = 0.2, world_seed: str = '') -> dict[str, Any]:
    """Run one bounded provider-backed AI MJ call and return a launch token.

    This deliberately supports local providers and OpenAI-compatible endpoints.
    OpenAI is not special or mandatory; it is just one provider family.
    """
    if not str(model or '').strip():
        raise ProviderCallError('A provider-backed AI MJ needs a model before launch validation.')
    system_prompt = (
        'You are the AI game master for a paper-first tabletop RPG. '
        'Reply briefly. Do not start the session yet. Confirm that you can prepare a playable opening seed.'
    )
    user_prompt = (
        'Provider validation probe. Give one short French sentence that can serve as a world-opening seed. '
        'Do not mention provider internals. '
        f'Optional table seed: {world_seed or "mystery, pressure, visible choice"}'
    )
    normalized_provider = normalize_provider(provider)
    validation_timeout = 90.0 if normalized_provider in {'ollama', 'lm_studio', 'llama_cpp', 'openai_compat'} else 30.0
    validation_max_tokens = 1024 if normalized_provider == 'openai' and model.startswith(('o1', 'o3', 'o4', 'gpt-5', 'gpt-6')) else 96
    try:
        result = call_chat_provider(
            provider=provider,
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=float(temperature or 0.2),
            base_url=base_url or None,
            api_key_env=api_key_env or None,
            timeout_seconds=validation_timeout,
            max_tokens=validation_max_tokens,
        )
    except TypeError as exc:
        if 'timeout_seconds' not in str(exc) and 'max_tokens' not in str(exc) and 'unexpected keyword' not in str(exc):
            raise
        result = call_chat_provider(
            provider=provider,
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=float(temperature or 0.2),
            base_url=base_url or None,
            api_key_env=api_key_env or None,
        )
    text = str(result.get('text') or '').strip()
    if not text:
        raise ProviderCallError('Provider answered, but returned an empty AI MJ validation text.')
    import time, uuid
    token = uuid.uuid4().hex
    fingerprint = _provider_validation_fingerprint(provider=provider, model=model, base_url=base_url, api_key_env=api_key_env)
    _PROVIDER_VALIDATION_TOKENS[token] = {
        'token': token,
        'fingerprint': fingerprint,
        'provider': normalize_provider(provider),
        'model': str(model or '').strip(),
        'baseUrl': str(base_url or '').strip(),
        'apiKeyEnv': str(api_key_env or '').strip(),
        'validatedAt': time.time(),
        'amorce': text[:800],
        'budget': {'version': 'provider_validation_budget_v1', 'timeoutSeconds': validation_timeout, 'maxTokens': validation_max_tokens},
    }
    return {
        'ok': True,
        'token': token,
        'provider': normalize_provider(provider),
        'model': str(model or '').strip(),
        'baseUrl': str(base_url or '').strip(),
        'amorce': text[:800],
        'budget': {'version': 'provider_validation_budget_v1', 'timeoutSeconds': validation_timeout, 'maxTokens': validation_max_tokens},
        'message': 'Provider validated for the AI MJ launch path.',
    }


def provider_validation_token_matches(token: str, *, provider: str, model: str, base_url: str = '', api_key_env: str = '') -> bool:
    record = _PROVIDER_VALIDATION_TOKENS.get(str(token or '').strip())
    if not record:
        return False
    return str(record.get('fingerprint') or '') == _provider_validation_fingerprint(provider=provider, model=model, base_url=base_url, api_key_env=api_key_env)


def provider_validation_record(token: str) -> dict[str, Any] | None:
    record = _PROVIDER_VALIDATION_TOKENS.get(str(token or '').strip())
    return dict(record) if record else None


def call_chat_provider(*, provider: str, model: str, system_prompt: str, user_prompt: str, temperature: float = 0.4, base_url: str | None = None, api_key_env: str | None = None, timeout_seconds: float | None = None, max_tokens: int | None = None) -> dict[str, Any]:
    normalized = normalize_provider(provider)
    if not normalized:
        raise ProviderCallError('No provider configured')
    if not model.strip():
        raise ProviderCallError('No model configured')

    timeout = max(1.0, float(timeout_seconds or 12.0))
    token_limit = int(max_tokens or 0)

    if normalized in {'ollama', 'ollama_cloud'}:
        resolved_base = endpoint(normalized, base_url or '')
        payload = {
            'model': model,
            'stream': False,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
            'options': {'temperature': temperature},
        }
        if token_limit > 0:
            payload['options']['num_predict'] = token_limit
        if model.lower().split('/')[-1].split(':')[0] == 'qwen3':
            payload['think'] = False
        data = _post_json(_ollama_api_url(resolved_base, 'chat'), payload, headers=_ollama_headers(normalized, api_key_env, resolved_base), timeout=timeout)
        content = ''
        message = data.get('message') if isinstance(data.get('message'), dict) else {}
        if isinstance(message, dict):
            content = str(message.get('content') or '')
        return {'text': content.strip(), 'provider': normalized, 'model': model, 'baseUrl': resolved_base}

    if normalized == 'openai':
        resolved_base = endpoint('openai')
        env_name = api_key_env or provider_default_api_key_env('openai') or 'OPENAI_API_KEY'
        api_key = _key(normalized, resolved_base, env_name)
        if not api_key:
            raise ProviderCallError(f'Missing API key environment variable: {env_name}')
        payload = _openai_payload(model, system_prompt, user_prompt, temperature, token_limit, stream=False)
        data = _post_json(
            f'{resolved_base}/chat/completions',
            payload,
            headers={'Authorization': f'Bearer {api_key}'},
            timeout=timeout,
        )
        choices = data.get('choices') if isinstance(data.get('choices'), list) else []
        content = ''
        if choices:
            first = choices[0] if isinstance(choices[0], dict) else {}
            message = first.get('message') if isinstance(first.get('message'), dict) else {}
            content = str(message.get('content') or '')
        return {'text': content.strip(), 'provider': normalized, 'model': model, 'baseUrl': resolved_base}

    if normalized in OPENAI_COMPAT_FAMILIES:
        resolved_base = (base_url or provider_default_api_base_url(normalized) or 'http://127.0.0.1:1234/v1').rstrip('/')
        env_name = api_key_env or provider_default_api_key_env(normalized) or 'OPENAI_API_KEY'
        api_key = _key(normalized, resolved_base, env_name) or 'demo-key'
        payload = {
            'model': model,
            'temperature': temperature,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
        }
        if token_limit > 0:
            payload['max_tokens'] = token_limit
        data = _post_json(
            f'{resolved_base}/chat/completions',
            payload,
            headers={'Authorization': f'Bearer {api_key}'},
            timeout=timeout,
        )
        choices = data.get('choices') if isinstance(data.get('choices'), list) else []
        content = ''
        if choices:
            first = choices[0] if isinstance(choices[0], dict) else {}
            message = first.get('message') if isinstance(first.get('message'), dict) else {}
            content = str(message.get('content') or '')
        return {'text': content.strip(), 'provider': normalized, 'model': model, 'baseUrl': resolved_base}

    raise ProviderCallError(f'Unsupported provider for play branch: {normalized}')


def _connection(provider: str, base_url: str, api_key_env: str):
    provider = normalize_provider(provider)
    if provider not in {'openai', 'ollama', 'ollama_cloud'} | OPENAI_COMPAT_FAMILIES:
        raise ProviderCallError('Ce fournisseur n’est pas relié au moteur de jeu.')
    base = endpoint(provider, base_url)
    key = _key(provider, base, api_key_env)
    if provider in {'openai', 'ollama_cloud'} and not key:
        raise ProviderCallError('Ajoutez une clé pour ce fournisseur avant de continuer.')
    return provider, base, {'Authorization': f'Bearer {key}'} if key else {}


def list_provider_models(*, provider: str, base_url: str = '', api_key_env: str = '') -> list[dict]:
    provider, base, headers = _connection(provider, base_url, api_key_env)
    native = provider in {'ollama', 'ollama_cloud'}
    url = _ollama_api_url(base, 'tags') if native else f'{base}/models'
    request = urllib.request.Request(url, headers=headers, method='GET')
    try:
        with _urlopen(request, timeout=15) as response:
            data = json.loads(response.read(4_000_000).decode('utf-8'))
    except urllib.error.HTTPError as exc:
        raise ProviderCallError(_safe_http_error(exc)) from None
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise ProviderCallError('Impossible de lire la liste des modèles. Vérifiez que le fournisseur est accessible.') from None
    rows = data.get('models' if native else 'data')
    if not isinstance(rows, list):
        raise ProviderCallError('Le fournisseur n’a pas renvoyé une liste de modèles reconnue.')
    models = {}
    for row in rows[:2000]:
        if not isinstance(row, dict):
            continue
        name = str(row.get('name' if native else 'id') or row.get('model') or '')[:256]
        if not name:
            continue
        # Listing is not a capability probe. Preserve unknown/fine-tuned models.
        low = name.lower()
        kind = 'embedding' if any(x in low for x in ('embed', 'bge', 'e5-', 'paraphrase-multilingual')) else 'text'
        if any(x in low for x in ('tts', 'transcrib', 'whisper', 'image', 'dall-e', 'realtime', 'moderation', 'sora', 'audio')):
            kind = 'other'
        models[name] = {'id': name, 'kind': kind}
    return sorted(models.values(), key=lambda row: row['id'].lower())


def call_embedding_provider(*, provider: str, model: str, texts: list[str], base_url: str = '', api_key_env: str = '') -> list[list[float]]:
    provider, base, headers = _connection(provider, base_url, api_key_env)
    if not model.strip() or not texts or len(texts) > 64 or any(not t.strip() or len(t) > 8000 for t in texts):
        raise ProviderCallError('Lot d’embeddings invalide ou trop volumineux.')
    native = provider in {'ollama', 'ollama_cloud'}
    url = _ollama_api_url(base, 'embed') if native else f'{base}/embeddings'
    payload = {'model': model, 'input': texts}
    if not native:
        payload['encoding_format'] = 'float'
    try:
        data = _post_json(url, payload, headers, timeout=20)
    except (TimeoutError, ValueError):
        raise ProviderCallError('Le service d’embeddings n’a pas renvoyé une réponse utilisable.') from None
    if native:
        vectors = data.get('embeddings')
    else:
        rows = data.get('data')
        if not isinstance(rows, list) or sorted(r.get('index', -1) for r in rows if isinstance(r, dict)) != list(range(len(texts))):
            raise ProviderCallError('Réponse embeddings incomplète.')
        vectors = [row.get('embedding') for row in sorted(rows, key=lambda r: r['index'])]
    if not isinstance(vectors, list) or len(vectors) != len(texts):
        raise ProviderCallError('Réponse embeddings incomplète.')
    dimension = None
    for vector in vectors:
        if not isinstance(vector, list) or not 1 <= len(vector) <= 16384 or any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in vector) or not any(vector):
            raise ProviderCallError('Vecteur embedding invalide.')
        dimension = dimension or len(vector)
        if len(vector) != dimension:
            raise ProviderCallError('Dimensions embeddings incohérentes.')
    return vectors
