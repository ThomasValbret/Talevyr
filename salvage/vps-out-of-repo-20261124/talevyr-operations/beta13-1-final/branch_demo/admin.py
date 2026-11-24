from __future__ import annotations

import hashlib
import json
import os
import secrets
from pathlib import Path
from typing import Any

CONTENT_ROOT = Path(__file__).resolve().parent.parent / 'branch_demo_content'

def _config_path() -> Path:
    db_path = os.environ.get('DB_PATH', '').strip()
    if db_path:
        return Path(db_path).resolve().with_name('_play_admin_auth.json')
    return CONTENT_ROOT / 'user_library' / '_admin_auth.json'

_ACTIVE_TOKENS: dict[str, dict[str, Any]] = {}


def _read_config() -> dict[str, Any]:
    config_path = _config_path()
    if not config_path.exists():
        return {'configured': False, 'passwordHash': '', 'delegates': []}
    try:
        data = json.loads(config_path.read_text(encoding='utf-8'))
    except Exception:
        raise PermissionError('Configuration administrative illisible : intervention locale requise.') from None
    if not isinstance(data, dict) or 'configured' not in data or (data.get('configured') and not data.get('passwordHash')):
        raise PermissionError('Configuration administrative invalide : intervention locale requise.')
    delegates = [row for row in (data.get('delegates') or []) if isinstance(row, dict)]
    return {
        'configured': bool(data.get('configured')),
        'passwordHash': str(data.get('passwordHash') or ''),
        'delegates': delegates[:24],
    }


def _write_config(config: dict[str, Any]) -> None:
    config_path = _config_path()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding='utf-8')


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def admin_status() -> dict[str, Any]:
    config = _read_config()
    return {
        'configured': bool(config.get('configured')),
        'delegateCount': len(config.get('delegates') or []),
        'activeSessions': len(_ACTIVE_TOKENS),
    }


def configure_admin_password(password: str) -> dict[str, Any]:
    password = str(password or '')
    if len(password) < 4:
        raise ValueError('Admin password must be at least 4 characters long.')
    config = _read_config()
    if config.get('configured'):
        raise ValueError('Admin password is already configured.')
    config['configured'] = True
    config['passwordHash'] = _hash_password(password)
    _write_config(config)
    return admin_status()


def login_admin(password: str) -> dict[str, Any]:
    config = _read_config()
    if not config.get('configured'):
        raise ValueError('Admin password is not configured yet.')
    if _hash_password(str(password or '')) != str(config.get('passwordHash') or ''):
        raise ValueError('Invalid admin password.')
    token = secrets.token_urlsafe(24)
    _ACTIVE_TOKENS[token] = {'kind': 'owner'}
    return {'token': token, 'kind': 'owner', 'status': admin_status()}


def require_admin(token: str) -> dict[str, Any]:
    token = str(token or '').strip()
    if not token or token not in _ACTIVE_TOKENS:
        raise PermissionError('Admin token missing or invalid.')
    return _ACTIVE_TOKENS[token]


def change_admin_password(token: str, new_password: str) -> dict[str, Any]:
    if require_admin(token).get('kind') != 'owner':
        raise PermissionError('Seul le propriétaire peut modifier son mot de passe.')
    new_password = str(new_password or '')
    if len(new_password) < 4:
        raise ValueError('New admin password must be at least 4 characters long.')
    config = _read_config()
    config['configured'] = True
    config['passwordHash'] = _hash_password(new_password)
    _write_config(config)
    return admin_status()


def create_delegate_code(token: str, *, label: str = '') -> dict[str, Any]:
    if require_admin(token).get('kind') != 'owner':
        raise PermissionError('Seul le propriétaire peut émettre une délégation.')
    config = _read_config()
    code = secrets.token_urlsafe(10)
    delegates = [row for row in (config.get('delegates') or []) if isinstance(row, dict)]
    delegates.append({'code': code, 'label': str(label or 'delegate').strip() or 'delegate', 'uses': 0})
    config['delegates'] = delegates[:24]
    _write_config(config)
    return {'code': code, 'label': delegates[-1]['label'], 'status': admin_status()}


def redeem_delegate_code(code: str) -> dict[str, Any]:
    config = _read_config()
    delegates = [row for row in (config.get('delegates') or []) if isinstance(row, dict)]
    for row in delegates:
        if str(row.get('code') or '') == str(code or '').strip():
            row['uses'] = int(row.get('uses') or 0) + 1
            _write_config(config)
            token = secrets.token_urlsafe(24)
            _ACTIVE_TOKENS[token] = {'kind': 'delegate', 'label': str(row.get('label') or 'delegate')}
            return {'token': token, 'kind': 'delegate', 'label': str(row.get('label') or 'delegate'), 'status': admin_status()}
    raise ValueError('Invalid delegate code.')


def logout_admin(token: str) -> dict[str, Any]:
    _ACTIVE_TOKENS.pop(str(token or '').strip(), None)
    return admin_status()
