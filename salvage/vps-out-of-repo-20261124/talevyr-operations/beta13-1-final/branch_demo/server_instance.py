from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
from pathlib import Path
from typing import Any

from branch_demo.admin import require_admin

CONTENT_ROOT = Path(__file__).resolve().parent.parent / 'branch_demo_content'
_ACTIVE_PLAYER_TOKENS: dict[str, dict[str, Any]] = {}


def _state_path() -> Path:
    db_path = os.environ.get('DB_PATH', '').strip()
    if db_path:
        return Path(db_path).resolve().with_name('_play_server_state.json')
    return CONTENT_ROOT / 'user_library' / '_play_server_state.json'


def _utc_stamp() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def _empty_state() -> dict[str, Any]:
    return {
        'settings': {
            'allowSelfRegistration': True,
            'allowGroupCreation': True,
            'allowInviteRedemption': True,
            'allowPlayerSessionLaunch': False,
            'allowPlayerSessionLinking': True,
        },
        'accounts': [],
        'groups': [],
    }


def _read_state() -> dict[str, Any]:
    path = _state_path()
    if not path.exists():
        return _empty_state()
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return _empty_state()
    if not isinstance(data, dict):
        return _empty_state()
    state = _empty_state()
    settings = data.get('settings') if isinstance(data.get('settings'), dict) else {}
    state['settings'].update({
        'allowSelfRegistration': bool(settings.get('allowSelfRegistration', state['settings']['allowSelfRegistration'])),
        'allowGroupCreation': bool(settings.get('allowGroupCreation', state['settings']['allowGroupCreation'])),
        'allowInviteRedemption': bool(settings.get('allowInviteRedemption', state['settings']['allowInviteRedemption'])),
        'allowPlayerSessionLaunch': bool(settings.get('allowPlayerSessionLaunch', state['settings']['allowPlayerSessionLaunch'])),
        'allowPlayerSessionLinking': bool(settings.get('allowPlayerSessionLinking', state['settings']['allowPlayerSessionLinking'])),
    })
    state['accounts'] = [row for row in (data.get('accounts') or []) if isinstance(row, dict)]
    state['groups'] = [row for row in (data.get('groups') or []) if isinstance(row, dict)]
    return state


def _write_state(state: dict[str, Any]) -> None:
    path = _state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding='utf-8')


def _slugify(value: str) -> str:
    text = re.sub(r'[^a-z0-9]+', '-', str(value or '').strip().lower())
    return text.strip('-')[:64]


def _hash_password(password: str, salt: str) -> str:
    return hashlib.sha256(f'{salt}:{password}'.encode('utf-8')).hexdigest()


def _public_account(account: dict[str, Any]) -> dict[str, Any]:
    return {
        'id': str(account.get('id') or ''),
        'username': str(account.get('username') or ''),
        'displayName': str(account.get('displayName') or ''),
        'email': str(account.get('email') or ''),
        'createdAt': str(account.get('createdAt') or ''),
        'disabled': bool(account.get('disabled')),
    }


def _group_membership_row(group: dict[str, Any], account_id: str) -> dict[str, Any] | None:
    for row in group.get('members') or []:
        if isinstance(row, dict) and str(row.get('accountId') or '') == account_id:
            return row
    return None


def _public_group(group: dict[str, Any], state: dict[str, Any], viewer_account_id: str = '') -> dict[str, Any]:
    members: list[dict[str, Any]] = []
    accounts_by_id = {str(row.get('id') or ''): row for row in state.get('accounts') or [] if isinstance(row, dict)}
    for row in group.get('members') or []:
        if not isinstance(row, dict):
            continue
        account = accounts_by_id.get(str(row.get('accountId') or '')) or {}
        members.append({
            'accountId': str(row.get('accountId') or ''),
            'role': str(row.get('role') or 'member'),
            'joinedAt': str(row.get('joinedAt') or ''),
            'displayName': str(account.get('displayName') or account.get('username') or 'Member'),
            'username': str(account.get('username') or ''),
        })
    viewer_role = ''
    membership = _group_membership_row(group, viewer_account_id)
    if membership is not None:
        viewer_role = str(membership.get('role') or '')
    session_links = [row for row in (group.get('sessionLinks') or []) if isinstance(row, dict)]
    active_invites = [row for row in (group.get('invites') or []) if isinstance(row, dict) and not row.get('redeemedAt')]
    payload = {
        'id': str(group.get('id') or ''),
        'name': str(group.get('name') or ''),
        'slug': str(group.get('slug') or ''),
        'createdAt': str(group.get('createdAt') or ''),
        'ownerAccountId': str(group.get('ownerAccountId') or ''),
        'viewerRole': viewer_role,
        'memberCount': len(members),
        'members': members,
        'sessionLinks': [
            {
                'sessionId': str(row.get('sessionId') or ''),
                'label': str(row.get('label') or ''),
                'linkedAt': str(row.get('linkedAt') or ''),
                'linkedByAccountId': str(row.get('linkedByAccountId') or ''),
                'playerLaunchEnabled': bool(row.get('playerLaunchEnabled')),
                'launchAuthority': str(row.get('launchAuthority') or 'manager_only'),
            }
            for row in session_links
        ],
        'policy': {
            'allowMemberInvites': bool(((group.get('policy') or {}) if isinstance(group.get('policy'), dict) else {}).get('allowMemberInvites', False)),
            'allowPlayerSessionLaunch': bool(((group.get('policy') or {}) if isinstance(group.get('policy'), dict) else {}).get('allowPlayerSessionLaunch', False)),
        },
        'activeInviteCount': len(active_invites),
    }
    return payload


def _find_account_by_username_or_email(state: dict[str, Any], login: str) -> dict[str, Any] | None:
    needle = str(login or '').strip().lower()
    for row in state.get('accounts') or []:
        if not isinstance(row, dict):
            continue
        if str(row.get('username') or '').lower() == needle or str(row.get('email') or '').lower() == needle:
            return row
    return None


def _find_account_by_id(state: dict[str, Any], account_id: str) -> dict[str, Any] | None:
    for row in state.get('accounts') or []:
        if isinstance(row, dict) and str(row.get('id') or '') == account_id:
            return row
    return None


def _find_group_by_id(state: dict[str, Any], group_id: str) -> dict[str, Any] | None:
    for row in state.get('groups') or []:
        if isinstance(row, dict) and str(row.get('id') or '') == group_id:
            return row
    return None


def _require_account_token(token: str) -> dict[str, Any]:
    session = _ACTIVE_PLAYER_TOKENS.get(str(token or '').strip())
    if not isinstance(session, dict):
        raise PermissionError('invalid player token')
    state = _read_state()
    account = _find_account_by_id(state, str(session.get('accountId') or ''))
    if account is None or bool(account.get('disabled')):
        raise PermissionError('player account unavailable')
    return {'state': state, 'account': account, 'token': str(token or '').strip()}


def server_instance_status() -> dict[str, Any]:
    state = _read_state()
    settings = dict(state.get('settings') or {})
    return {
        'mode': 'local_file_backed_server_stub',
        'settings': settings,
        'counts': {
            'accounts': len(state.get('accounts') or []),
            'groups': len(state.get('groups') or []),
            'activePlayerSessions': len(_ACTIVE_PLAYER_TOKENS),
        },
        'capabilities': {
            'playerRegistration': bool(settings.get('allowSelfRegistration', True)),
            'groupCreation': bool(settings.get('allowGroupCreation', True)),
            'groupInvites': bool(settings.get('allowInviteRedemption', True)),
            'groupSessionLinking': bool(settings.get('allowPlayerSessionLinking', True)),
            'playerSessionLaunch': bool(settings.get('allowPlayerSessionLaunch', False)),
        },
        'deferred': [
            'player-launched live sessions from the browser group portal',
            'email verification and password-reset flow',
            'real permission-backed session launch authority across users',
        ],
    }


def configure_server_settings(*, admin_token: str, patch: dict[str, Any]) -> dict[str, Any]:
    require_admin(admin_token)
    state = _read_state()
    settings = dict(state.get('settings') or {})
    for key in ('allowSelfRegistration', 'allowGroupCreation', 'allowInviteRedemption', 'allowPlayerSessionLaunch', 'allowPlayerSessionLinking'):
        if key in patch:
            settings[key] = bool(patch.get(key))
    state['settings'] = settings
    _write_state(state)
    return server_instance_status()


def register_player_account(*, username: str, password: str, email: str = '', display_name: str = '') -> dict[str, Any]:
    state = _read_state()
    if not bool((state.get('settings') or {}).get('allowSelfRegistration', True)):
        raise PermissionError('player self-registration is disabled on this server instance')
    handle = str(username or '').strip().lower()
    if len(handle) < 3 or not re.fullmatch(r'[a-z0-9_\-]+', handle):
        raise ValueError('username must be at least 3 characters and use only letters, digits, hyphen, or underscore')
    pwd = str(password or '')
    if len(pwd) < 6:
        raise ValueError('password must be at least 6 characters long')
    mail = str(email or '').strip().lower()
    if mail and '@' not in mail:
        raise ValueError('email must look like an email address')
    if _find_account_by_username_or_email(state, handle) is not None:
        raise ValueError('username already exists')
    if mail and _find_account_by_username_or_email(state, mail) is not None:
        raise ValueError('email already exists')
    account_id = f'player_{secrets.token_hex(8)}'
    salt = secrets.token_hex(16)
    account = {
        'id': account_id,
        'username': handle,
        'displayName': str(display_name or handle).strip()[:80] or handle,
        'email': mail,
        'passwordSalt': salt,
        'passwordHash': _hash_password(pwd, salt),
        'createdAt': _utc_stamp(),
        'disabled': False,
    }
    state['accounts'].append(account)
    _write_state(state)
    return {'account': _public_account(account)}


def login_player_account(*, login: str, password: str) -> dict[str, Any]:
    state = _read_state()
    account = _find_account_by_username_or_email(state, login)
    if account is None:
        raise ValueError('unknown player account')
    if bool(account.get('disabled')):
        raise PermissionError('player account is disabled')
    salt = str(account.get('passwordSalt') or '')
    expected = str(account.get('passwordHash') or '')
    if not salt or _hash_password(str(password or ''), salt) != expected:
        raise ValueError('invalid player password')
    token = secrets.token_urlsafe(24)
    _ACTIVE_PLAYER_TOKENS[token] = {'accountId': str(account.get('id') or ''), 'createdAt': _utc_stamp()}
    return {'token': token, 'account': _public_account(account), 'groupCount': len(list_player_groups(token=token)['groups'])}


def logout_player_account(*, token: str) -> dict[str, Any]:
    removed = _ACTIVE_PLAYER_TOKENS.pop(str(token or '').strip(), None)
    return {'ok': bool(removed)}


def get_player_profile(*, token: str) -> dict[str, Any]:
    resolved = _require_account_token(token)
    account = resolved['account']
    groups = list_player_groups(token=token)['groups']
    return {'account': _public_account(account), 'groups': groups}


def create_play_group(*, token: str, name: str, slug: str = '') -> dict[str, Any]:
    resolved = _require_account_token(token)
    state = resolved['state']
    account = resolved['account']
    if not bool((state.get('settings') or {}).get('allowGroupCreation', True)):
        raise PermissionError('group creation is disabled on this server instance')
    title = str(name or '').strip()
    if len(title) < 3:
        raise ValueError('group name must be at least 3 characters long')
    group_slug = _slugify(slug or title)
    existing_slugs = {str(row.get('slug') or '') for row in state.get('groups') or [] if isinstance(row, dict)}
    if not group_slug:
        group_slug = f'group-{secrets.token_hex(3)}'
    base_slug = group_slug
    index = 2
    while group_slug in existing_slugs:
        group_slug = f'{base_slug}-{index}'
        index += 1
    group = {
        'id': f'group_{secrets.token_hex(8)}',
        'name': title,
        'slug': group_slug,
        'createdAt': _utc_stamp(),
        'ownerAccountId': str(account.get('id') or ''),
        'members': [
            {
                'accountId': str(account.get('id') or ''),
                'role': 'owner',
                'joinedAt': _utc_stamp(),
            }
        ],
        'invites': [],
        'sessionLinks': [],
        'policy': {
            'allowMemberInvites': False,
            'allowPlayerSessionLaunch': False,
        },
    }
    state['groups'].append(group)
    _write_state(state)
    return {'group': _public_group(group, state, viewer_account_id=str(account.get('id') or ''))}


def list_player_groups(*, token: str) -> dict[str, Any]:
    resolved = _require_account_token(token)
    state = resolved['state']
    account = resolved['account']
    account_id = str(account.get('id') or '')
    groups = []
    for row in state.get('groups') or []:
        if not isinstance(row, dict):
            continue
        if _group_membership_row(row, account_id) is not None:
            groups.append(_public_group(row, state, viewer_account_id=account_id))
    return {'groups': groups}


def get_play_group(*, token: str, group_id: str) -> dict[str, Any]:
    resolved = _require_account_token(token)
    state = resolved['state']
    account = resolved['account']
    group = _find_group_by_id(state, group_id)
    if group is None:
        raise KeyError(group_id)
    if _group_membership_row(group, str(account.get('id') or '')) is None:
        raise PermissionError('not a member of this group')
    return {'group': _public_group(group, state, viewer_account_id=str(account.get('id') or ''))}


def create_group_invite(*, token: str, group_id: str, label: str = '', role: str = 'member') -> dict[str, Any]:
    resolved = _require_account_token(token)
    state = resolved['state']
    account = resolved['account']
    if not bool((state.get('settings') or {}).get('allowInviteRedemption', True)):
        raise PermissionError('group invite flow is disabled on this server instance')
    group = _find_group_by_id(state, group_id)
    if group is None:
        raise KeyError(group_id)
    membership = _group_membership_row(group, str(account.get('id') or ''))
    if membership is None:
        raise PermissionError('not a member of this group')
    member_role = str(membership.get('role') or 'member')
    policy = group.get('policy') if isinstance(group.get('policy'), dict) else {}
    if member_role not in {'owner', 'manager'} and not bool(policy.get('allowMemberInvites')):
        raise PermissionError('only the group owner or an authorized manager can create invites')
    invite_role = str(role or 'member').strip() or 'member'
    if invite_role not in {'member', 'manager'}:
        raise ValueError('invite role must be member or manager')
    code = secrets.token_urlsafe(10)
    invite = {
        'id': f'invite_{secrets.token_hex(6)}',
        'code': code,
        'label': str(label or '').strip(),
        'role': invite_role,
        'createdAt': _utc_stamp(),
        'createdByAccountId': str(account.get('id') or ''),
        'redeemedAt': '',
        'redeemedByAccountId': '',
    }
    invites = [row for row in (group.get('invites') or []) if isinstance(row, dict)]
    invites.append(invite)
    group['invites'] = invites
    _write_state(state)
    return {
        'invite': {
            'id': invite['id'],
            'code': invite['code'],
            'groupId': str(group.get('id') or ''),
            'role': invite['role'],
            'label': invite['label'],
            'createdAt': invite['createdAt'],
        },
        'group': _public_group(group, state, viewer_account_id=str(account.get('id') or '')),
    }


def redeem_group_invite(*, token: str, code: str) -> dict[str, Any]:
    resolved = _require_account_token(token)
    state = resolved['state']
    account = resolved['account']
    if not bool((state.get('settings') or {}).get('allowInviteRedemption', True)):
        raise PermissionError('group invite redemption is disabled on this server instance')
    code_value = str(code or '').strip()
    if not code_value:
        raise ValueError('invite code required')
    for group in state.get('groups') or []:
        if not isinstance(group, dict):
            continue
        for invite in group.get('invites') or []:
            if not isinstance(invite, dict):
                continue
            if str(invite.get('code') or '') != code_value:
                continue
            if str(invite.get('redeemedAt') or '').strip():
                raise ValueError('invite code already redeemed')
            if _group_membership_row(group, str(account.get('id') or '')) is not None:
                raise ValueError('account is already a member of this group')
            members = [row for row in (group.get('members') or []) if isinstance(row, dict)]
            members.append({
                'accountId': str(account.get('id') or ''),
                'role': str(invite.get('role') or 'member'),
                'joinedAt': _utc_stamp(),
            })
            group['members'] = members
            invite['redeemedAt'] = _utc_stamp()
            invite['redeemedByAccountId'] = str(account.get('id') or '')
            _write_state(state)
            return {'group': _public_group(group, state, viewer_account_id=str(account.get('id') or ''))}
    raise ValueError('unknown invite code')


def link_group_session(*, token: str, group_id: str, session_id: str, label: str = '') -> dict[str, Any]:
    resolved = _require_account_token(token)
    state = resolved['state']
    account = resolved['account']
    if not bool((state.get('settings') or {}).get('allowPlayerSessionLinking', True)):
        raise PermissionError('group session linking is disabled on this server instance')
    group = _find_group_by_id(state, group_id)
    if group is None:
        raise KeyError(group_id)
    membership = _group_membership_row(group, str(account.get('id') or ''))
    if membership is None:
        raise PermissionError('not a member of this group')
    role = str(membership.get('role') or 'member')
    if role not in {'owner', 'manager'}:
        raise PermissionError('only the group owner or manager can link a session')
    normalized_session_id = str(session_id or '').strip()
    if not normalized_session_id:
        raise ValueError('session id required')
    links = [row for row in (group.get('sessionLinks') or []) if isinstance(row, dict)]
    for row in links:
        if str(row.get('sessionId') or '') == normalized_session_id:
            row['label'] = str(label or row.get('label') or '').strip()
            row['linkedAt'] = _utc_stamp()
            row['linkedByAccountId'] = str(account.get('id') or '')
            _write_state(state)
            return {'group': _public_group(group, state, viewer_account_id=str(account.get('id') or ''))}
    links.append({
        'sessionId': normalized_session_id,
        'label': str(label or normalized_session_id).strip(),
        'linkedAt': _utc_stamp(),
        'linkedByAccountId': str(account.get('id') or ''),
        'playerLaunchEnabled': False,
        'launchAuthority': 'manager_only',
    })
    group['sessionLinks'] = links
    _write_state(state)
    return {'group': _public_group(group, state, viewer_account_id=str(account.get('id') or ''))}


__all__ = [
    'server_instance_status',
    'configure_server_settings',
    'register_player_account',
    'login_player_account',
    'logout_player_account',
    'get_player_profile',
    'create_play_group',
    'list_player_groups',
    'get_play_group',
    'create_group_invite',
    'redeem_group_invite',
    'link_group_session',
]
