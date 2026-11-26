"""Lot29 — inhabited region before scenario; character studio culture/seed; no related gatekeeper/broker pair."""
from __future__ import annotations

import json
import os
import re
import tempfile
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot29-inhabited-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.characters import generate_characters
from branch_demo.content import get_pack
from branch_demo.inhabited_region import (
    build_inhabited_region,
    encounter_candidates_for_arrival,
    merge_inhabited_into_world,
)
from branch_demo.launch_game_generation import generate_world_from_minimal_intent
from branch_demo.world_naming import WorldNameLedger
from branch_demo.world_prep_contract import (
    attach_playable_region_to_world,
    build_world_document_from_frame,
    ensure_world_prep_store,
    materialize_world_artifacts_for_session,
    playable_region_for_prompt,
)
from branch_demo.world_studio import generate_world_frame


def _mask_names(text: str) -> str:
    return re.sub(
        r'\b([A-ZÉÈÊÀÂÙÛÔÎÇ][\w’\'\-]+(?:\s+[A-ZÉÈÊÀÂÙÛÔÎÇ][\w’\'\-]+)*)\b',
        'NAME',
        str(text or ''),
    )


def _hs_pack(seed: int, language: str = 'fr'):
    intent = {
        'settingGenre': 'hard_science',
        'era': 'far_future',
        'gameTypes': ['adventure'],
        'generationProfile': 'balanced',
    }
    return generate_world_from_minimal_intent(intent, seed=seed, language=language)


def _world_doc(seed: int, language: str = 'fr'):
    pack = _hs_pack(seed, language=language)
    foundry = pack.game.get('worldFoundry') or {}
    frame = {
        'record': pack.raw,
        'preview': {
            'title': pack.title,
            'regions': foundry.get('regions') or [],
            'factions': foundry.get('factions') or [],
            'worldTimeline': foundry.get('worldTimeline') or [],
            'adventureSeeds': foundry.get('adventureSeeds') or [],
            'premise': foundry.get('premise') or '',
        },
    }
    # Ensure frame language reaches the document.
    if isinstance(pack.game.get('frame'), dict):
        pack.game['frame']['language'] = language
    doc = build_world_document_from_frame(frame, extent='medium', seed=seed, genre='hard_science')
    return attach_playable_region_to_world(doc, seed=seed, language=language), pack


def test_reproduce_studio_defect_2731_2732_three_npcs_without_seed_then_fix():
    """Before: seed=None → Random(0) → same three names across worlds. After: successive draws differ."""
    ruleset = get_pack('rulesets', 'graphwrite_adventure')
    pack_a = _hs_pack(2731, language='fr')
    pack_b = _hs_pack(2732, language='fr')

    # Explicit seed still deterministic per world identity.
    seeded_a = generate_characters(world_pack=pack_a, ruleset_pack=ruleset, count=3, role_type='npc', seed=2731, language='fr')
    seeded_a2 = generate_characters(world_pack=pack_a, ruleset_pack=ruleset, count=3, role_type='npc', seed=2731, language='fr')
    assert [c['name'] for c in seeded_a] == [c['name'] for c in seeded_a2]

    seeded_b = generate_characters(world_pack=pack_b, ruleset_pack=ruleset, count=3, role_type='npc', seed=2732, language='fr')
    assert [c['name'] for c in seeded_a] != [c['name'] for c in seeded_b]

    # Without character seed: two successive creations populate differently.
    run1 = generate_characters(world_pack=pack_a, ruleset_pack=ruleset, count=3, role_type='npc', seed=None, language='fr')
    run2 = generate_characters(world_pack=pack_a, ruleset_pack=ruleset, count=3, role_type='npc', seed=None, language='fr')
    assert [c['name'] for c in run1] != [c['name'] for c in run2]
    # Same place can hold different people across creations.
    assert len({c['name'] for c in run1 + run2}) >= 4

    # Cross-world without seed must not collapse to the same roster (the 2731/2732 defect).
    cross_a = generate_characters(world_pack=pack_a, ruleset_pack=ruleset, count=3, role_type='npc', seed=None, language='fr')
    cross_b = generate_characters(world_pack=pack_b, ruleset_pack=ruleset, count=3, role_type='npc', seed=None, language='fr')
    # Extremely unlikely to match once draws are independent; assert at least one difference.
    assert [c['name'] for c in cross_a] != [c['name'] for c in cross_b] or cross_a[0].get('worldId') != cross_b[0].get('worldId')

    # Save / resume restores assigned names via ledger.
    ledger = cross_a[0].get('namingLedger')
    assert isinstance(ledger, dict) and ledger.get('byId')
    restored = WorldNameLedger.from_snapshot(ledger)
    first_id = next(iter(ledger['byId']))
    assert restored.get(first_id) == ledger['byId'][first_id]['name']


def test_no_related_gatekeeper_broker_couple():
    frame = generate_world_frame({
        'seed': 2910,
        'genre': 'hard_science',
        'era': 'far_future',
        'language': 'fr',
        'tone': 'heroic',
        'complexityLevel': 'medium',
    })
    game = ((frame.get('record') or {}).get('game') or {})
    npcs = list(game.get('npcs') or [])
    assert len(npcs) >= 2
    roles = {str(n.get('role') or '').casefold() for n in npcs}
    ids = {str(n.get('id') or '') for n in npcs}
    assert 'npc:gatekeeper' not in ids and 'npc:broker' not in ids
    assert 'gatekeeper' not in roles
    # Distinct households / surnames unless milieu explicitly shared — starter locals must differ.
    names = [str(n.get('name') or '') for n in npcs[:2]]
    assert names[0] != names[1]
    surnames = [n.split()[-1] for n in names if n.split()]
    # Related couple was the defect; starters must not share a forced family surname.
    assert surnames[0] != surnames[1]


def test_inhabited_region_from_milieu_space_and_terrestrial():
    space, _ = _world_doc(2920, language='fr')
    inhabited = space.get('inhabitedRegion') or {}
    assert inhabited.get('ready') is True
    milieu = inhabited.get('milieu') or {}
    # hard_science place names (Anneau/Habitat/…) are physical facts — not genre alone.
    phys = str(milieu.get('physicalEnvironment') or milieu.get('kind') or '')
    assert phys in {'space', 'orbital_habitat'}
    assert milieu.get('settlementReason')
    assert milieu.get('livelihood')
    assert milieu.get('exchange')
    assert milieu.get('pastEvent')
    assert milieu.get('version') == 'milieu_sketch_v2' or inhabited.get('milieuAlgorithmVersion')
    if milieu.get('requiresResourceController'):
        assert milieu.get('resourceControl')
    assert len(inhabited.get('inhabitants') or []) >= 4
    assert inhabited.get('households')
    person = (inhabited.get('inhabitants') or [])[0]
    assert person.get('placeName') and person.get('occupation')
    assert person.get('observed') and person.get('personalInterest')
    assert person.get('ties')

    # Terrestrial circuit (fantasy) — genre medieval without orbital cues.
    frame = generate_world_frame({
        'seed': 2921, 'genre': 'fantasy', 'era': 'medieval', 'language': 'fr',
        'tone': 'heroic', 'complexityLevel': 'medium',
    })
    doc = build_world_document_from_frame(frame, extent='medium', seed=2921, genre='fantasy')
    world = attach_playable_region_to_world(doc, seed=2921, language='fr')
    mil = (world.get('inhabitedRegion') or {}).get('milieu') or {}
    phys_t = str(mil.get('physicalEnvironment') or mil.get('kind') or '')
    assert phys_t in {'terrestrial', 'terrestrial_breathable', 'underspecified', 'intimate_cultural'}
    assert phys_t not in {'space', 'orbital_habitat'}
    reason = str(mil.get('settlementReason') or '').casefold()
    assert any(tok in reason for tok in ('gué', 'marché', 'source', 'carrefour', 'établis', 'arrêt', 'abri'))


def test_first_npcs_depend_on_arrival_place():
    world, _ = _world_doc(2930, language='fr')
    inhabited = world.get('inhabitedRegion') or {}
    places = list(inhabited.get('places') or [])
    assert len(places) >= 2
    a = encounter_candidates_for_arrival(world, place_id=places[0]['id'], moment_key='dawn', limit=2)
    b = encounter_candidates_for_arrival(world, place_id=places[1]['id'], moment_key='dawn', limit=2)
    assert a and b
    assert {x.get('characterId') for x in a} != {x.get('characterId') for x in b} or places[0]['id'] == places[1]['id']
    # Moment reorders without inventing a new cast.
    dawn = encounter_candidates_for_arrival(world, place_id=places[0]['id'], moment_key='dawn', limit=3)
    dusk = encounter_candidates_for_arrival(world, place_id=places[0]['id'], moment_key='dusk', limit=3)
    assert {x.get('characterId') for x in dawn} == {x.get('characterId') for x in dusk}


def test_french_player_facing_and_reserved_names():
    world, pack = _world_doc(2940, language='fr')
    inhabited = world.get('inhabitedRegion') or {}
    milieu = inhabited.get('milieu') or {}
    blob = json.dumps(milieu, ensure_ascii=False)
    assert 'settled because' not in blob.casefold()
    assert any(tok in blob.casefold() for tok in ('établis', 'vivent', 'échangent', 'ressource', 'événement'))
    for person in (inhabited.get('inhabitants') or [])[:4]:
        assert person.get('occupation')
        # Occupations should not stay as raw English gatekeeper/broker labels.
        assert str(person.get('occupation')).casefold() not in {'gatekeeper', 'broker'}

    ruleset = get_pack('rulesets', 'graphwrite_adventure')
    first = generate_characters(world_pack=pack, ruleset_pack=ruleset, count=1, role_type='npc', seed=100, language='fr')
    reserved = [first[0]['name']]
    other_pack = _hs_pack(2941, language='fr')
    second = generate_characters(
        world_pack=other_pack, ruleset_pack=ruleset, count=2, role_type='npc', seed=100,
        language='fr', reserved_names=reserved,
    )
    assert first[0]['name'] not in {c['name'] for c in second}


def test_resume_keeps_inhabited_population():
    world, _ = _world_doc(2950, language='fr')
    names = sorted(str(p.get('name') or '') for p in (world.get('inhabitedRegion') or {}).get('inhabitants') or [])
    state = {
        'seed': 2950,
        'content': {'world': {'id': 'gen', 'title': world.get('title'), 'gameSnapshot': {}}},
        'config': {'language': 'fr', 'launchIntent': {'settingGenre': 'hard_science', 'era': 'far_future'}},
        'actors': {'npcs': [], 'humans': [], 'aiPlayers': []},
        'preparedScenario': {},
    }
    store = ensure_world_prep_store(state)
    store['acceptedWorld'] = world
    store['plan'] = {
        'extent': 'medium', 'genre': 'hard_science',
        'steps': {'present_state': {'accepted': True, 'status': 'accepted'}},
    }
    state['worldPrep'] = store
    resumed = materialize_world_artifacts_for_session(state, seed=2950)
    assert resumed.get('resumed') is True
    names2 = sorted(
        str(p.get('name') or '')
        for p in (resumed['world'].get('inhabitedRegion') or {}).get('inhabitants') or []
    )
    assert names == names2 and names


def test_two_same_theme_worlds_masked_excerpts_differ_in_play():
    """Masked names: still tell where people live, why they know each other, what differs for the player."""
    w1, _ = _world_doc(2731, language='fr')
    w2, _ = _world_doc(2732, language='fr')
    i1 = w1.get('inhabitedRegion') or {}
    i2 = w2.get('inhabitedRegion') or {}
    p1 = (i1.get('inhabitants') or [None])[0]
    p2 = (i2.get('inhabitants') or [None])[0]
    assert p1 and p2

    def excerpt(world, person):
        mil = (world.get('inhabitedRegion') or {}).get('milieu') or {}
        ties = person.get('ties') or []
        tie_reason = ties[0].get('reason') if ties else ''
        return {
            'where': _mask_names(str(person.get('placeName') or '')),
            'why_know': _mask_names(str(tie_reason)),
            'observed': _mask_names(str(person.get('observed') or '')),
            'can_do': _mask_names(str(person.get('personalInterest') or '')),
            'livelihood': _mask_names(str(mil.get('livelihood') or '')),
            'control': _mask_names(str(mil.get('resourceControl') or '')),
        }

    e1, e2 = excerpt(w1, p1), excerpt(w2, p2)
    # With names masked, place / livelihood / control / interest still readable as structure.
    assert e1['where'] and e2['where']
    assert e1['why_know'] or e1['observed']
    assert e2['why_know'] or e2['observed']
    # Play difference between the two worlds (not only renamed people).
    structural = {k: e1[k] for k in ('livelihood', 'control', 'can_do', 'observed')}
    structural2 = {k: e2[k] for k in ('livelihood', 'control', 'can_do', 'observed')}
    assert structural != structural2 or e1['where'] != e2['where']

    # Measure repetitions separately: names, roles, relations across the two worlds.
    names1 = [p.get('name') for p in (i1.get('inhabitants') or [])]
    names2 = [p.get('name') for p in (i2.get('inhabitants') or [])]
    roles1 = [p.get('occupation') for p in (i1.get('inhabitants') or [])]
    roles2 = [p.get('occupation') for p in (i2.get('inhabitants') or [])]
    rel1 = [tuple(sorted((t.get('kind'), t.get('reason', '')[:40]) for t in (p.get('ties') or [])[:2])) for p in (i1.get('inhabitants') or [])[:4]]
    rel2 = [tuple(sorted((t.get('kind'), t.get('reason', '')[:40]) for t in (p.get('ties') or [])[:2])) for p in (i2.get('inhabitants') or [])[:4]]
    report = {
        'nameOverlap': sorted(set(names1) & set(names2)),
        'roleOverlap': sorted(set(roles1) & set(roles2)),
        'relationOverlapCount': len(set(map(str, rel1)) & set(map(str, rel2))),
        'excerpt1': e1,
        'excerpt2': e2,
        'playerFacing1': {
            'declaration': f"Je parle à {_mask_names(p1.get('name') or '')} à {_mask_names(p1.get('placeName') or '')}.",
            'consequence': _mask_names(str(p1.get('observed') or '')),
        },
        'playerFacing2': {
            'declaration': f"Je parle à {_mask_names(p2.get('name') or '')} à {_mask_names(p2.get('placeName') or '')}.",
            'consequence': _mask_names(str(p2.get('observed') or '')),
        },
    }
    # Full names of important locals should not collide across independent worlds here.
    assert not report['nameOverlap']
    out = Path('/tmp/Talevyr/qa/runtime/v282')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'lot29_masked_excerpts.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    # Short FR player excerpts (unmasked, as players would read them).
    fr = [
        {
            'world': w1.get('title'),
            'declaration': f"Je demande à {p1.get('name')} ce qu’iel a vu près de {p1.get('placeName')}.",
            'public': f"{p1.get('name')} ({p1.get('occupation')}) à {p1.get('placeName')}: {p1.get('observed')} {p1.get('personalInterest')}",
        },
        {
            'world': w2.get('title'),
            'declaration': f"Je demande à {p2.get('name')} ce qu’iel a vu près de {p2.get('placeName')}.",
            'public': f"{p2.get('name')} ({p2.get('occupation')}) à {p2.get('placeName')}: {p2.get('observed')} {p2.get('personalInterest')}",
        },
    ]
    (out / 'lot29_player_excerpts.json').write_text(json.dumps(fr, ensure_ascii=False, indent=2), encoding='utf-8')
