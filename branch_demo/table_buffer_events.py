from __future__ import annotations

from copy import deepcopy
from typing import Any

_TABLE_BUFFER_EVENT_ROWS = [
    {'value': 'table_talk_buffer', 'label': 'Table-talk buffer'},
    {'value': 'low_load_scene_event', 'label': 'Low-load scene event'},
    {'value': 'quiet_regie_only', 'label': 'Quiet regie only'},
]

_TABLE_TALK_BANKS = {
    'fr': [
        "Avant que la scène ne tranche, mettez-vous d’accord à voix haute : qui prend la parole, qui observe, et qu’est-ce que vous refusez de révéler ?",
        "Le MJ vous laisse ce battement : confrontez vos hypothèses entre joueurs avant que le prochain signe n’arrive.",
        "Un silence utile tombe sur la table. Dites maintenant ce que vos personnages se murmurent, contestent ou préparent ensemble.",
    ],
    'en': [
        "Before the scene tips, agree out loud: who speaks, who watches, and what do you refuse to reveal?",
        "The GM leaves this beat open: compare your theories at the table before the next sign arrives.",
        "A useful silence settles over the table. Say what your characters whisper, contest, or prepare together.",
    ],
}

_LOW_LOAD_EVENT_BANKS = {
    'fr': [
        "Un détail facile à jouer traverse la scène : un bruit proche, un regard évité, une porte qui hésite. Personne n’est encore forcé d’agir, mais la table peut réagir.",
        "Le décor bouge d’un cran sans changer les règles : une lumière vacille, quelqu’un se tait trop vite, un objet attire brièvement l’attention.",
        "Le MJ pose un micro-événement simple : rien ne se résout encore, mais chacun peut dire ce qu’il surveille pendant ce bref battement.",
    ],
    'en': [
        "A simple playable detail crosses the scene: a nearby sound, an avoided glance, a door that hesitates. Nobody is forced to act yet, but the table may react.",
        "The set shifts by one small step without changing the rules: a light flickers, someone falls silent too quickly, an object briefly draws attention.",
        "The GM drops a low-load micro-event: nothing resolves yet, but everyone may say what they watch during this short beat.",
    ],
}


def table_buffer_event_rows() -> list[dict[str, str]]:
    return [dict(row) for row in _TABLE_BUFFER_EVENT_ROWS]


def build_table_buffer_event_manifest() -> dict[str, Any]:
    return {
        'version': 'table_buffer_events_v1',
        'states': table_buffer_event_rows(),
        'eventKinds': ['table_talk_buffer', 'low_load_scene_event'],
        'tableTalkBanks': deepcopy(_TABLE_TALK_BANKS),
        'lowLoadEventBanks': deepcopy(_LOW_LOAD_EVENT_BANKS),
        'contract': {
            'buysGenerationTime': True,
            'forcesOrInvitesPlayerTalk': True,
            'lowLoadForGm': True,
            'doesNotResolveAction': True,
            'doesNotAdvanceTurnByItself': True,
            'doesNotExposeTechnicalCause': True,
            'noFakeProgressTelemetry': True,
            'keepsHiddenRegieHidden': True,
        },
        'guidance': 'Quand la génération lourde continue, le MJ peut poser une relance de table bavarde ou un micro-événement très facile à gérer. Cela occupe vraiment la table sans inventer de progression technique ni voler le tour.',
    }


def _language_for_state(state: dict[str, Any] | None) -> str:
    config = state.get('config') if isinstance(state, dict) and isinstance(state.get('config'), dict) else {}
    lang = str(config.get('language') or 'fr').strip().lower()
    return 'fr' if lang.startswith('fr') else 'en'


def _scene_seed(state: dict[str, Any] | None, job: dict[str, Any] | None) -> str:
    scene = state.get('scene') if isinstance(state, dict) and isinstance(state.get('scene'), dict) else {}
    parts = [
        str((state or {}).get('turn') or 0),
        str(scene.get('location') or ''),
        str(scene.get('objective') or ''),
        str((job or {}).get('kind') or ''),
        str((job or {}).get('sourceText') or ''),
    ]
    return '|'.join(parts)


def _pick(rows: list[str], seed: str) -> str:
    if not rows:
        return ''
    total = 0
    for char in str(seed or ''):
        total = (total * 33 + ord(char)) % 1000003
    return rows[total % len(rows)]


def resolve_table_buffer_event(
    *,
    state: dict[str, Any] | None = None,
    job: dict[str, Any] | None = None,
    last_kind: str = '',
    pending_roll_count: int = 0,
    reaction_open: bool = False,
) -> dict[str, Any]:
    """Choose a small player-facing buffer event without claiming progress.

    The resolver is intentionally deterministic and cheap. It is not a provider call;
    it gives the MJ an easy-to-manage beat while heavier hidden work continues.
    """
    if pending_roll_count or reaction_open:
        return {
            'version': 'table_buffer_event_resolution_v1',
            'status': 'withheld_blocking_resolution',
            'kind': 'quiet_regie_only',
            'text': '',
            'playerVisible': False,
            'reason': 'pending_roll_or_reaction_window',
            'doesNotAdvanceTurnByItself': True,
            'noFakeProgressTelemetry': True,
        }
    requested = str((job or {}).get('kind') or '').strip()
    if requested not in {'table_talk_buffer', 'low_load_scene_event'}:
        requested = 'table_talk_buffer'
    # Avoid repeating the same buffer shape twice in a row when both are available.
    kind = 'low_load_scene_event' if requested == last_kind and requested == 'table_talk_buffer' else requested
    lang = _language_for_state(state)
    banks = _LOW_LOAD_EVENT_BANKS if kind == 'low_load_scene_event' else _TABLE_TALK_BANKS
    text = _pick(banks.get(lang) or banks.get('en') or [], _scene_seed(state, job) + '|' + kind)
    return {
        'version': 'table_buffer_event_resolution_v1',
        'status': 'ready',
        'kind': kind,
        'label': 'Micro-événement simple' if kind == 'low_load_scene_event' and lang == 'fr' else ('Low-load event' if kind == 'low_load_scene_event' else ('Relance de parole' if lang == 'fr' else 'Table-talk prompt')),
        'text': text,
        'playerVisible': True,
        'buysGenerationTime': True,
        'lowLoadForGm': True,
        'doesNotResolveAction': True,
        'doesNotAdvanceTurnByItself': True,
        'doesNotExposeTechnicalCause': True,
        'noFakeProgressTelemetry': True,
        'guidance': 'Use as a real table beat: let players talk or react, while hidden computation continues in slices.',
    }
