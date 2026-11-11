from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from typing import Any
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.provider_contracts import (
    normalize_provider,
    provider_default_api_base_url,
    provider_default_api_key_env,
    provider_meta,
    provider_requires_api_key_env,
)


def _get_json(url: str, *, headers: dict[str, str] | None = None, timeout: float = 2.5) -> dict[str, Any]:
    request = urllib.request.Request(url, method='GET')
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode('utf-8', errors='replace')
            parsed = json.loads(body or '{}')
            return parsed if isinstance(parsed, dict) else {'value': parsed}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode('utf-8', errors='ignore')
        raise RuntimeError(f'HTTP {exc.code}: {body[:180]}') from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(str(exc.reason)) from exc


def _models_url(provider: str, base_url: str) -> str:
    base = str(base_url or '').rstrip('/')
    if provider in {'ollama', 'ollama_cloud'}:
        return f'{base}/tags' if base.endswith('/api') else f'{base}/api/tags'
    return f'{base}/models'


def probe_provider(provider: str, *, env: dict[str, str] | None = None, network: bool = True, timeout: float = 2.5) -> dict[str, Any]:
    env_map = env if isinstance(env, dict) else os.environ
    normalized = normalize_provider(provider)
    meta = provider_meta().get(normalized, {})
    if not meta:
        return {'provider': normalized or provider, 'status': 'unknown_provider', 'ok': False}
    base_url = str(meta.get('defaultApiBaseUrl') or '')
    key_env = provider_default_api_key_env(normalized)
    requires_key = provider_requires_api_key_env(normalized)
    key_present = bool(key_env and env_map.get(key_env))
    row: dict[str, Any] = {
        'provider': normalized,
        'label': str(meta.get('label') or normalized),
        'kind': str(meta.get('kind') or ''),
        'baseUrl': base_url,
        'apiKeyEnv': key_env,
        'apiKeyPresent': key_present,
        'credentialRequired': requires_key,
        'networkProbeAttempted': False,
        'ok': False,
    }
    if requires_key and not key_present:
        row.update(status='blocked_missing_api_key', guidance=f'Set {key_env}; the key value is never printed.')
        return row
    if not network:
        row.update(status='configured_unprobed', ok=True, guidance='Configuration contract is complete; network probe disabled.')
        return row
    if not base_url:
        if normalized == 'openai':
            base_url = 'https://api.openai.com/v1'
        else:
            row.update(status='configured_custom_endpoint', ok=True, guidance='Provider requires an endpoint supplied by the game setup.')
            return row
    headers: dict[str, str] = {}
    if normalized == 'ollama_cloud':
        headers['Authorization'] = f"Bearer {env_map[key_env]}"
    elif normalized == 'openai' and key_env and key_present:
        headers['Authorization'] = f"Bearer {env_map[key_env]}"
    row['networkProbeAttempted'] = True
    row['probeUrl'] = _models_url(normalized, base_url)
    try:
        payload = _get_json(row['probeUrl'], headers=headers, timeout=timeout)
    except Exception as exc:
        row.update(status='unreachable', error=str(exc), guidance='Check endpoint, service state, network, and credentials.')
        return row
    if normalized in {'ollama', 'ollama_cloud'}:
        models = payload.get('models') if isinstance(payload.get('models'), list) else []
    else:
        models = payload.get('data') if isinstance(payload.get('data'), list) else []
    row.update(status='reachable', ok=True, modelCount=len(models), guidance='Endpoint answered a bounded model-list probe.')
    return row


def provider_doctor_report(*, network: bool = True, env: dict[str, str] | None = None, providers: list[str] | None = None) -> dict[str, Any]:
    selected = providers or ['ollama', 'ollama_cloud', 'lm_studio', 'llama_cpp', 'openai_compat', 'openai']
    rows = [probe_provider(name, env=env, network=network) for name in selected]
    return {
        'version': 'graphwrite_provider_doctor_v1',
        'networkProbe': bool(network),
        'providers': rows,
        'summary': {
            'reachable': sum(1 for row in rows if row.get('status') == 'reachable'),
            'blocked': sum(1 for row in rows if str(row.get('status') or '').startswith('blocked_')),
            'unreachable': sum(1 for row in rows if row.get('status') == 'unreachable'),
        },
        'truth': 'No secret values are emitted. Reachable means only that a bounded model-list endpoint probe succeeded, not that a full generation was performed.',
    }


def _main() -> int:
    parser = argparse.ArgumentParser(description='Graphwrite-RPG provider configuration/reachability doctor.')
    parser.add_argument('--no-network', action='store_true', help='Validate contracts/credentials without endpoint probes.')
    parser.add_argument('--provider', action='append', default=[], help='Limit to one or more provider IDs.')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    report = provider_doctor_report(network=not args.no_network, providers=args.provider or None)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print('Graphwrite-RPG Provider Doctor')
        for row in report['providers']:
            endpoint = row.get('baseUrl') or '(custom)'
            credential = row.get('apiKeyEnv') or 'none'
            print(f"- {row['label']}: {row['status']} · endpoint={endpoint} · key-env={credential}")
            if row.get('guidance'):
                print(f"  {row['guidance']}")
        print(report['truth'])
    return 0 if all(row.get('status') not in {'unknown_provider'} for row in report['providers']) else 2


if __name__ == '__main__':
    raise SystemExit(_main())
