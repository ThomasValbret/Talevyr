"""Lot 21 — resolve natural-language addressees to table actors.

Lot 20 showed that recipient_first only fired when the UI set addressedToActorId.
Players often name characters in free text ("Aster, can you…", "Lyra and Tor…").
"""
from __future__ import annotations

import re
from typing import Any


_ADDRESS_PREFIXES = (
    r"(?:je (?:dis|demande|parle|réponds) à|i (?:tell|ask|answer|speak to)|à|to)\s+",
)


def _normalize_name(value: str) -> str:
    return re.sub(r'\s+', ' ', str(value or '').strip().lower())


def _actor_aliases(actor: dict[str, Any]) -> list[str]:
    names = [str(actor.get('name') or '')]
    for key in ('shortName', 'alias', 'displayName'):
        if actor.get(key):
            names.append(str(actor.get(key) or ''))
    aliases = actor.get('aliases') if isinstance(actor.get('aliases'), list) else []
    names.extend(str(item) for item in aliases if str(item).strip())
    # First token helps "Aster, …" when full name is "Aster Quill".
    for name in list(names):
        parts = str(name).split()
        if parts:
            names.append(parts[0])
    seen: set[str] = set()
    out: list[str] = []
    for name in names:
        norm = _normalize_name(name)
        if len(norm) < 2 or norm in seen:
            continue
        seen.add(norm)
        out.append(norm)
    # Prefer longer matches first.
    out.sort(key=len, reverse=True)
    return out


def list_addressable_actors(state: dict[str, Any], *, speaker_id: str = '') -> list[dict[str, Any]]:
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    rows: list[dict[str, Any]] = []
    for bucket in ('npcs', 'aiPlayers', 'humans'):
        for row in actors.get(bucket) or []:
            if not isinstance(row, dict):
                continue
            actor_id = str(row.get('id') or '')
            if not actor_id or (speaker_id and actor_id == speaker_id):
                continue
            if row.get('lifeStatus') in {'dead', 'absent'}:
                continue
            rows.append(row)
    return rows


def resolve_natural_addressees(
    state: dict[str, Any],
    *,
    text: str,
    speaker_id: str = '',
    limit: int = 4,
) -> list[dict[str, Any]]:
    """Return actors clearly named / addressed in free text, in mention order."""
    raw = str(text or '').strip()
    if not raw:
        return []
    lower = raw.lower()
    candidates = list_addressable_actors(state, speaker_id=speaker_id)
    hits: list[tuple[int, dict[str, Any]]] = []
    occupied: list[tuple[int, int]] = []

    def overlaps(start: int, end: int) -> bool:
        return any(not (end <= a or start >= b) for a, b in occupied)

    for actor in candidates:
        for alias in _actor_aliases(actor):
            # Word-ish boundary: avoid matching inside longer tokens.
            pattern = r'(?<![a-z0-9_])' + re.escape(alias) + r'(?![a-z0-9_])'
            match = re.search(pattern, lower, flags=re.IGNORECASE)
            if not match:
                continue
            start, end = match.start(), match.end()
            if overlaps(start, end):
                continue
            # Prefer mentions that look like addresses (name at start, vocative comma, or prefix).
            prefix = lower[max(0, start - 24):start]
            vocative = end < len(lower) and lower[end:end + 1] in {',', ':', '!', '?'}
            leading = start <= 2 or bool(re.search(r'(?:^|[\n.!?]\s*)$', lower[:start]))
            prefixed = any(re.search(p + r'$', prefix) for p in _ADDRESS_PREFIXES)
            if not (vocative or leading or prefixed or ' à ' in prefix or ' to ' in prefix):
                # Still accept a clear full-name mention in short utterances.
                if len(alias.split()) < 2 and len(raw) > 80:
                    continue
            occupied.append((start, end))
            hits.append((start, actor))
            break
    hits.sort(key=lambda item: item[0])
    unique: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for _, actor in hits:
        actor_id = str(actor.get('id') or '')
        if actor_id in seen_ids:
            continue
        seen_ids.add(actor_id)
        unique.append(actor)
        if len(unique) >= max(1, min(int(limit or 4), 6)):
            break
    return unique


def apply_natural_address_to_intent(
    state: dict[str, Any],
    player_intent: dict[str, Any] | None,
    *,
    text: str,
    speaker_id: str = '',
) -> dict[str, Any]:
    """Fill addressedToActorId(s) from natural language when the UI left them empty."""
    intent = dict(player_intent or {})
    if str(intent.get('addressedToActorId') or intent.get('targetActorId') or '').strip():
        return intent
    matches = resolve_natural_addressees(state, text=text, speaker_id=speaker_id, limit=4)
    if not matches:
        return intent
    primary = matches[0]
    intent['addressedToActorId'] = str(primary.get('id') or '')
    intent['addressedToActorName'] = str(primary.get('name') or '')
    if not intent.get('targetActorId'):
        intent['targetActorId'] = intent['addressedToActorId']
    if len(matches) > 1:
        intent['addressedToActorIds'] = [str(row.get('id') or '') for row in matches if str(row.get('id') or '')]
        intent['addressedToActorNames'] = [str(row.get('name') or '') for row in matches if str(row.get('name') or '')]
        intent['multiRecipient'] = True
    intent['addressResolution'] = 'natural_language_v1'
    return intent
