"""Integration gate for PR #41 — sealed historical worlds must not rematerialize silently."""
from __future__ import annotations

import json
from copy import deepcopy

from branch_demo.world_campaign_layers import (
    campaign_continuity_document,
    ensure_campaign_continuity,
    reusable_world_document,
    seal_reusable_world,
    world_content_fingerprint,
)
from branch_demo.world_prep_contract import (
    attach_playable_region_to_world,
    build_world_document_from_frame,
    ensure_world_prep_store,
    materialize_world_artifacts_for_session,
)
from branch_demo.world_studio import generate_world_frame


SEED = 2821


def _historical_world():
    frame = generate_world_frame({
        'seed': SEED, 'genre': 'fantasy', 'era': 'medieval', 'language': 'fr',
        'tone': 'grim', 'complexityLevel': 'medium',
    })
    world = build_world_document_from_frame(frame, extent='medium', seed=SEED, genre='fantasy')
    world = attach_playable_region_to_world(world, seed=SEED, language='fr')
    inhabited = world.setdefault('inhabitedRegion', {})
    inhabited['algorithmVersion'] = 'inhabited_region_v1'
    inhabited['ready'] = True
    world.setdefault('milieuFacts', {})['historicalMarker'] = 'historical-preserved'
    return world


def test_legacy_sealed_world_resumes_without_rebuild():
    world = _historical_world()
    state = {'seed': SEED, 'config': {'campaignMode': 'campaign', 'campaignName': 'Seal A'}}
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Seal A', seed=SEED)

    store = ensure_world_prep_store(state)
    steps = store.setdefault('plan', {}).setdefault('steps', {})
    # Legacy seal shape: reusableWorld present, present_state not accepted.
    steps['present_state'] = {'status': 'pending', 'accepted': False}
    state['worldPrep'] = store

    fp0 = world_content_fingerprint(reusable_world_document(state))
    cont = campaign_continuity_document(state) or {}
    cont.setdefault('populationOverlays', {})['testIsolation'] = {'campaign': 'A'}
    state['campaignContinuity'] = cont

    out = materialize_world_artifacts_for_session(state, seed=SEED)
    assert out.get('resumed') is True
    rw = reusable_world_document(state)
    assert world_content_fingerprint(rw) == fp0
    assert ((rw or {}).get('inhabitedRegion') or {}).get('algorithmVersion') == 'inhabited_region_v1'
    assert ((rw or {}).get('milieuFacts') or {}).get('historicalMarker') == 'historical-preserved'
    assert (
        ((ensure_world_prep_store(state).get('plan') or {}).get('steps') or {})
        .get('present_state', {})
        .get('accepted')
    ) is True

    # Second call stays on the same seal.
    out2 = materialize_world_artifacts_for_session(state, seed=SEED)
    assert out2.get('resumed') is True
    assert world_content_fingerprint(reusable_world_document(state)) == fp0

    # Campaign B does not inherit A's overlays.
    state_b = {'seed': SEED, 'config': {'campaignMode': 'campaign', 'campaignName': 'Seal B'}}
    seal_reusable_world(state_b, deepcopy(world))
    ensure_campaign_continuity(state_b, mode='campaign', campaign_name='Seal B', seed=SEED)
    ov_b = ((campaign_continuity_document(state_b) or {}).get('populationOverlays') or {})
    assert 'testIsolation' not in ov_b


def test_named_addressee_rebinds_practice_shift_to_decider():
    from branch_demo.inhabited_region import apply_player_population_act, ordinary_practices_from_state

    world = _historical_world()
    # Prefer a hard-science inhabited world with water practices when available via seed 3610 path.
    frame = generate_world_frame({
        'seed': 3610, 'genre': 'hard_science', 'era': 'far_future', 'language': 'fr',
        'tone': 'heroic', 'complexityLevel': 'medium',
    })
    world = build_world_document_from_frame(frame, extent='medium', seed=3610, genre='hard_science')
    world = attach_playable_region_to_world(world, seed=3610, language='fr')
    state = {
        'seed': 3610, 'turn': 1, 'config': {'language': 'fr', 'campaignMode': 'campaign'},
        'scene': {'locationId': '', 'location': '', 'status': 'active'},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Addr', seed=3610)
    practices = ordinary_practices_from_state(state, world)
    water = next(
        p for p in practices
        if 'eau' in (p.get('whatMatters') or '').casefold()
        or 'jardin' in (p.get('whatMatters') or '').casefold()
    )
    decider = next(m for m in (water.get('canModify') or []) if m.get('authority') == 'can_decide')
    place_id = water.get('placeId')
    state['scene']['locationId'] = place_id
    state['scene']['location'] = water.get('placeName') or 'Lieu'

    # Bind a non-decider first via seek-like thread.
    state['populationConversations'] = {
        'p1': {
            'characterId': 'char.non-decider.local',
            'characterName': 'Passant Local',
            'occupation': 'témoin',
        }
    }
    text = (
        f"Je m’adresse à {decider['characterName']} et je demande que "
        f"{water['label']} passe en liste ouverte pour tout le lieu."
    )
    packet = apply_player_population_act(state, text=text, actor_id='p1', command_id='addr-01')
    assert packet is not None
    assert packet.get('kind') == 'practice_shift'
    assert packet.get('outcome') == 'practice_changed', packet
    assert packet.get('characterId') == decider['characterId']
