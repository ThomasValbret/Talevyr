"""One public source of truth for seat, character and ready indicators."""
from typing import Any


def player_readiness(state: dict[str, Any]) -> dict[str, Any]:
    humans = {str(a.get('id')): a for a in (state.get('actors') or {}).get('humans', [])
              if isinstance(a, dict) and a.get('id')}
    flags = (state.get('lobby') or {}).get('ready') or {}
    seats, actors, rows = set(), set(), []
    for claim in (state.get('tableSync') or {}).get('seatClaims', []):
        if not isinstance(claim, dict) or claim.get('role', 'player') != 'player':
            continue
        seat, actor = str(claim.get('seatId') or ''), str(claim.get('actorId') or '')
        if not seat or seat in seats:
            continue
        seats.add(seat)
        assigned = actor in humans and actor not in actors
        if assigned:
            actors.add(actor)
        rows.append({'seatId': seat, 'displayName': str(claim.get('displayName') or seat),
                     'actorId': actor if assigned else '',
                     'characterName': str(humans[actor].get('name') or actor) if assigned else '',
                     'assigned': assigned, 'ready': assigned and flags.get(seat) is True})
    expected = max(0, int((state.get('config') or {}).get('humanPlayers') or 0))
    joined = sum(r['assigned'] for r in rows)
    ready = sum(r['ready'] for r in rows)
    return {'expected': expected, 'joined': joined, 'ready': ready,
            'missing': max(0, expected - joined), 'allReady': ready >= expected,
            'players': rows}


def repair_unassigned_seats(state: dict[str, Any]) -> bool:
    """Repair old Auto / plus tard seats once; a newly assigned sheet needs review."""
    humans = [str(a.get('id')) for a in (state.get('actors') or {}).get('humans', [])
              if isinstance(a, dict) and a.get('id')]
    claims = (state.get('tableSync') or {}).get('seatClaims') or []
    used = {str(c.get('actorId') or '') for c in claims if isinstance(c, dict)}
    available = [actor for actor in humans if actor not in used]
    changed = False
    for claim in claims:
        if not available:
            break
        if not isinstance(claim, dict) or claim.get('role', 'player') != 'player' or claim.get('actorId') or not claim.get('seatId'):
            continue
        claim['actorId'] = available.pop(0)
        note = ((state.get('lobby') or {}).get('bioNotes') or {}).get(claim['seatId'])
        if isinstance(note, str) and note.strip():
            actor = next(a for a in state['actors']['humans'] if str(a.get('id')) == claim['actorId'])
            actor['biography'] = note.strip()
        state.setdefault('lobby', {}).setdefault('ready', {})[claim['seatId']] = False
        changed = True
    return changed
