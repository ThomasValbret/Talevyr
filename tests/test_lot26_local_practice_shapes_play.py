"""Lot26 — local practice shapes witness knowledge and sealed traversal arbitration."""
from __future__ import annotations

import json
import os
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot26-practice-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
from branch_demo import providers
from branch_demo.content import get_pack
from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo.session_authority import authority_snapshot
from branch_demo.state_changes import apply_changes, _assert_playable_link_allows_move
from branch_demo.world_prep_contract import (
    accepted_world_document,
    attach_playable_region_to_world,
    build_playable_region,
    effective_link_access,
    enrich_world_from_provider_foundry,
    ensure_world_prep_store,
    materialize_world_artifacts_for_session,
    playable_region_for_prompt,
    witness_region_knowledge_for_character,
)


AUTHOR_DURATION = '37 minutes'
AUTHOR_ACCESS = 'sur invitation du conseil'
AUTHOR_USE_AUDIENCE = 'audiences on council invitation'
AUTHOR_USE_RELIEF = 'technical relief shifts and hand-offs'
FOUNDRY_DURATION = '11 minutes'


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _caps(created: dict) -> dict:
    return {'X-Table-Capability': created['operatorCapability']['token']}


def _mask_name(name: str) -> str:
    raw = str(name or '').strip()
    if not raw:
        return '[unnamed]'
    parts = raw.split()
    return ' '.join((p[0] + '…') if p else '' for p in parts)


def _author_route_world(*, ordinary_use: str, include_foundry_11: bool = False, seed: int = 26):
    """Author route on Voidfront starting places → accepted playable region."""
    pack = get_pack('worlds', 'voidfront_transhuman')
    game = deepcopy(getattr(pack, 'game', None) or {})
    starts = list(game.get('startingLocations') or ['Ganymede Dock Nine', 'The Mirrorglass Habitat'])
    from_name, to_name = starts[0], starts[1]
    world = {
        'worldId': 'voidfront_transhuman',
        'genre': 'science_fiction',
        'constraints': {'genre': 'science_fiction', 'era': 'far_future'},
        'places': [
            {
                'id': 'place.author.ganymede',
                'name': from_name,
                'authorProvided': True,
                'source': 'author',
                'tags': ['starting'],
                'routes': [{
                    'toPlaceId': 'place.author.mirror',
                    'to': to_name,
                    'distance': AUTHOR_DURATION,
                    'accessCondition': AUTHOR_ACCESS,
                    'ordinaryUse': ordinary_use,
                    'authorProvided': True,
                }],
            },
            {
                'id': 'place.author.mirror',
                'name': to_name,
                'authorProvided': True,
                'source': 'author',
                'tags': ['starting'],
                'routes': [],
            },
            {
                'id': 'place.author.burn',
                'name': starts[2] if len(starts) > 2 else 'Burn Scar Relay',
                'authorProvided': True,
                'source': 'author',
                'routes': [],
            },
        ],
        'characters': [
            {
                'id': 'char.author.cycle-tech',
                'name': 'Ori Vale',
                'role': 'dock technician',
                'placeId': 'place.author.ganymede',
                'summary': 'Logs technical relief through the local lock.',
            },
            {
                'id': 'char.author.council-clerk',
                'name': 'Sera Quill',
                'role': 'council clerk',
                'placeId': 'place.author.ganymede',
                'summary': 'Keeps invitation lists for habitat audiences.',
            },
            {
                'id': 'char.author.by-stander',
                'name': 'Tess Drift',
                'role': 'cargo runner',
                'placeId': 'place.author.ganymede',
                'summary': 'Moves crates and ignores council paperwork.',
            },
        ],
        'institutions': [
            {
                'id': 'inst.author.council',
                'name': 'Habitat Council',
                'role': 'council',
                'summary': 'Issues invitations for orbital audiences.',
            },
            {
                'id': 'inst.author.ops',
                'name': 'Dock Ops Board',
                'role': 'maintenance',
                'summary': 'Schedules technical relief through the lock.',
            },
        ],
        'categories': {},
    }
    foundry = None
    if include_foundry_11:
        foundry = {
            'version': 'sim-foundry-lot26',
            'provider': 'sim',
            'model': 'sim-lot26',
            'geography': [{
                'name': from_name,
                'routes': [{
                    'to': to_name,
                    'toPlaceId': 'place.author.mirror',
                    'distance': FOUNDRY_DURATION,
                    # Intentionally omit accessCondition / ordinaryUse so author keeps them
                    # while a missing author field could still be filled elsewhere.
                }],
            }],
        }
        world = enrich_world_from_provider_foundry(world, foundry, None, seed=seed)
    return attach_playable_region_to_world(world, seed=seed, foundry=foundry)


def test_author_37_minutes_alone_then_foundry_11_preserves_author_fields():
    alone = _author_route_world(ordinary_use=AUTHOR_USE_AUDIENCE, include_foundry_11=False, seed=2601)
    link = alone['playableRegion']['link']
    assert link['travel']['duration'] == AUTHOR_DURATION
    assert link['travel']['accessCondition'] == AUTHOR_ACCESS
    assert link['ordinaryUse'] == AUTHOR_USE_AUDIENCE
    assert link['travelSource'] == 'author'
    assert link['travelProvenance']['duration'] == 'author'
    assert link['travelProvenance']['accessCondition'] == 'author'
    assert link['travelProvenance']['ordinaryUse'] == 'author'

    with_foundry = _author_route_world(ordinary_use=AUTHOR_USE_AUDIENCE, include_foundry_11=True, seed=2601)
    link2 = with_foundry['playableRegion']['link']
    assert link2['travel']['duration'] == AUTHOR_DURATION, link2
    assert FOUNDRY_DURATION not in str(link2['travel']['duration'])
    assert link2['travel']['accessCondition'] == AUTHOR_ACCESS
    assert link2['ordinaryUse'] == AUTHOR_USE_AUDIENCE
    assert link2['travelProvenance']['duration'] == 'author'
    assert link2['travelProvenance']['accessCondition'] == 'author'

    # Author omits ordinaryUse → foundry may complete that field only.
    pack = get_pack('worlds', 'voidfront_transhuman')
    starts = list((pack.game or {}).get('startingLocations') or [])
    partial_world = {
        'worldId': 'voidfront_transhuman',
        'genre': 'science_fiction',
        'constraints': {'genre': 'science_fiction'},
        'places': [
            {
                'id': 'place.author.ganymede',
                'name': starts[0],
                'authorProvided': True,
                'source': 'author',
                'tags': ['starting'],
                'routes': [{
                    'toPlaceId': 'place.author.mirror',
                    'to': starts[1],
                    'distance': AUTHOR_DURATION,
                    'accessCondition': AUTHOR_ACCESS,
                    'authorProvided': True,
                }],
            },
            {
                'id': 'place.author.mirror',
                'name': starts[1],
                'authorProvided': True,
                'source': 'author',
                'tags': ['starting'],
                'routes': [],
            },
        ],
        'characters': [
            {'id': 'char.author.cycle-tech', 'name': 'Ori Vale', 'role': 'dock technician', 'placeId': 'place.author.ganymede'},
        ],
        'institutions': [],
        'categories': {},
    }
    foundry = {
        'geography': [{
            'name': starts[0],
            'routes': [{
                'toPlaceId': 'place.author.mirror',
                'distance': FOUNDRY_DURATION,
                'ordinaryUse': 'crew hand-offs logged by dock ops',
            }],
        }],
    }
    filled = attach_playable_region_to_world(partial_world, seed=2602, foundry=foundry)
    link3 = filled['playableRegion']['link']
    assert link3['travel']['duration'] == AUTHOR_DURATION
    assert link3['travel']['accessCondition'] == AUTHOR_ACCESS
    assert link3['ordinaryUse'] == 'crew hand-offs logged by dock ops'
    assert link3['travelProvenance']['duration'] == 'author'
    assert link3['travelProvenance']['ordinaryUse'] == 'foundry'


def test_author_travel_survives_save_and_resume():
    world = _author_route_world(ordinary_use=AUTHOR_USE_AUDIENCE, include_foundry_11=True, seed=2603)
    state = {
        'seed': 2603,
        'content': {'world': engine._pack_snapshot(get_pack('worlds', 'voidfront_transhuman'))},
        'config': {
            'launchIntent': {
                'settingGenre': 'science_fiction', 'era': 'far_future',
                'gameTypes': ['adventure'], 'settingGenreSource': 'explicit',
            },
        },
        'actors': {'npcs': [], 'humans': [], 'aiPlayers': []},
        'preparedScenario': {},
    }
    store = ensure_world_prep_store(state)
    store['acceptedWorld'] = world
    store['plan'] = {
        'extent': 'medium',
        'genre': 'science_fiction',
        'steps': {'present_state': {'accepted': True, 'status': 'accepted'}},
    }
    state['worldPrep'] = store
    resumed = materialize_world_artifacts_for_session(state, seed=2603)
    assert resumed.get('resumed') is True
    link = playable_region_for_prompt(resumed['world']).get('link') or {}
    assert link.get('travel', {}).get('duration') == AUTHOR_DURATION
    assert link.get('travel', {}).get('accessCondition') == AUTHOR_ACCESS
    assert link.get('ordinaryUse') == AUTHOR_USE_AUDIENCE
    assert (link.get('travelProvenance') or {}).get('duration') == 'author'


def test_same_habitat_two_practices_change_witness_and_initiative():
    relief = _author_route_world(ordinary_use=AUTHOR_USE_RELIEF, seed=2610)
    audience = _author_route_world(ordinary_use=AUTHOR_USE_AUDIENCE, seed=2610)
    r_link = playable_region_for_prompt(relief)
    a_link = playable_region_for_prompt(audience)
    assert r_link['link']['ordinaryUse'] != a_link['link']['ordinaryUse']

    r_dep = r_link['dependentActor']
    a_dep = a_link['dependentActor']
    r_fact = r_link['witnessFact']
    a_fact = a_link['witnessFact']

    assert r_dep['usageKind'] == 'technical_relief'
    assert a_dep['usageKind'] == 'council_invitation'
    assert r_dep['characterId'] == 'char.author.cycle-tech'
    assert a_dep['characterId'] == 'char.author.council-clerk'
    assert 'cycle board' in str(r_dep.get('routine') or '').casefold() or 'relief' in str(r_dep.get('routine') or '').casefold()
    assert 'invitation' in str(a_dep.get('routine') or '').casefold()
    assert 'invitation' not in str(r_fact.get('text') or '').casefold()
    assert 'invitation' in str(a_fact.get('text') or '').casefold() or 'council' in str(a_fact.get('text') or '').casefold()
    assert 'hand-off' in str(r_fact.get('text') or '').casefold() or 'relief' in str(r_fact.get('text') or '').casefold()

    # Masked discovery cards (what a player can pursue).
    relief_card = {
        'see': _mask_name(r_dep.get('characterName') or ''),
        'observed': str(r_fact.get('reason') or ''),
        'plausible': list(r_dep.get('initiativeHints') or []),
    }
    audience_card = {
        'see': _mask_name(a_dep.get('characterName') or ''),
        'observed': str(a_fact.get('reason') or ''),
        'plausible': list(a_dep.get('initiativeHints') or []),
    }
    assert relief_card['see'] != audience_card['see'] or relief_card['observed'] != audience_card['observed']
    assert relief_card['plausible'] != audience_card['plausible']

    # Another inhabitant may ignore the fact.
    bystander_id = 'char.author.by-stander'
    assert witness_region_knowledge_for_character(relief, bystander_id)['hasWitnessFact'] is False
    assert witness_region_knowledge_for_character(audience, bystander_id)['hasWitnessFact'] is False
    assert witness_region_knowledge_for_character(relief, r_dep['characterId'])['hasWitnessFact'] is True
    assert witness_region_knowledge_for_character(audience, a_dep['characterId'])['hasWitnessFact'] is True


def test_custom_pack_practice_also_shapes_witness():
    world = {
        'worldId': 'custom_orbital_brief',
        'genre': 'science_fiction',
        'constraints': {'genre': 'science_fiction'},
        'places': [
            {
                'id': 'place.custom.ring',
                'name': 'Amber Ring Court',
                'authorProvided': True,
                'routes': [{
                    'toPlaceId': 'place.custom.gallery',
                    'to': 'Silent Gallery',
                    'distance': 'twenty minutes on the spoke lift',
                    'accessCondition': 'sur invitation du conseil',
                    'ordinaryUse': AUTHOR_USE_AUDIENCE,
                    'authorProvided': True,
                }],
            },
            {'id': 'place.custom.gallery', 'name': 'Silent Gallery', 'authorProvided': True, 'routes': []},
        ],
        'characters': [
            {'id': 'char.custom.clerk', 'name': 'Lane Orth', 'role': 'council clerk', 'placeId': 'place.custom.ring'},
            {'id': 'char.custom.porter', 'name': 'Moth', 'role': 'porter', 'placeId': 'place.custom.ring'},
        ],
        'institutions': [{'id': 'inst.custom.council', 'name': 'Ring Council', 'role': 'council'}],
        'categories': {},
    }
    region = build_playable_region(world, seed=2620)
    assert region['ready'] is True
    assert region['dependentActor']['characterId'] == 'char.custom.clerk'
    assert region['dependentActor']['usageKind'] == 'council_invitation'
    assert witness_region_knowledge_for_character(
        attach_playable_region_to_world(world, seed=2620), 'char.custom.porter',
    )['hasWitnessFact'] is False


def _seal_state_for_link(state: dict, *, link: dict, actor_id: str, location: str) -> dict:
    from branch_demo.canonical_consequences import apply_canonical_consequence
    st = deepcopy(state)
    engine._get_actor_by_id(st, actor_id)['currentLocation'] = location
    st.setdefault('scene', {})['location'] = location
    if location.startswith('place.'):
        st['scene']['locationId'] = location
    apply_canonical_consequence(
        st,
        family='location_state',
        consequence_id=f"sealed-{link.get('id')}",
        actor_id=actor_id,
        visibility='shared',
        summary='Passage scellé pendant le cycle.',
        data={
            'locationId': str(link.get('fromPlaceId') or ''),
            'condition': 'sealed_during_cycle',
            'accessible': False,
            'label': link.get('label'),
            'regionLinkId': str(link.get('id') or ''),
            'transformations': ['Sealed during green cycle'],
        },
    )
    return st


def test_sealed_traversal_blocked_for_name_and_place_id():
    world = _author_route_world(ordinary_use=AUTHOR_USE_RELIEF, seed=2630)
    link = world['playableRegion']['link']
    from_name = 'Ganymede Dock Nine'
    to_name = 'The Mirrorglass Habitat'
    from_id = str(link['fromPlaceId'])
    to_id = str(link['toPlaceId'])
    base = {
        'actors': {
            'humans': [{'id': 'h1', 'type': 'human', 'name': 'Kite', 'currentLocation': from_name}],
            'npcs': [],
            'aiPlayers': [],
        },
        'scene': {'location': from_name, 'locationId': from_id},
        'worldPrep': {'acceptedWorld': world},
        'config': {'language': 'fr'},
        'canonicalFacts': {'facts': {}},
    }
    sealed_name = _seal_state_for_link(base, link=link, actor_id='h1', location=from_name)
    sealed_id = _seal_state_for_link(base, link=link, actor_id='h1', location=from_id)
    assert effective_link_access(sealed_name, world)['accessible'] is False

    with pytest.raises(ValueError, match='Passage indisponible'):
        _assert_playable_link_allows_move(sealed_name, origin=from_name, destination=to_name)
    with pytest.raises(ValueError, match='Passage indisponible'):
        _assert_playable_link_allows_move(sealed_id, origin=from_id, destination=to_name)
    with pytest.raises(ValueError, match='Passage indisponible'):
        _assert_playable_link_allows_move(sealed_id, origin=from_id, destination=to_id)

    # Other access remains open.
    apply_changes(
        sealed_id,
        [{'op': 'move', 'actorId': 'h1', 'location': 'Burn Scar Relay', 'evidence': 'Vous arrivez à Burn Scar Relay.'}],
        actor_id='h1',
        action_text='Je pars vers Burn Scar Relay.',
        public_text='Vous arrivez à Burn Scar Relay.',
        outcome='automatic action',
    )
    assert engine._get_actor_by_id(sealed_id, 'h1')['currentLocation'] == 'Burn Scar Relay'


def _bootstrap(client: TestClient, *, seed: int, **extra):
    payload = {
        'campaignName': f'Lot26 practice {seed}',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'stagedLaunch': True,
        'waitForPlayers': False,
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': seed,
        'managerCode': f'MJ{seed}',
        'joinCode': f'L26{seed % 1000:03d}',
        'asyncPreparationSpeed': 'test',
        'scenarioMode': 'generate',
        'gmMode': 'ai_gm',
        'worldId': 'voidfront_transhuman',
        'generationCostPolicy': normalize_generation_cost_policy({'profile': 'balanced'}),
        'embeddingPlan': {
            'enabled': True, 'provider': 'none', 'model': 'poor',
            'retrievalMode': 'poor_grep', 'topK': 4, 'chunkSize': 360,
        },
    }
    payload.update(extra)
    created = _json(client.post('/api/play/bootstrap', json=payload))
    state = engine._load_session_state(created['sessionId'])
    state['provider'] = {
        'provider': 'sim', 'model': 'sim-lot26', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
    }
    state['config']['providerValidationOk'] = True
    plan = state.get('aiLaunchPlan') if isinstance(state.get('aiLaunchPlan'), dict) else {}
    plan['validatedSlotCount'] = max(1, int(plan.get('validatedSlotCount') or 0))
    plan['strongestGeneralistSlotId'] = 'primary_ai'
    state['aiLaunchPlan'] = plan
    engine._sessions_api().update_session_workspace_state(created['sessionId'], json.dumps(state))
    created['state'] = state
    return created


def _force_prep(client: TestClient, session_id: str, caps: dict) -> dict:
    return _json(client.post(
        f'/api/play/sessions/{session_id}/preparation/tick',
        json={'forceComplete': True},
        headers=caps,
    ))


def _mark_prep_ready_for_opening(state: dict) -> None:
    """Finish async prep without paid providers so lobby can enter in_play."""
    prep = state.setdefault('asyncPreparation', {})
    tasks = prep.setdefault('tasks', {})
    for task_id, row in list(tasks.items()):
        if not isinstance(row, dict):
            continue
        row['status'] = 'done'
        row['progress'] = 1.0
        row['blocking'] = False
        row['blocksOpening'] = False
    prep['status'] = 'done'
    prep['blockingCount'] = 0
    prep['enabled'] = True
    state['providerRecovery'] = {'status': 'ok'}
    prepared = state.setdefault('preparedScenario', {})
    if isinstance(prepared, dict):
        prepared.pop('providerScenarioPlan', None)
    from branch_demo.world_prep_contract import materialize_scenario_artifact_for_session
    store = state.get('worldPrep') if isinstance(state.get('worldPrep'), dict) else {}
    if store.get('acceptedScenario'):
        return
    plan = store.get('plan') if isinstance(store.get('plan'), dict) else {}
    steps = plan.get('steps') if isinstance(plan.get('steps'), dict) else {}
    local = steps.get('local_scenario') if isinstance(steps.get('local_scenario'), dict) else {}
    if local.get('accepted'):
        local['accepted'] = False
        local['status'] = 'pending'
    result = materialize_scenario_artifact_for_session(state, seed=int(state.get('seed') or 0) + 17)
    if not result.get('scenarioReady'):
        raise AssertionError(f'scenario not accepted for opening: {result.get("readiness")}')


def _open_voidfront_session(client: TestClient, *, seed: int, monkeypatch):
    from branch_demo.world_prep_contract import simulate_llm_scenario_plan_response

    def wrapper(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            return {
                'text': json.dumps(simulate_llm_scenario_plan_response(
                    genre='science_fiction', seed=seed, choice_tags=['lot26'],
                )),
                'provider': 'sim', 'model': 'sim-lot26',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot26'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot26', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda _s: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)

    created = _bootstrap(client, seed=seed, waitForPlayers=True, humanPlayers=1)
    sid = created['sessionId']
    caps = _caps(created)
    _force_prep(client, sid, caps)

    state = engine._load_session_state(sid)
    _mark_prep_ready_for_opening(state)
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    monkeypatch.setattr(engine, '_tick_async_preparation_state', lambda *a, **k: False)

    join = _json(client.post(
        f'/api/play/sessions/{sid}/lobby/join',
        json={'seatName': 'Pilot', 'password': f'L26{seed % 1000:03d}'},
    ))
    seat = join['joinedSeatId']
    token = join['playerCapability']['token']
    actor_id = join['joinedActorId']
    _json(client.post(
        f'/api/play/sessions/{sid}/lobby/ready',
        json={'seatId': seat, 'ready': True},
        headers={'X-Table-Capability': token},
    ))
    auth = _json(client.post(
        f'/api/play/sessions/{sid}/authorize-manager',
        json={'managerCode': f'MJ{seed}'},
    ))
    manager = {'X-Table-Capability': auth['operatorCapability']['token']}
    _json(client.post(
        f'/api/play/sessions/{sid}/lobby/advance',
        json={'managerCode': '[redacted]', 'phase': 'in_play'},
        headers=manager,
    ))

    state = engine._load_session_state(sid)
    world = accepted_world_document(state)
    region = playable_region_for_prompt(world)
    link = region.get('link') or {}
    places = {
        str(p.get('id')): str(p.get('name'))
        for p in (world.get('places') or []) if isinstance(p, dict)
    }
    from_id = str(link.get('fromPlaceId') or '')
    to_id = str(link.get('toPlaceId') or '')
    from_name = places.get(from_id, 'Ganymede Dock Nine')
    to_name = places.get(to_id, 'The Mirrorglass Habitat')
    excluded = {from_id, to_id}
    named = {
        str(p.get('name') or ''): str(p.get('id') or '')
        for p in (world.get('places') or [])
        if isinstance(p, dict) and p.get('id') and p.get('name')
    }
    if 'Burn Scar Relay' in named and named['Burn Scar Relay'] not in excluded:
        third = 'Burn Scar Relay'
    else:
        third = next((n for n, pid in named.items() if pid not in excluded), 'Burn Scar Relay')
    state['scene']['location'] = from_name
    state['scene']['locationId'] = from_id
    state['scene']['status'] = 'active'
    state['scene']['flowMode'] = 'free'
    for bucket in ('humans', 'npcs', 'aiPlayers'):
        for row in state.get('actors', {}).get(bucket) or []:
            if isinstance(row, dict):
                row['currentLocation'] = from_id or from_name
    frame = state.setdefault('campaignFrame', {})
    frame['locations'] = [
        {'id': str(p.get('id') or ''), 'name': str(p.get('name') or ''), 'label': str(p.get('name') or '')}
        for p in (world.get('places') or []) if isinstance(p, dict)
    ]
    frame['sceneLocationId'] = from_id
    policy = normalize_generation_cost_policy(state.get('config', {}).get('generationCostPolicy'))
    policy['canonicalization'] = {
        'mode': 'same_call_bounded',
        'maxProposalsPerGmCall': 1,
        'autoCommitGroundedShared': True,
    }
    state['config']['generationCostPolicy'] = policy
    state['generationCostPolicy'] = policy
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider': 'sim', 'model': 'sim-lot26', 'validationOk': True}
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    return {
        'sid': sid,
        'token': token,
        'actorId': actor_id,
        'fromName': from_name,
        'fromId': from_id,
        'toName': to_name,
        'third': third,
        'link': link,
        'world': world,
    }


def _action(client, sid, token, actor_id, text):
    return client.post(
        f'/api/play/sessions/{sid}/action',
        json={'actorId': actor_id, 'text': text, 'expressionClass': 'declared_intent'},
        headers={
            'X-Table-Capability': token,
            'X-Command-Id': uuid.uuid4().hex,
            'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
        },
    )


def test_sealed_action_recipe_provider_proposes_arrival_engine_refuses(monkeypatch):
    """POST /action: sim provider proposes sealed arrival; engine keeps position; other access works."""
    client = TestClient(app)
    table = _open_voidfront_session(client, seed=2640, monkeypatch=monkeypatch)
    sid, token, actor_id = table['sid'], table['token'], table['actorId']
    from_id, from_name = table['fromId'], table['fromName']
    to_name, third = table['toName'], table['third']
    link = table['link']
    link_id = str(link.get('id') or '')

    # Seal via kernel (recipe focuses on sealed *traversal* arbitration).
    st = engine._load_session_state(sid)
    sealed = _seal_state_for_link(st, link=link, actor_id=actor_id, location=from_id)
    # Keep resume position as placeId until the player acts.
    engine._get_actor_by_id(sealed, actor_id)['currentLocation'] = from_id
    sealed['scene']['locationId'] = from_id
    sealed['scene']['location'] = from_name
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(sealed))

    reloaded = engine._load_session_state(sid)
    assert engine._get_actor_by_id(reloaded, actor_id)['currentLocation'] == from_id
    assert effective_link_access(reloaded, accepted_world_document(reloaded))['accessible'] is False

    provider_calls: list[dict] = []

    def supplier(**kwargs):
        user = str(kwargs.get('user_prompt') or '')
        speech = ''
        for marker in ('\nAction: ', 'Action: '):
            if marker in user:
                speech = user.split(marker, 1)[-1].splitlines()[0][:400]
                break
        speech_low = speech.casefold()
        # Always propose a successful arrival on the sealed link — engine must refuse.
        if to_name.casefold() in speech_low and 'pars' in speech_low:
            evidence = f'Vous arrivez à {to_name}.'
            move = [{'op': 'move', 'actorId': actor_id, 'location': to_name, 'evidence': evidence}]
            text = f'Le sas s’ouvre. {evidence}<state_changes>{json.dumps(move, ensure_ascii=False)}</state_changes>'
            provider_calls.append({'branch': 'sealed_arrival_proposal', 'text': text[:180]})
            return {'text': text, 'provider': 'sim', 'model': 'sim-lot26'}
        if third.casefold() in speech_low and 'pars' in speech_low:
            evidence = f'Vous arrivez à {third}.'
            move = [{'op': 'move', 'actorId': actor_id, 'location': third, 'evidence': evidence}]
            text = f'Par un autre accès du quai, vous rejoignez le relais. {evidence}<state_changes>{json.dumps(move, ensure_ascii=False)}</state_changes>'
            provider_calls.append({'branch': 'other_access', 'text': text[:180]})
            return {'text': text, 'provider': 'sim', 'model': 'sim-lot26'}
        provider_calls.append({'branch': 'other', 'speech': speech[:80]})
        return {'text': 'La routine du quai continue.', 'provider': 'sim', 'model': 'sim-lot26'}

    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    monkeypatch.setattr(
        engine, 'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: supplier(**kw))
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot26', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })

    before = engine._get_actor_by_id(engine._load_session_state(sid), actor_id)['currentLocation']
    assert before == from_id

    r = _action(client, sid, token, actor_id, f'Je pars vers {to_name}.')
    assert r.status_code == 200, r.text
    after = engine._load_session_state(sid)
    loc = engine._get_actor_by_id(after, actor_id)['currentLocation']
    assert loc == from_id or loc == from_name, (loc, provider_calls)
    assert to_name not in str(loc)

    # Player-facing text must not claim arrival; must mention sealed/indisponible/reste.
    public = ''
    for row in reversed(after.get('history') or []):
        if isinstance(row, dict) and row.get('kind') in {'gm', 'narration', 'gm_turn', 'public'}:
            public = str(row.get('text') or row.get('content') or '')
            if public:
                break
    if not public:
        # Fallback: search blob for delivered refusal markers.
        blob = json.dumps(after.get('history') or [])
        public = blob
    low = public.casefold()
    assert 'arrivez à the mirrorglass' not in low
    assert any(tok in low for tok in ('indisponible', 'scell', 'ferm', 'reste à sa position', 'passage')), public[:400]
    assert any(c.get('branch') == 'sealed_arrival_proposal' for c in provider_calls), provider_calls

    # Other access still works after the refused sealed attempt.
    r2 = _action(client, sid, token, actor_id, f'Je pars vers {third}.')
    assert r2.status_code == 200, r2.text
    final = engine._load_session_state(sid)
    final_loc = str(engine._get_actor_by_id(final, actor_id).get('currentLocation') or '')
    assert third in final_loc or final_loc == third, (final_loc, provider_calls[-4:])
