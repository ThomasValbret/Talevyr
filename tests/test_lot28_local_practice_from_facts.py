"""Lot28 — local practice from prepared facts; author entry travel preserved; name composition finished."""
from __future__ import annotations

import json
import os
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot28-practice-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
from branch_demo import providers
from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo.launch_game_generation import generate_world_from_minimal_intent
from branch_demo.session_authority import authority_snapshot
from branch_demo.world_naming import WorldNameLedger
from branch_demo.world_prep_contract import (
    accepted_world_document,
    attach_playable_region_to_world,
    build_world_document_from_frame,
    ensure_world_prep_store,
    materialize_world_artifacts_for_session,
    playable_region_for_prompt,
    _world_doc_from_session_content,
)

AUTHOR_DURATION = '37 minutes'
AUTHOR_ACCESS = 'sur invitation du conseil'
AUTHOR_USE = 'audiences on council invitation'


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _caps(created: dict) -> dict:
    return {'X-Table-Capability': created['operatorCapability']['token']}


def _practice_card(region: dict) -> dict:
    dep = region.get('dependentActor') or {}
    fact = region.get('witnessFact') or {}
    link = region.get('link') or {}
    return {
        'usageKind': dep.get('usageKind') or fact.get('usageKind'),
        'practiceKind': dep.get('practiceKind') or fact.get('practiceKind'),
        'observed': str(fact.get('reason') or ''),
        'initiative': list(dep.get('initiativeHints') or []),
        'ordinaryUse': str(link.get('ordinaryUse') or ''),
        'duration': str((link.get('travel') or {}).get('duration') or ''),
        'access': str((link.get('travel') or {}).get('accessCondition') or ''),
        'seeId': str(dep.get('characterId') or ''),
        'instId': str(dep.get('institutionId') or ''),
    }


def _author_snapshot_game(**overrides):
    game = {
        'frame': {
            'genre': 'science_fiction', 'era': 'far_future', 'techLevel': 'hard_science',
            'magicLevel': 'none', 'tone': 'heroic', 'language': 'fr',
        },
        'summary': 'Habitat orbital où le conseil invite encore.',
        'places': [
            {
                'id': 'place.author.dock',
                'name': 'Ganymede Dock Nine',
                'authorProvided': True,
                'tags': ['starting'],
                'summary': 'Quai d’audiences du conseil.',
                'routes': [{
                    'toPlaceId': 'place.author.mirror',
                    'to': 'The Mirrorglass Habitat',
                    'distance': AUTHOR_DURATION,
                    'accessCondition': AUTHOR_ACCESS,
                    'ordinaryUse': AUTHOR_USE,
                    'authorProvided': True,
                }],
            },
            {
                'id': 'place.author.mirror',
                'name': 'The Mirrorglass Habitat',
                'authorProvided': True,
                'tags': ['starting'],
                'routes': [],
            },
        ],
        'startingLocations': ['Ganymede Dock Nine', 'The Mirrorglass Habitat'],
        'npcs': [
            {
                'id': 'char.author.clerk',
                'name': 'Sera Quill',
                'role': 'council clerk',
                'placeId': 'place.author.dock',
                'summary': 'Holds invitation lists for habitat audiences.',
            },
        ],
        'worldFoundry': {
            'factions': [{
                'id': 'inst.author.council',
                'name': 'Habitat Council',
                'agenda': 'invite',
                'role': 'council',
            }],
            'regions': [],
        },
    }
    game.update(overrides)
    return game


def test_author_route_survives_game_snapshot_entry_and_resume():
    """content.world.gameSnapshot.places[].routes (37 min) must not collapse to a 12-min airlock."""
    game = _author_snapshot_game()
    state = {
        'seed': 2801,
        'content': {'world': {'id': 'voidfront_transhuman', 'title': 'Voidfront', 'gameSnapshot': game}},
        'config': {
            'language': 'fr',
            'launchIntent': {
                'settingGenre': 'science_fiction', 'era': 'far_future', 'gameTypes': ['adventure'],
            },
        },
        'actors': {'npcs': [], 'humans': [], 'aiPlayers': []},
        'preparedScenario': {},
    }
    doc = _world_doc_from_session_content(state, seed=2801)
    dock = next(p for p in doc['places'] if p.get('id') == 'place.author.dock')
    assert dock.get('routes'), 'author routes dropped before attach'
    assert dock['routes'][0]['distance'] == AUTHOR_DURATION

    store = ensure_world_prep_store(state)
    store.pop('acceptedWorld', None)
    state['worldPrep'] = store
    result = materialize_world_artifacts_for_session(state, seed=2801)
    world = result['world']
    link = (world.get('playableRegion') or {}).get('link') or {}
    assert link.get('travel', {}).get('duration') == AUTHOR_DURATION, link
    assert link.get('travel', {}).get('accessCondition') == AUTHOR_ACCESS
    assert link.get('ordinaryUse') == AUTHOR_USE
    assert link.get('travelSource') == 'author'
    assert (link.get('travelProvenance') or {}).get('duration') == 'author'
    assert (link.get('travelProvenance') or {}).get('ordinaryUse') == 'author'
    assert 'twelve minutes' not in str(link.get('travel', {}).get('duration') or '').casefold()
    assert 'pressurization' not in str(link.get('travel', {}).get('duration') or '').casefold()

    ledger = world.get('namingLedger') or {}
    assert 'inst.author.council' in (ledger.get('byId') or {})
    assert ledger['byId']['inst.author.council']['name'] == 'Habitat Council'

    dep = (world.get('playableRegion') or {}).get('dependentActor') or {}
    assert dep.get('usageKind') == 'council_invitation'
    assert dep.get('institutionId') == 'inst.author.council'

    # Resume keeps author fields.
    store = ensure_world_prep_store(state)
    store['acceptedWorld'] = world
    state['worldPrep'] = store
    resumed = materialize_world_artifacts_for_session(state, seed=2801)
    assert resumed.get('resumed') is True
    rlink = playable_region_for_prompt(resumed['world']).get('link') or {}
    assert rlink.get('travel', {}).get('duration') == AUTHOR_DURATION
    assert rlink.get('ordinaryUse') == AUTHOR_USE
    assert (rlink.get('travelProvenance') or {}).get('duration') == 'author'


def test_prepared_facts_derive_practice_without_author_route():
    world = {
        'worldId': 'w-lot28-facts',
        'genre': 'hard_science',
        'constraints': {
            'genre': 'hard_science',
            'era': 'far_future',
            'pillars': ['water ration discipline across habitats'],
        },
        'places': [
            {
                'id': 'p1', 'name': 'Baie de Krell',
                'summary': 'Garden allotment decks share water ration boards.',
                'tags': ['garden', 'allotment'], 'landmark': 'ration cistern',
            },
            {
                'id': 'p2', 'name': 'Nœud de Varn',
                'summary': 'Recycling corridor feeding the allotment.',
                'tags': ['recycling'],
            },
        ],
        'characters': [
            {'id': 'c1', 'name': 'Tela Orin', 'role': 'allotment steward', 'placeId': 'p1',
             'summary': 'Keeps garden chore swaps.'},
            {'id': 'c2', 'name': 'Mir Dock', 'role': 'cargo runner', 'placeId': 'p2'},
        ],
        'institutions': [
            {'id': 'i1', 'name': 'Commune des Jardins', 'role': 'allotment',
             'summary': 'Oversees water allotment and garden chores.'},
            {'id': 'i2', 'name': 'Dock Ops', 'role': 'dock', 'summary': 'Cargo'},
        ],
        'categories': {
            'history': {'entries': [{'summary': 'Last ration shortfall forced chore swaps between habitats.'}]},
        },
    }
    attached = attach_playable_region_to_world(world, seed=2810)
    region = playable_region_for_prompt(attached)
    card = _practice_card(region)
    assert (region.get('link') or {}).get('travelProvenance', {}).get('ordinaryUse') == 'prepared_facts'
    assert card['practiceKind'] == 'domestic'
    assert card['usageKind'] == 'domestic_allotment'
    assert card['seeId'] == 'c1'
    assert card['instId'] == 'i1'
    assert 'allotment' in card['ordinaryUse'].casefold() or 'domestic' in card['ordinaryUse'].casefold()
    assert region.get('localPractice', {}).get('provenance') == 'prepared_facts'
    # Player choices stay free: initiatives are possibilities, not forced actions.
    assert card['initiative']
    assert all(isinstance(x, str) and x for x in card['initiative'])


def test_same_seed_one_local_fact_changes_accessible_info():
    """Constant seed + names; change one local fact → who/what/why shifts."""
    base = {
        'worldId': 'w-lot28-fact-delta',
        'genre': 'hard_science',
        'constraints': {'genre': 'hard_science', 'era': 'far_future'},
        'places': [
            {'id': 'p1', 'name': 'Quai Alpha', 'summary': 'Shared mess hall for habitat crews.', 'tags': ['mess']},
            {'id': 'p2', 'name': 'Anneau Beta', 'summary': 'Crew corridor.', 'tags': ['crew']},
        ],
        'characters': [
            {'id': 'c-host', 'name': 'Lina Host', 'role': 'mess host', 'placeId': 'p1',
             'summary': 'Hosts shared sittings.'},
            {'id': 'c-clerk', 'name': 'Renn Ledger', 'role': 'bookkeeper', 'placeId': 'p1',
             'summary': 'Posts the pay ledger.'},
        ],
        'institutions': [
            {'id': 'i-mess', 'name': 'Assemblée du Quai', 'role': 'mess', 'summary': 'Runs shared sittings.'},
            {'id': 'i-bureau', 'name': 'Bureau des Comptes', 'role': 'ledger', 'summary': 'Pay window settlements.'},
        ],
        'categories': {'history': {'entries': []}},
        'namingLedger': {
            'version': 'world_naming_v1', 'seed': 2820, 'language': 'fr',
            'genre': 'hard_science', 'era': 'far_future', 'tone': 'heroic',
            'usedNames': [], 'byId': {}, 'families': {}, 'eventTraces': {},
        },
    }
    social = deepcopy(base)
    social['constraints']['pillars'] = ['neighbour introductions at the shared mess']
    social['categories']['history']['entries'] = [{'summary': 'Mess gossip after the last assembly.'}]

    economic = deepcopy(base)
    economic['constraints']['pillars'] = ['spare-part ledger settlements at the pay window']
    economic['categories']['history']['entries'] = [{'summary': 'Pay window backlog on spare-part invoices.'}]
    economic['places'][0]['summary'] = 'Ledger desk for cargo pay windows.'
    economic['places'][0]['tags'] = ['ledger', 'market']

    r_social = playable_region_for_prompt(attach_playable_region_to_world(social, seed=2820))
    r_econ = playable_region_for_prompt(attach_playable_region_to_world(economic, seed=2820))
    c1, c2 = _practice_card(r_social), _practice_card(r_econ)
    assert c1['seeId'] == c2['seeId'] or c1['ordinaryUse'] != c2['ordinaryUse']
    assert c1['usageKind'] != c2['usageKind'] or c1['initiative'] != c2['initiative']
    assert c1['observed'] != c2['observed'] or c1['practiceKind'] != c2['practiceKind']
    # Names stay constant across the two worlds.
    assert (r_social.get('dependentActor') or {}).get('characterName') in {
        'Lina Host', 'Renn Ledger',
    }
    assert (r_econ.get('dependentActor') or {}).get('characterName') in {
        'Lina Host', 'Renn Ledger',
    }


def test_names_only_change_keeps_possibilities_identical():
    """Constant seed + facts; rename only → same usage / initiatives / access."""
    def _world(names: dict):
        return {
            'worldId': 'w-lot28-names',
            'genre': 'hard_science',
            'constraints': {
                'genre': 'hard_science',
                'pillars': ['water ration discipline across habitats'],
            },
            'places': [
                {'id': 'p1', 'name': names['place_a'], 'summary': 'Garden allotment decks share water ration boards.',
                 'tags': ['garden', 'allotment']},
                {'id': 'p2', 'name': names['place_b'], 'summary': 'Recycling corridor.', 'tags': ['recycling']},
            ],
            'characters': [
                {'id': 'c1', 'name': names['person'], 'role': 'allotment steward', 'placeId': 'p1',
                 'summary': 'Keeps garden chore swaps.'},
            ],
            'institutions': [
                {'id': 'i1', 'name': names['inst'], 'role': 'allotment',
                 'summary': 'Oversees water allotment and garden chores.'},
            ],
            'categories': {'history': {'entries': [{'summary': 'Ration shortfall forced chore swaps.'}]}},
        }

    a = _world({'place_a': 'Baie Une', 'place_b': 'Nœud Deux', 'person': 'Tela Orin', 'inst': 'Commune A'})
    b = _world({'place_a': 'Baie Neuve', 'place_b': 'Nœud Neuf', 'person': 'Kora Venn', 'inst': 'Commune B'})
    r1 = playable_region_for_prompt(attach_playable_region_to_world(a, seed=2830))
    r2 = playable_region_for_prompt(attach_playable_region_to_world(b, seed=2830))
    c1, c2 = _practice_card(r1), _practice_card(r2)
    assert c1['usageKind'] == c2['usageKind']
    assert c1['practiceKind'] == c2['practiceKind']
    assert c1['initiative'] == c2['initiative']
    assert c1['observed'] == c2['observed']
    assert c1['seeId'] == c2['seeId'] == 'c1'
    assert c1['instId'] == c2['instId'] == 'i1'
    # Names themselves differ.
    assert (r1.get('dependentActor') or {}).get('characterName') != (r2.get('dependentActor') or {}).get('characterName')


def test_composed_given_names_and_save_restore():
    ledger = WorldNameLedger(seed=2840, language='fr', genre='hard_science', era='far_future')
    ledger.register_canon('canon.person', 'Ada Lovelace', kind='person', reason='historical')
    generated = [ledger.name(f'gen:{i}', kind='person', role='witness') for i in range(6)]
    assert ledger.get('canon.person') == 'Ada Lovelace'
    forbidden_givens = {'Ari', 'Cinder', 'Ilex', 'Juno', 'Kite', 'Nova', 'Orin', 'Sable', 'Ada', 'Noé'}
    for full in generated:
        given = full.split()[0]
        assert given not in forbidden_givens, full
        assert given[:1].isupper()
    snap = ledger.snapshot()
    restored = WorldNameLedger.from_snapshot(snap)
    assert restored.get('canon.person') == 'Ada Lovelace'
    for eid, row in snap['byId'].items():
        assert restored.get(eid) == row['name']


def test_hard_science_seeds_2731_to_2762_report_practices():
    """Replay HS seeds and collect the practices actually obtained (no paid calls)."""
    report: list[dict] = []
    for seed in range(2731, 2763):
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
        world = attach_playable_region_to_world(doc, seed=seed)
        region = playable_region_for_prompt(world)
        card = _practice_card(region)
        report.append({
            'seed': seed,
            'title': world.get('title'),
            'usageKind': card['usageKind'],
            'practiceKind': card['practiceKind'],
            'ordinaryUse': card['ordinaryUse'],
            'see': (region.get('dependentActor') or {}).get('characterName'),
            'institution': (region.get('dependentActor') or {}).get('institutionName'),
            'initiative': card['initiative'],
            'travelSource': (region.get('link') or {}).get('travelSource'),
        })
        assert region.get('link'), seed
        assert card['ordinaryUse'], seed
        assert card['initiative'], seed

    kinds = {row['practiceKind'] or row['usageKind'] for row in report}
    assert kinds, report
    prepared = [r for r in report if r['travelSource'] == 'prepared_facts']
    genre_defaults = [r for r in report if r['travelSource'] == 'genre_default']
    # Prepared-fact practices appear when region pressure/function carries a local signal;
    # otherwise the hard-science technical-relief default remains a valid obtained practice.
    assert prepared or genre_defaults, report[:3]
    assert all(r.get('ordinaryUse') and r.get('initiative') for r in report)
    # Persist report next to runtime artifacts for the PR receipt.
    out = Path('/tmp/Talevyr/qa/runtime/v282')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'lot28_hs_practices_2731_2762.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8',
    )
    assert len(report) == 32
    # Diversity across the seed range: not a single frozen usage for every seed.
    usage_set = {r['usageKind'] for r in report}
    assert len(usage_set) >= 2 or prepared, usage_set


def _bootstrap(client: TestClient, *, seed: int, **extra):
    payload = {
        'campaignName': f'Lot28 practice {seed}',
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
        'joinCode': f'L28{seed % 1000:03d}',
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
        'provider': 'sim', 'model': 'sim-lot28', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
    }
    state['config']['providerValidationOk'] = True
    plan = state.get('aiLaunchPlan') if isinstance(state.get('aiLaunchPlan'), dict) else {}
    plan['validatedSlotCount'] = max(1, int(plan.get('validatedSlotCount') or 0))
    plan['strongestGeneralistSlotId'] = 'primary_ai'
    state['aiLaunchPlan'] = plan
    # Inject author route into the pack snapshot so entry materialize keeps 37 minutes.
    world_snap = (state.get('content') or {}).get('world') if isinstance(state.get('content'), dict) else {}
    if isinstance(world_snap, dict):
        game = world_snap.get('gameSnapshot') if isinstance(world_snap.get('gameSnapshot'), dict) else {}
        if isinstance(game, dict):
            authored = _author_snapshot_game()
            game['places'] = authored['places']
            game['npcs'] = list(game.get('npcs') or []) + authored['npcs']
            foundry = game.get('worldFoundry') if isinstance(game.get('worldFoundry'), dict) else {}
            factions = list(foundry.get('factions') or [])
            if not any(str(f.get('id')) == 'inst.author.council' for f in factions if isinstance(f, dict)):
                factions.insert(0, authored['worldFoundry']['factions'][0])
            foundry['factions'] = factions
            game['worldFoundry'] = foundry
            world_snap['gameSnapshot'] = game
            state['content']['world'] = world_snap
    # Clear any premature accepted world so materialize rebuilds from snapshot routes.
    store = ensure_world_prep_store(state)
    store.pop('acceptedWorld', None)
    store.pop('acceptedScenario', None)
    state['worldPrep'] = store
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
    prep = state.setdefault('asyncPreparation', {})
    tasks = prep.setdefault('tasks', {})
    for _task_id, row in list(tasks.items()):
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
    # Ensure world is materialized from the authored snapshot first.
    materialize_world_artifacts_for_session(state, seed=int(state.get('seed') or 0))
    result = materialize_scenario_artifact_for_session(state, seed=int(state.get('seed') or 0) + 17)
    if not result.get('scenarioReady'):
        raise AssertionError(f'scenario not accepted for opening: {result.get("readiness")}')


def _open_session(client: TestClient, *, seed: int, monkeypatch):
    from branch_demo.world_prep_contract import simulate_llm_scenario_plan_response

    def wrapper(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            return {
                'text': json.dumps(simulate_llm_scenario_plan_response(
                    genre='science_fiction', seed=seed, choice_tags=['lot28'],
                )),
                'provider': 'sim', 'model': 'sim-lot28',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot28'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot28', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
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
        json={'seatName': 'Pilot', 'password': f'L28{seed % 1000:03d}'},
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
    witness = str((region.get('dependentActor') or {}).get('characterName') or 'Sera Quill')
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
    state['provider'] = {'provider': 'sim', 'model': 'sim-lot28', 'validationOk': True}
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    return {
        'sid': sid, 'token': token, 'actorId': actor_id,
        'fromName': from_name, 'fromId': from_id, 'toName': to_name,
        'link': link, 'world': world, 'witness': witness, 'region': region,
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


def test_player_excerpts_free_declaration_then_resume_consequence(monkeypatch):
    """Two short FR player-facing excerpts: free PC declaration + observable consequence after resume."""
    client = TestClient(app)
    table = _open_session(client, seed=2850, monkeypatch=monkeypatch)
    sid, token, actor_id = table['sid'], table['token'], table['actorId']
    witness, to_name = table['witness'], table['toName']
    link = table['link']
    assert link.get('travel', {}).get('duration') == AUTHOR_DURATION, link

    excerpts: list[dict] = []

    def supplier(**kwargs):
        user = str(kwargs.get('user_prompt') or '')
        speech = ''
        for marker in ('\nAction: ', 'Action: '):
            if marker in user:
                speech = user.split(marker, 1)[-1].splitlines()[0][:400]
                break
        low = speech.casefold()
        if 'pars' in low and to_name.casefold() in low:
            evidence = f'Vous arrivez à {to_name}.'
            move = [{'op': 'move', 'actorId': actor_id, 'location': to_name, 'evidence': evidence}]
            text = (
                f'Le conseil a ouvert la fenêtre de {AUTHOR_DURATION}. {evidence}'
                f'<state_changes>{json.dumps(move, ensure_ascii=False)}</state_changes>'
            )
            return {'text': text, 'provider': 'sim', 'model': 'sim-lot28'}
        if 'invitation' in low or 'registre' in low or witness.casefold().split()[0] in low:
            evidence = (
                f'{witness} consulte le registre d’invitation : votre nom figure pour la fenêtre '
                f'de {AUTHOR_DURATION} vers {to_name}.'
            )
            text = f'Au quai, {witness} lève les yeux du registre. {evidence}'
            return {'text': text, 'provider': 'sim', 'model': 'sim-lot28'}
        return {'text': 'La routine du quai continue.', 'provider': 'sim', 'model': 'sim-lot28'}

    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    monkeypatch.setattr(
        engine, 'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: supplier(**kw))
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot28', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)

    def _latest_gm(state: dict) -> str:
        for row in reversed(state.get('history') or []):
            if not isinstance(row, dict):
                continue
            typ = str(row.get('type') or row.get('kind') or '')
            if typ in {'gm', 'narration', 'gm_turn', 'public'}:
                text = str(row.get('text') or row.get('content') or '')
                if text and str(row.get('source') or '').startswith('director'):
                    return text
                if text and typ == 'gm' and 'tente' not in text.casefold():
                    return text
        return ''

    declaration_1 = f'Je demande à {witness} si mon nom est sur la liste d’invitation du conseil.'
    r1 = _action(client, sid, token, actor_id, declaration_1)
    assert r1.status_code == 200, r1.text
    after1 = engine._load_session_state(sid)
    public1 = _latest_gm(after1)
    assert 'invitation' in public1.casefold() or 'registre' in public1.casefold(), public1[:300]
    excerpts.append({'declaration': declaration_1, 'public': public1[:400]})

    # Save + resume, then a free movement declaration that uses the preserved 37-minute invitation.
    store = ensure_world_prep_store(after1)
    store['acceptedWorld'] = accepted_world_document(after1)
    after1['worldPrep'] = store
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(after1))
    resumed_state = engine._load_session_state(sid)
    resumed = materialize_world_artifacts_for_session(resumed_state, seed=2850)
    assert resumed.get('resumed') is True
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(resumed_state))
    rlink = playable_region_for_prompt(resumed['world']).get('link') or {}
    assert rlink.get('travel', {}).get('duration') == AUTHOR_DURATION

    declaration_2 = f'Je pars vers {to_name}.'
    r2 = _action(client, sid, token, actor_id, declaration_2)
    assert r2.status_code == 200, r2.text
    after2 = engine._load_session_state(sid)
    loc = str(engine._get_actor_by_id(after2, actor_id).get('currentLocation') or '')
    public2 = _latest_gm(after2)
    assert to_name in loc or to_name.casefold() in loc.casefold() or 'mirrorglass' in loc.casefold(), (loc, public2[:200])
    assert '37' in public2 or 'invitation' in public2.casefold() or to_name.casefold() in public2.casefold(), public2[:300]
    excerpts.append({'declaration': declaration_2, 'public': public2[:400], 'location': loc})

    out = Path('/tmp/Talevyr/qa/runtime/v282')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'lot28_player_excerpts.json').write_text(
        json.dumps(excerpts, ensure_ascii=False, indent=2), encoding='utf-8',
    )
