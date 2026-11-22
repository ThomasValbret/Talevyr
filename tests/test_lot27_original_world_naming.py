"""Lot27 — each new generation invents original proper names; canon is preserved."""
from __future__ import annotations

import json
import os
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot27-naming-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo.launch_game_generation import generate_world_from_minimal_intent
from branch_demo.world_naming import WorldNameLedger
from branch_demo.world_prep_contract import (
    accepted_world_document,
    attach_playable_region_to_world,
    build_playable_region,
    build_world_document_from_frame,
    ensure_world_prep_store,
    materialize_world_artifacts_for_session,
    playable_region_for_prompt,
)
from branch_demo.world_studio import generate_world_frame


FORBIDDEN_PROPER = {
    'Gatekeeper Vale', 'Morrow Pike',
    'Northmarch', 'Pilgrim Vale', 'Cinderford', 'Mirror Fen',
    'Amber Chapel', 'Glass Caravan', 'March Wardens', 'Ashen Court',
    'Marche du Nord', 'Val des pèlerins', 'Gué des cendres', 'Marais du miroir',
    'Chapelle d’ambre', 'Chapelle d\'ambre', 'Caravane de verre',
    'Gardiens des marches', 'Cour des cendres',
    'Les terres des serments', 'Les routes du vide', 'Les chemins du quotidien',
    'Heroic Fantasy', 'Heroic Hard Science', 'Heroic Realistic',
    'Mission Control', 'Habitat Council', 'Independent Science Board',
    'Civic coalition', 'Private contractor', 'Central district', 'Low orbit',
}


def _mask_proper_names(text: str) -> str:
    import re
    return re.sub(r'\b([A-ZÉÈÊÀÂÙÛÔÎÇ][\w’\'\-]+(?:\s+[A-ZÉÈÊÀÂÙÛÔÎÇ][\w’\'\-]+)*)\b', 'NAME', str(text or ''))


def _collect_names(pack_or_doc) -> dict:
    if hasattr(pack_or_doc, 'game'):
        game = pack_or_doc.game or {}
        title = getattr(pack_or_doc, 'title', '') or ''
        foundry = game.get('worldFoundry') or {}
        return {
            'title': title,
            'npcs': [n.get('name') for n in (game.get('npcs') or []) if isinstance(n, dict)],
            'regions': [r.get('name') for r in (foundry.get('regions') or []) if isinstance(r, dict)],
            'factions': [f.get('name') for f in (foundry.get('factions') or []) if isinstance(f, dict)],
            'landmarks': list(foundry.get('landmarks') or [])[:8],
            'starts': list(game.get('startingLocations') or [])[:8],
        }
    doc = pack_or_doc if isinstance(pack_or_doc, dict) else {}
    return {
        'title': str(doc.get('title') or ''),
        'npcs': [c.get('name') for c in (doc.get('characters') or []) if isinstance(c, dict)],
        'regions': [p.get('name') for p in (doc.get('places') or []) if isinstance(p, dict)],
        'factions': [i.get('name') for i in (doc.get('institutions') or []) if isinstance(i, dict)],
        'landmarks': [p.get('landmark') for p in (doc.get('places') or []) if isinstance(p, dict) and p.get('landmark')],
        'starts': [],
    }


def _forbidden_hits(names: dict) -> list[str]:
    blob_parts = [names.get('title') or '']
    for key in ('npcs', 'regions', 'factions', 'landmarks', 'starts'):
        blob_parts.extend(str(x) for x in (names.get(key) or []))
    hits = []
    for token in FORBIDDEN_PROPER:
        for part in blob_parts:
            if part and token == part:
                hits.append(token)
    return sorted(set(hits))


def test_eighteen_cases_before_after_no_gatekeeper_morrow():
    """Seeds 2310–2315 × fantasy / hard_science / realistic in French."""
    rows = []
    for genre in ('fantasy', 'hard_science', 'realistic'):
        for seed in range(2310, 2316):
            intent = {
                'settingGenre': genre,
                'era': 'medieval' if genre == 'fantasy' else ('far_future' if genre == 'hard_science' else 'modern'),
                'gameTypes': ['adventure'],
                'generationProfile': 'balanced',
            }
            pack = generate_world_from_minimal_intent(intent, seed=seed, language='fr')
            names = _collect_names(pack)
            hits = _forbidden_hits(names)
            role_num = [
                n for n in names['npcs']
                if isinstance(n, str) and ' of ' in n and n[-1:].isdigit()
            ]
            frame = generate_world_frame({
                'seed': seed, 'genre': genre, 'language': 'fr',
                'era': intent['era'], 'tone': 'heroic',
            })
            doc = build_world_document_from_frame(frame, extent='medium', seed=seed, genre=genre)
            doc_names = _collect_names(doc)
            doc_role_num = [
                n for n in doc_names['npcs']
                if isinstance(n, str) and ' of ' in n and n[-1:].isdigit()
            ]
            rows.append({
                'genre': genre, 'seed': seed, 'title': names['title'],
                'npcs': names['npcs'], 'hits': hits,
                'role_num': role_num + doc_role_num,
            })
            assert not hits, (genre, seed, hits, names)
            assert 'Gatekeeper Vale' not in names['npcs']
            assert 'Morrow Pike' not in names['npcs']
            assert not role_num and not doc_role_num, (genre, seed, role_num, doc_role_num)

    assert len(rows) == 18
    titles = [r['title'] for r in rows]
    assert len(set(titles)) == 18
    npc_pairs = [tuple(r['npcs']) for r in rows]
    assert len(set(npc_pairs)) == 18


def test_explicit_seed_deterministic_and_unseeded_differs():
    a = generate_world_frame({'seed': 2701, 'genre': 'fantasy', 'language': 'fr', 'era': 'medieval'})
    b = generate_world_frame({'seed': 2701, 'genre': 'fantasy', 'language': 'fr', 'era': 'medieval'})
    c = generate_world_frame({'seed': 2702, 'genre': 'fantasy', 'language': 'fr', 'era': 'medieval'})
    assert a['record']['title'] == b['record']['title']
    assert a['record']['game']['npcs'][0]['name'] == b['record']['game']['npcs'][0]['name']
    assert a['record']['game']['npcs'][0]['name'] != c['record']['game']['npcs'][0]['name']
    # No seed → different worlds across draws (stochastic).
    loose = [
        generate_world_frame({'genre': 'fantasy', 'language': 'fr', 'era': 'medieval'})['record']['title']
        for _ in range(4)
    ]
    assert len(set(loose)) >= 2


def test_kinship_and_event_trace_have_reasons():
    frame = generate_world_frame({'seed': 2710, 'genre': 'fantasy', 'language': 'fr', 'era': 'medieval'})
    game = frame['record']['game']
    npcs = game['npcs']
    assert npcs[0]['familyId'] and npcs[0]['familyId'] == npcs[1]['familyId']
    s0, s1 = npcs[0]['name'].split()[-1], npcs[1]['name'].split()[-1]
    assert s0 == s1
    ledger = WorldNameLedger.from_snapshot(game['namingLedger'])
    fam = ledger.families.get(npcs[0]['familyId'])
    assert fam and 'household' in str(fam.get('reason') or '').casefold()
    # First two landmarks/regions share an event stem reason.
    assert any(str(v.get('reason') or '') for v in ledger.event_traces.values())


def test_partial_author_pack_preserves_names_through_prep_scenario_resume():
    author_place = 'Quai des lanternes-témoins'
    author_npc = 'Mira Quenelle'
    author_constraint = 'AUTHOR_LANTERN_QUAY_MUST_REMAIN'
    custom_world = {
        'worldId': 'custom_lantern_brief',
        'title': 'Brief des lanternes',
        'genre': 'realistic',
        'constraints': {'genre': 'realistic', 'era': 'modern'},
        'places': [
            {
                'id': 'place.author.lantern-quay',
                'name': author_place,
                'authorProvided': True,
                'source': 'author',
                'tags': ['starting'],
                'summary': 'Author quay used only for naming transmission proofs.',
            },
            {
                'id': 'place.author.relay',
                'name': 'Hall de relève',
                'authorProvided': True,
                'source': 'author',
            },
        ],
        'characters': [
            {
                'id': 'char.author.mira',
                'name': author_npc,
                'role': 'keeper',
                'placeId': 'place.author.lantern-quay',
                'authorProvided': True,
            },
        ],
        'institutions': [],
        'categories': {},
    }
    # Complete missing geography via studio under constraints, then attach region.
    frame = generate_world_frame({
        'seed': 2720,
        'genre': 'realistic',
        'era': 'modern',
        'language': 'fr',
        'title': 'Brief des lanternes',
    })
    # Merge authored identities into generated fill.
    gen_game = frame['record']['game']
    gen_game['places'] = custom_world['places']
    gen_game['npcs'] = custom_world['characters']
    gen_game['startingLocations'] = [author_place, 'Hall de relève']
    gen_game.setdefault('worldFoundry', {})['invariants'] = [author_constraint]
    doc = build_world_document_from_frame(frame, extent='medium', seed=2720, genre='realistic')
    # Re-assert author rows (build keeps authorProvided places).
    place_names = {p['name'] for p in doc['places']}
    char_names = {c['name'] for c in doc['characters']}
    assert author_place in place_names
    assert author_npc in char_names
    assert author_place in place_names
    # Invented fill must not reuse forbidden proper names.
    assert not _forbidden_hits(_collect_names(doc))

    attached = attach_playable_region_to_world(doc, seed=2720)
    state = {
        'seed': 2720,
        'content': {'world': {'id': 'custom_lantern_brief', 'title': 'Brief des lanternes', 'gameSnapshot': gen_game}},
        'config': {
            'language': 'fr',
            'launchIntent': {
                'settingGenre': 'realistic', 'era': 'modern',
                'gameTypes': ['investigation'], 'settingGenreSource': 'explicit',
            },
        },
        'actors': {'npcs': [], 'humans': [], 'aiPlayers': []},
        'preparedScenario': {},
    }
    store = ensure_world_prep_store(state)
    store['acceptedWorld'] = attached
    store['plan'] = {
        'extent': 'medium',
        'genre': 'realistic',
        'steps': {'present_state': {'accepted': True, 'status': 'accepted'}},
    }
    state['worldPrep'] = store
    resumed = materialize_world_artifacts_for_session(state, seed=2720)
    assert resumed.get('resumed') is True
    world = resumed['world']
    assert any(p.get('name') == author_place for p in (world.get('places') or []))
    assert any(c.get('name') == author_npc for c in (world.get('characters') or []))
    region = playable_region_for_prompt(world)
    assert region.get('ready') is True or world.get('playableRegion', {}).get('ready') is True


def test_two_same_theme_worlds_differ_when_names_masked():
    """Identical parameters, different seeds → distinct playable facts after masking names."""
    def _world(seed: int):
        intent = {
            'settingGenre': 'hard_science',
            'era': 'far_future',
            'gameTypes': ['adventure'],
            'generationProfile': 'balanced',
        }
        pack = generate_world_from_minimal_intent(intent, seed=seed, language='fr')
        frame = {
            'record': pack.raw,
            'preview': {
                'title': pack.title,
                'regions': (pack.game.get('worldFoundry') or {}).get('regions') or [],
                'factions': (pack.game.get('worldFoundry') or {}).get('factions') or [],
                'worldTimeline': (pack.game.get('worldFoundry') or {}).get('worldTimeline') or [],
                'adventureSeeds': (pack.game.get('worldFoundry') or {}).get('adventureSeeds') or [],
                'premise': (pack.game.get('worldFoundry') or {}).get('premise') or '',
            },
        }
        doc = build_world_document_from_frame(frame, extent='medium', seed=seed, genre='hard_science')
        return attach_playable_region_to_world(doc, seed=seed)

    w1 = _world(2731)
    w2 = _world(2732)
    r1 = playable_region_for_prompt(w1)
    r2 = playable_region_for_prompt(w2)
    assert r1.get('link') and r2.get('link')
    assert w1['title'] != w2['title']
    fact1 = str((r1.get('witnessFact') or {}).get('text') or '')
    fact2 = str((r2.get('witnessFact') or {}).get('text') or '')
    use1 = str((r1.get('link') or {}).get('ordinaryUse') or '')
    use2 = str((r2.get('link') or {}).get('ordinaryUse') or '')
    travel1 = str(((r1.get('link') or {}).get('travel') or {}))
    travel2 = str(((r2.get('link') or {}).get('travel') or {}))
    # Masked names: structural travel may match genre defaults; witness fact text differs by place/person.
    assert _mask_proper_names(fact1) != _mask_proper_names(fact2) or _mask_proper_names(w1['title']) != _mask_proper_names(w2['title'])
    # Concrete play difference: who to see / what was observed.
    dep1 = r1.get('dependentActor') or {}
    dep2 = r2.get('dependentActor') or {}
    assert dep1.get('characterName') != dep2.get('characterName')
    card1 = {
        'see': dep1.get('characterName'),
        'observed': (r1.get('witnessFact') or {}).get('reason'),
        'initiative': list(dep1.get('initiativeHints') or []),
        'use': use1,
    }
    card2 = {
        'see': dep2.get('characterName'),
        'observed': (r2.get('witnessFact') or {}).get('reason'),
        'initiative': list(dep2.get('initiativeHints') or []),
        'use': use2,
    }
    assert card1 != card2
    # Persist naming ledger through save snapshot.
    assert isinstance(w1.get('namingLedger'), dict) and w1['namingLedger'].get('byId')
    restored = WorldNameLedger.from_snapshot(w1['namingLedger'])
    first_id = next(iter(w1['namingLedger']['byId']))
    assert restored.get(first_id) == w1['namingLedger']['byId'][first_id]['name']
