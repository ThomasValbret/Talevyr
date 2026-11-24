"""Installation-local credentials. Public configuration contains references only.

No key is returned to the browser, put in os.environ, or stored in campaign JSON.
The file is private to the OS account (0600), not an encrypted password manager.
"""
from __future__ import annotations

import json
import os
import secrets
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlsplit

from core.provider_contracts import normalize_provider, provider_default_api_base_url, provider_default_api_key_env

PREFIX = 'talevyr-key:'
_LOCK = threading.RLock()


def credential_path() -> Path:
    override = os.environ.get('TALEVYR_CREDENTIALS_FILE')
    return Path(override) if override else Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'talevyr' / 'credentials.json'


def endpoint(provider: str, base_url: str = '') -> str:
    provider = normalize_provider(provider)
    # Official cloud credentials can never be redirected to a user-supplied host.
    if provider in {'openai', 'ollama_cloud'}:
        base_url = provider_default_api_base_url(provider)
    value = (base_url or provider_default_api_base_url(provider)).strip().rstrip('/')
    parsed = urlsplit(value)
    if parsed.scheme not in {'http', 'https'} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('Adresse du fournisseur invalide : utilisez une URL HTTP(S) sans identifiants ni paramètres.')
    if parsed.scheme != 'https' and parsed.hostname not in {'localhost', '127.0.0.1', '::1'}:
        raise ValueError('Une connexion distante contenant une clé doit utiliser HTTPS.')
    return value


def _read() -> dict:
    path = credential_path()
    if path.is_symlink():
        raise ValueError('Le fichier des clés ne peut pas être un lien symbolique.')
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise ValueError()
        return data
    except (OSError, ValueError):
        raise ValueError('Le fichier local des clés ne peut pas être lu. Il n’a pas été remplacé.') from None


def _write(data: dict) -> None:
    path = credential_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, temp = tempfile.mkstemp(prefix='.credentials-', dir=path.parent)
    try:
        os.chmod(temp, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(data, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def _public(key_id: str, row: dict) -> dict:
    return {name: row.get(name, '') for name in ('provider', 'baseUrl', 'label')} | {'id': key_id}


def list_credentials() -> list[dict]:
    with _LOCK:
        return [_public(key, row) for key, row in _read().items()]


def save_credential(provider: str, base_url: str, label: str, secret: str) -> dict:
    secret = secret.strip()
    if not 8 <= len(secret) <= 4096 or any(c.isspace() for c in secret):
        raise ValueError('La clé doit contenir entre 8 et 4 096 caractères, sans espace.')
    row = {'provider': normalize_provider(provider), 'baseUrl': endpoint(provider, base_url), 'label': label.strip()[:80] or 'Clé principale', 'secret': secret}
    with _LOCK:
        data = _read()
        # Repeated saves of the same provider/key reuse the existing identity.
        for key, old in data.items():
            if all(old.get(k) == row[k] for k in ('provider', 'baseUrl', 'secret')):
                return _public(key, old)
        key_id = PREFIX + secrets.token_hex(16)
        data[key_id] = row
        _write(data)
    return _public(key_id, row)


def delete_credential(key_id: str) -> None:
    with _LOCK:
        data = _read()
        data.pop(key_id, None)
        _write(data)


def resolve_key(provider: str, base_url: str = '', reference: str = '') -> str:
    reference = str(reference or '').strip()
    if not reference.startswith(PREFIX):
        return os.environ.get(reference or provider_default_api_key_env(provider), '')
    with _LOCK:
        row = _read().get(reference)
    if not row:
        raise ValueError('Cette clé enregistrée n’est plus disponible. Sélectionnez ou ajoutez une clé dans les réglages IA.')
    if row.get('provider') != normalize_provider(provider) or row.get('baseUrl') != endpoint(provider, base_url):
        raise ValueError('Cette clé appartient à un autre fournisseur ou point de terminaison.')
    return str(row['secret'])


def key_available(provider: str, base_url: str = '', reference: str = '') -> bool:
    try:
        return bool(resolve_key(provider, base_url, reference))
    except ValueError:
        return False


def validate_references(value) -> None:
    """Reject missing/deleted/mismatched saved keys before creating a campaign."""
    if isinstance(value, dict):
        reference = str(value.get('apiKeyEnv') or '')
        if reference.startswith(PREFIX) and value.get('provider'):
            resolve_key(value['provider'], str(value.get('baseUrl') or ''), reference)
        for item in value.values():
            validate_references(item)
    elif isinstance(value, list):
        for item in value:
            validate_references(item)
