"""Compositional world naming — no complete predefined proper names.

Generated titles, regions, places, landmarks, institutions, factions and NPCs
are composed from language, local society conventions, era and entity function.
Canon names from the table, a chosen pack or an explicit historical frame are
registered and never overwritten. Each assigned name is stored with the entity id.
"""
from __future__ import annotations

import random
import re
from typing import Any

_SAFE = re.compile(r'[^a-z0-9_\-]+')

# Building blocks only — never emitted alone as a finished proper name for places/factions.
_ONSETS = (
    'b', 'br', 'c', 'cl', 'cr', 'd', 'dr', 'f', 'fl', 'fr', 'g', 'gl', 'gr', 'h', 'j',
    'k', 'kr', 'l', 'm', 'n', 'p', 'pl', 'pr', 'qu', 'r', 's', 'sc', 'sp', 'st', 't',
    'th', 'tr', 'v', 'vr', 'w', 'y', 'z',
)
_NUCLEI = ('a', 'e', 'i', 'o', 'u', 'ai', 'au', 'ei', 'ie', 'oa', 'ou')
_CODAS = ('', '', 'n', 'r', 'l', 's', 'm', 'th', 'nd', 'st', 'rk', 'll', 'ss')

# Pattern vocabularies: common nouns / relational particles, not finished toponyms.
_PLACE_NOUNS = {
    'fr': {
        'archaic': ('val', 'gué', 'col', 'lande', 'bourg', 'havre', 'marche', 'rocher', 'clairière'),
        'early_modern': ('quartier', 'faubourg', 'port', 'place', 'cour', 'halle'),
        'industrial': ('atelier', 'quai', 'gare', 'usine', 'entrepôt', 'passerelle'),
        'contemporary': ('quartier', 'cité', 'avenue', 'square', 'bassin', 'parc'),
        'spacefaring': ('habitat', 'nœud', 'quai', 'anneau', 'relais', 'baie', 'spire'),
    },
    'en': {
        'archaic': ('vale', 'ford', 'pass', 'heath', 'burgh', 'haven', 'march', 'crag', 'glade'),
        'early_modern': ('ward', 'suburb', 'harbor', 'square', 'court', 'hall'),
        'industrial': ('works', 'quay', 'yard', 'mill', 'wharf', 'bridge'),
        'contemporary': ('district', 'borough', 'avenue', 'plaza', 'basin', 'park'),
        'spacefaring': ('habitat', 'node', 'dock', 'ring', 'relay', 'bay', 'spire'),
    },
}
_FACTION_FORMS = {
    'fr': {
        'archaic': ('Compagnie', 'Ordre', 'Guilde', 'Maison', 'Confrérie'),
        'early_modern': ('Société', 'Chambre', 'Compagnie', 'Ligue'),
        'industrial': ('Syndicat', 'Comité', 'Consortium', 'Ligue'),
        'contemporary': ('Collectif', 'Réseau', 'Coalition', 'Bureau'),
        'spacefaring': ('Conseil', 'Direction', 'Assemblée', 'Combine', 'Ligue'),
    },
    'en': {
        'archaic': ('Company', 'Order', 'Guild', 'House', 'Brotherhood'),
        'early_modern': ('Society', 'Chamber', 'Company', 'League'),
        'industrial': ('Syndicate', 'Committee', 'Consortium', 'League'),
        'contemporary': ('Collective', 'Network', 'Coalition', 'Bureau'),
        'spacefaring': ('Council', 'Directorate', 'Assembly', 'Combine', 'League'),
    },
}
_TITLE_FORMS = {
    'fr': {
        'archaic': ('Les serments de {stem}', 'Le domaine de {stem}', 'La marche de {stem}', 'Les routes de {stem}'),
        'early_modern': ('La cité de {stem}', 'Les affaires de {stem}', 'Le port de {stem}'),
        'industrial': ('Les ateliers de {stem}', 'La ligne de {stem}', 'Les quais de {stem}'),
        'contemporary': ('Les chemins de {stem}', 'La ville de {stem}', 'Le réseau de {stem}'),
        'spacefaring': ('Les routes de {stem}', 'L’orbite de {stem}', 'Les relais de {stem}', 'Les habitats de {stem}'),
    },
    'en': {
        'archaic': ('Oaths of {stem}', 'Realm of {stem}', 'March of {stem}', 'Roads of {stem}'),
        'early_modern': ('City of {stem}', 'Affairs of {stem}', 'Port of {stem}'),
        'industrial': ('Works of {stem}', 'Line of {stem}', 'Quays of {stem}'),
        'contemporary': ('Paths of {stem}', 'City of {stem}', 'Network of {stem}'),
        'spacefaring': ('Routes of {stem}', 'Orbit of {stem}', 'Relays of {stem}', 'Habitats of {stem}'),
    },
}
# Given-name endings only — never emitted alone as a finished first name.
_GIVEN_ENDINGS = {
    'fr': {
        'archaic': ('ael', 'en', 'eth', 'is', 'or', 'yn', 'el'),
        'early_modern': ('ette', 'ine', 'ard', 'eau', 'ès', 'on'),
        'industrial': ('ine', 'ette', 'ard', 'el', 'ette'),
        'contemporary': ('a', 'o', 'el', 'an', 'ia', 'ys'),
        'spacefaring': ('i', 'a', 'en', 'or', 'yn', 'ex'),
    },
    'en': {
        'archaic': ('en', 'or', 'yn', 'a', 'el', 'ith'),
        'early_modern': ('a', 'en', 'el', 'ith', 'on'),
        'industrial': ('a', 'el', 'en', 'y', 'or'),
        'contemporary': ('a', 'en', 'or', 'y', 'an'),
        'spacefaring': ('i', 'a', 'en', 'or', 'yn', 'ex'),
    },
}
_PERSON_SURNAME_PATTERNS = {
    'fr': {
        'archaic': ('{stem}', 'de {stem}', 'du {stem}'),
        'early_modern': ('{stem}', 'de {stem}'),
        'industrial': ('{stem}', '{stem}ier'),
        'contemporary': ('{stem}',),
        'spacefaring': ('{stem}', '{stem}-Kim', '{stem} Vale'),  # Vale as particle is bad - avoid
    },
    'en': {
        'archaic': ('{stem}', 'of {stem}'),
        'early_modern': ('{stem}',),
        'industrial': ('{stem}',),
        'contemporary': ('{stem}',),
        'spacefaring': ('{stem}',),
    },
}

# Strip accidental complete-name particles from surname patterns.
_PERSON_SURNAME_PATTERNS['fr']['spacefaring'] = ('{stem}', '{stem}-Kim')
_PERSON_SURNAME_PATTERNS['en']['spacefaring'] = ('{stem}',)


def _language(raw: str) -> str:
    return 'fr' if str(raw or 'fr').lower().startswith('fr') else 'en'


def _era_family(era: str, genre: str = '') -> str:
    e = str(era or '').casefold()
    g = str(genre or '').casefold()
    if e in {'near_future', 'far_future'} or g in {
        'hard_science', 'science_fiction', 'transhuman_scifi', 'grim_scifi', 'cyberpunk',
    }:
        return 'spacefaring'
    if e in {'industrial'} or g in {'steampunk'}:
        return 'industrial'
    if e in {'modern', 'contemporary'} or g in {'realistic', 'urban_gothic', 'mythos_horror'}:
        return 'contemporary'
    if e in {'early_modern'}:
        return 'early_modern'
    return 'archaic'


def invent_stem(rng: random.Random, *, syllables: int | None = None) -> str:
    count = syllables if syllables is not None else rng.randint(1, 2)
    parts: list[str] = []
    for _ in range(max(1, count)):
        parts.append(rng.choice(_ONSETS) + rng.choice(_NUCLEI) + rng.choice(_CODAS))
    stem = ''.join(parts)
    return stem[:1].upper() + stem[1:]


def invent_given(rng: random.Random, *, language: str, family: str) -> str:
    """Compose a given name from phonemes + era/language endings (no fixed forenames)."""
    lang = _language(language)
    fam = family if family in _GIVEN_ENDINGS[lang] else 'archaic'
    onset = rng.choice(_ONSETS)
    nucleus = rng.choice(_NUCLEI)
    ending = rng.choice(_GIVEN_ENDINGS[lang][fam])
    # Avoid clumsy double vowels when ending starts with the same vowel the nucleus ends on.
    if ending and ending[0] in 'aeiouy' and nucleus and nucleus[-1] == ending[0]:
        trimmed = ending[1:]
        ending = trimmed if trimmed else rng.choice(('n', 'r', 'l', 's', 'th'))
    raw = f'{onset}{nucleus}{ending}'
    return raw[:1].upper() + raw[1:]


def _unique(ledger: 'WorldNameLedger', candidate: str) -> str:
    base = re.sub(r'\s+', ' ', str(candidate or '').strip())
    if not base:
        base = invent_stem(ledger.rng)
    key = base.casefold()
    if key not in ledger.used:
        return base
    for _ in range(48):
        alt = f'{base} {invent_stem(ledger.rng, syllables=1)}'
        if alt.casefold() not in ledger.used:
            return alt
    return f'{base} {ledger.rng.randint(2, 97)}'


class WorldNameLedger:
    """Assign each generated name once and keep it with the entity identity."""

    def __init__(
        self,
        *,
        seed: int,
        language: str = 'fr',
        genre: str = 'fantasy',
        era: str = 'medieval',
        tone: str = 'heroic',
        society_hint: str = '',
    ) -> None:
        self.seed = int(seed)
        self.rng = random.Random(self.seed ^ 0x4E414D45)
        self.language = _language(language)
        self.genre = str(genre or 'fantasy')
        self.era = str(era or 'medieval')
        self.tone = str(tone or 'heroic')
        self.society_hint = str(society_hint or '')
        self.family = _era_family(self.era, self.genre)
        self.used: set[str] = set()
        self.by_id: dict[str, dict[str, Any]] = {}
        self.families: dict[str, dict[str, Any]] = {}
        self.event_traces: dict[str, dict[str, Any]] = {}

    def snapshot(self) -> dict[str, Any]:
        return {
            'version': 'world_naming_v1',
            'seed': self.seed,
            'language': self.language,
            'genre': self.genre,
            'era': self.era,
            'tone': self.tone,
            'societyHint': self.society_hint,
            'usedNames': sorted(self.used),
            'byId': {k: dict(v) for k, v in self.by_id.items()},
            'families': {k: dict(v) for k, v in self.families.items()},
            'eventTraces': {k: dict(v) for k, v in self.event_traces.items()},
        }

    @classmethod
    def from_snapshot(cls, data: dict[str, Any] | None) -> 'WorldNameLedger':
        raw = data if isinstance(data, dict) else {}
        ledger = cls(
            seed=int(raw.get('seed') or 1),
            language=str(raw.get('language') or 'fr'),
            genre=str(raw.get('genre') or 'fantasy'),
            era=str(raw.get('era') or 'medieval'),
            tone=str(raw.get('tone') or 'heroic'),
            society_hint=str(raw.get('societyHint') or ''),
        )
        ledger.used = {str(x).casefold() for x in (raw.get('usedNames') or []) if str(x).strip()}
        for eid, row in (raw.get('byId') or {}).items():
            if isinstance(row, dict) and row.get('name'):
                ledger.by_id[str(eid)] = dict(row)
                ledger.used.add(str(row['name']).casefold())
        for fid, row in (raw.get('families') or {}).items():
            if isinstance(row, dict):
                ledger.families[str(fid)] = dict(row)
        for eid, row in (raw.get('eventTraces') or {}).items():
            if isinstance(row, dict):
                ledger.event_traces[str(eid)] = dict(row)
        return ledger

    def register_canon(self, entity_id: str, name: str, *, kind: str, reason: str = 'canon') -> str:
        """Preserve a table/pack/historical name with its entity id."""
        eid = str(entity_id or '').strip() or f'canon:{kind}:{name}'
        label = re.sub(r'\s+', ' ', str(name or '').strip())
        if not label:
            return ''
        existing = self.by_id.get(eid)
        if existing and existing.get('name'):
            return str(existing['name'])
        self.used.add(label.casefold())
        self.by_id[eid] = {
            'id': eid,
            'name': label,
            'kind': kind,
            'source': 'canon',
            'reason': reason,
        }
        return label

    def get(self, entity_id: str) -> str:
        row = self.by_id.get(str(entity_id or ''))
        return str((row or {}).get('name') or '')

    def ensure_family(self, family_id: str, *, reason: str) -> dict[str, Any]:
        fid = str(family_id or '').strip() or f'family:{invent_stem(self.rng)}'
        if fid not in self.families:
            surname = _unique(self, invent_stem(self.rng))
            self.families[fid] = {
                'id': fid,
                'surname': surname,
                'reason': reason,
            }
        return self.families[fid]

    def ensure_event_trace(self, event_id: str, *, reason: str) -> dict[str, Any]:
        eid = str(event_id or '').strip() or f'event:{invent_stem(self.rng)}'
        if eid not in self.event_traces:
            stem = invent_stem(self.rng)
            self.event_traces[eid] = {
                'id': eid,
                'stem': stem,
                'reason': reason,
                'placeIds': [],
            }
        return self.event_traces[eid]

    def name(
        self,
        entity_id: str,
        *,
        kind: str,
        function: str = '',
        role: str = '',
        family_id: str = '',
        event_id: str = '',
        related_place: str = '',
    ) -> str:
        eid = str(entity_id or '').strip() or f'{kind}:{self.rng.randint(1, 10_000_000)}'
        existing = self.by_id.get(eid)
        if existing and existing.get('name'):
            return str(existing['name'])

        lang = self.language
        family = self.family
        fn = str(function or role or kind or '').casefold()
        reason_bits: list[str] = []

        if kind in {'person', 'npc', 'character'}:
            used_givens = {
                str(row.get('name') or '').split()[0].casefold()
                for row in self.by_id.values()
                if str(row.get('kind') or '') in {'person', 'npc', 'character'} and str(row.get('name') or '').split()
            }
            if family_id:
                used_givens |= {
                    str(row.get('name') or '').split()[0].casefold()
                    for row in self.by_id.values()
                    if str(row.get('familyId') or '') == str(family_id) and str(row.get('name') or '').split()
                }
            given = invent_given(self.rng, language=lang, family=family)
            for _ in range(24):
                if given.casefold() not in used_givens:
                    break
                given = invent_given(self.rng, language=lang, family=family)
            if family_id:
                fam = self.ensure_family(family_id, reason=f'household continuity around {related_place or fn or "the locality"}')
                surname = str(fam['surname'])
                reason_bits.append(str(fam['reason']))
            else:
                stem = invent_stem(self.rng)
                pattern = self.rng.choice(_PERSON_SURNAME_PATTERNS[lang][family])
                surname = pattern.format(stem=stem)
            label = _unique(self, f'{given} {surname}'.strip())
            reason_bits.append(f'given composed for {family} {lang}')
            # Keep familyId on the assignment for later kinship queries.
            family_id = str(family_id or '')
        elif kind in {'world', 'title'}:
            stem = invent_stem(self.rng)
            pattern = self.rng.choice(_TITLE_FORMS[lang][family])
            label = _unique(self, pattern.format(stem=stem))
            reason_bits.append(f'title shaped by {self.tone} {self.genre} conventions')
        elif kind in {'faction', 'institution'}:
            form = self.rng.choice(_FACTION_FORMS[lang][family])
            if event_id:
                trace = self.ensure_event_trace(event_id, reason=f'shared institutional memory of {fn or "a founding pressure"}')
                stem = str(trace['stem'])
                reason_bits.append(str(trace['reason']))
            else:
                stem = invent_stem(self.rng)
            if lang == 'fr':
                label = _unique(self, f'{form} de {stem}')
            else:
                label = _unique(self, f'{stem} {form}')
            reason_bits.append(f'function={fn or kind}')
        elif kind in {'region', 'place', 'location', 'landmark'}:
            noun = self.rng.choice(_PLACE_NOUNS[lang][family])
            if event_id:
                trace = self.ensure_event_trace(
                    event_id,
                    reason=f'places still marked by {fn or "the same local upheaval"}',
                )
                stem = str(trace['stem'])
                place_ids = list(trace.get('placeIds') or [])
                place_ids.append(eid)
                trace['placeIds'] = place_ids[:12]
                reason_bits.append(str(trace['reason']))
            else:
                stem = invent_stem(self.rng)
            if lang == 'fr':
                if self.rng.random() < 0.45:
                    label = _unique(self, f'{stem}{noun}' if noun in {'val', 'gué', 'bourg', 'havre'} else f'{noun.capitalize()} {stem}')
                else:
                    label = _unique(self, f'{noun.capitalize()} de {stem}')
            else:
                if self.rng.random() < 0.45:
                    label = _unique(self, f'{stem} {noun}'.title() if ' ' not in noun else f'{stem}{noun}')
                else:
                    label = _unique(self, f'{stem} {noun}'.title())
            reason_bits.append(f'function={fn or kind}')
        else:
            label = _unique(self, invent_stem(self.rng))

        self.used.add(label.casefold())
        self.by_id[eid] = {
            'id': eid,
            'name': label,
            'kind': kind,
            'source': 'generated',
            'function': fn,
            'reason': '; '.join(reason_bits) if reason_bits else f'composed for {kind}',
            'familyId': str(family_id or ''),
            'eventId': str(event_id or ''),
        }
        return label


def ledger_from_payload(payload: dict[str, Any] | None) -> WorldNameLedger:
    raw = payload if isinstance(payload, dict) else {}
    return WorldNameLedger(
        seed=int(raw.get('seed') or 1),
        language=str(raw.get('language') or 'fr'),
        genre=str(raw.get('genre') or 'fantasy'),
        era=str(raw.get('era') or 'medieval'),
        tone=str(raw.get('tone') or 'heroic'),
        society_hint=str(raw.get('societyHint') or raw.get('secrecy') or ''),
    )
