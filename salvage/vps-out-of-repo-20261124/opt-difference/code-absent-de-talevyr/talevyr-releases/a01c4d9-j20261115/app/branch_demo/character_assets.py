from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONTENT_ROOT = Path(__file__).resolve().parent.parent / 'branch_demo_content'
BUILTIN_ROOT = CONTENT_ROOT / 'character_rosters'
USER_ROOT = CONTENT_ROOT / 'user_library' / 'character_rosters'
SAFE_ID_RE = re.compile(r'[^a-z0-9_\-]+')

def _stamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')

def _sid(text: str) -> str:
    cleaned = SAFE_ID_RE.sub('_', str(text or '').lower()).strip('_')
    return cleaned[:64] or 'roster_asset'

def _normalize_payload(payload: dict[str, Any], *, builtin: bool) -> dict[str, Any]:
    title = str(payload.get('title') or payload.get('campaignName') or 'Character Roster Asset').strip() or 'Character Roster Asset'
    rid = _sid(payload.get('id') or title)
    if not builtin and not rid.startswith('user_'):
        rid = f'user_{rid}'
    return {
        'id': rid,
        'title': title,
        'description': str(payload.get('description') or '').strip(),
        'worldId': str(payload.get('worldId') or ''),
        'rulesetId': str(payload.get('rulesetId') or ''),
        'playerCharacters': list(payload.get('playerCharacters') or []),
        'aiCharacters': list(payload.get('aiCharacters') or []),
        'npcCharacters': list(payload.get('npcCharacters') or []),
        'tags': [str(x).strip() for x in (payload.get('tags') or []) if str(x).strip()][:10],
        'createdAt': str(payload.get('createdAt') or _stamp()),
        'builtin': builtin,
    }

def _load_folder(folder: Path, *, builtin: bool) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not folder.exists():
        return rows
    for path in sorted(folder.glob('*.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        rows.append(_normalize_payload(data, builtin=builtin))
    return rows

def list_character_assets() -> list[dict[str, Any]]:
    rows = _load_folder(BUILTIN_ROOT, builtin=True) + _load_folder(USER_ROOT, builtin=False)
    rows.sort(key=lambda row: (0 if row.get('builtin') else 1, row.get('title') or row.get('id') or ''))
    return rows

def get_character_asset(asset_id: str) -> dict[str, Any]:
    for row in list_character_assets():
        if row['id'] == asset_id:
            return row
    raise KeyError(asset_id)

def save_character_asset(payload: dict[str, Any]) -> dict[str, Any]:
    record = _normalize_payload(payload if isinstance(payload, dict) else {}, builtin=False)
    USER_ROOT.mkdir(parents=True, exist_ok=True)
    (USER_ROOT / f"{record['id']}.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding='utf-8')
    return {'saved': True, 'record': record}
