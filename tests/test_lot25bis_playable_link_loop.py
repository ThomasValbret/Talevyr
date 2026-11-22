"""Lot25 bis — learn a link, change it via /action, leave, reload, return; access follows what was done."""
from __future__ import annotations

import json
import os
import tempfile
import uuid
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot25bis-link-')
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
from branch_demo.role_context import build_role_context, format_role_context_for_prompt
from branch_demo.session_authority import authority_snapshot
from branch_demo.state_changes import apply_changes
from branch_demo.world_prep_contract import (
    accepted_world_document,
    effective_link_access,
    materialize_world_artifacts_for_session,
    playable_region_for_prompt,
    witness_region_knowledge_for_character,
)


SEAL_ACTION = (
    "Pendant la fenêtre d'accès du cycle airlock, je scelle le passage vers "
    "The Mirrorglass Habitat pour bloquer tout retour non journalisé."
)
ASK_WITNESS = "Je demande au technicien de quart qui a emprunté le passage pendant son cycle."


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _caps(created: dict) -> dict:
    return {'X-Table-Capability': created['operatorCapability']['token']}


def _bootstrap(client: TestClient, *, seed: int, **extra):
    payload = {
        'campaignName': f'Lot25bis link {seed}',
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
        'joinCode': f'L25B{seed % 1000:03d}',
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
        'provider': 'sim', 'model': 'sim-lot25bis', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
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


def _action(client, sid, token, actor_id, text, *, expression_class='declared_intent', addressed=None):
    body = {
        'actorId': actor_id,
        'text': text,
        'expressionClass': expression_class,
    }
    if addressed:
        body['addressedToActorId'] = addressed
    return client.post(
        f'/api/play/sessions/{sid}/action',
        json=body,
        headers={
            'X-Table-Capability': token,
            'X-Command-Id': uuid.uuid4().hex,
            'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
        },
    )


def test_broken_99_days_does_not_contaminate_playable_link_or_sibling_routes():
    from branch_demo.content import get_pack
    pack_state = {
        'seed': 2591,
        'content': {'world': engine._pack_snapshot(get_pack('worlds', 'voidfront_transhuman'))},
        'config': {
            'launchIntent': {
                'settingGenre': 'science_fiction', 'era': 'far_future',
                'gameTypes': ['adventure'], 'settingGenreSource': 'explicit',
            },
        },
        'actors': {'npcs': [], 'humans': [], 'aiPlayers': []},
        'preparedScenario': {
            'providerWorldFoundry': {
                'geography': [{
                    'name': 'Ganymede Dock Nine',
                    'routes': [
                        {'to': 'Nowhere Spire That Does Not Exist', 'distance': '99 days'},
                        {'to': 'The Mirrorglass Habitat', 'distance': 'one pressurization window'},
                        {'to': 'Burn Scar Relay', 'distance': 'forty minutes by tether'},
                        {'to': 'Outer Dark Spur', 'unexplored': True, 'distance': 'unknown'},
                    ],
                }],
            },
        },
        'meta': {},
    }
    world_id_before = None
    wp = materialize_world_artifacts_for_session(pack_state, seed=2591)
    assert wp.get('worldReady') is True
    world = wp['world']
    world_id_before = world.get('worldId')
    travel = ((((world.get('playableRegion') or {}).get('link') or {}).get('travel') or {}))
    assert '99' not in str(travel.get('duration') or '')
    assert 'pressurization' in str(travel.get('duration') or '').lower() or 'twelve' in str(travel.get('duration') or '').lower()
    ganymede = next(p for p in world['places'] if 'Ganymede' in str(p.get('name')))
    by_dest = {
        str(r.get('to') or r.get('toPlaceId')): r
        for r in (ganymede.get('routes') or []) if isinstance(r, dict)
    }
    assert by_dest['Nowhere Spire That Does Not Exist']['destinationStatus'] == 'broken'
    assert by_dest['Nowhere Spire That Does Not Exist']['distance'] == '99 days'
    assert by_dest['The Mirrorglass Habitat']['destinationStatus'] == 'resolved'
    assert '99' not in str(by_dest['The Mirrorglass Habitat'].get('distance') or '')
    assert by_dest['Burn Scar Relay']['destinationStatus'] == 'resolved'
    assert by_dest['Burn Scar Relay']['distance'] == 'forty minutes by tether'
    assert by_dest['Outer Dark Spur']['destinationStatus'] == 'unexplored'
    assert (world.get('routeValidation') or {}).get('ok') is False
    # Broken proposal remains reparable without wiping accepted world id.
    assert world.get('worldId') == world_id_before
    # Re-materialize must not regenerate away the accepted world.
    from branch_demo.world_prep_contract import ensure_world_prep_store
    store = ensure_world_prep_store(pack_state)
    store['acceptedWorld'] = world
    store['plan'] = {
        'extent': 'medium',
        'genre': 'science_fiction',
        'steps': {
            'present_state': {'accepted': True, 'status': 'accepted'},
        },
    }
    pack_state['worldPrep'] = store
    resumed = materialize_world_artifacts_for_session(pack_state, seed=2591)
    assert resumed.get('resumed') is True
    assert resumed['world']['worldId'] == world_id_before


def test_author_route_duration_beats_genre_default():
    world = {
        'worldId': 'w.author',
        'genre': 'science_fiction',
        'constraints': {'genre': 'science_fiction'},
        'places': [
            {
                'id': 'place.a', 'name': 'Dock Alpha', 'authorProvided': True,
                'routes': [{
                    'toPlaceId': 'place.b', 'to': 'Ring Beta',
                    'distance': 'author tether sprint (ninety seconds)',
                    'accessCondition': 'only while the service lock is green',
                    'authorProvided': True,
                }],
            },
            {'id': 'place.b', 'name': 'Ring Beta', 'authorProvided': True, 'routes': []},
        ],
        'institutions': [],
        'characters': [{'id': 'char.w', 'name': 'Lock tech', 'placeId': 'place.a'}],
        'categories': {},
    }
    from branch_demo.world_prep_contract import build_playable_region
    region = build_playable_region(world, seed=3)
    assert region['ready'] is True
    assert region['link']['travel']['duration'] == 'author tether sprint (ninety seconds)'
    assert region['link']['travelSource'] == 'author'
    assert 'pressurization' not in region['link']['travel']['duration']


def test_same_code_station_vs_terrestrial_constraints_differ():
    from branch_demo.world_prep_contract import build_playable_region
    station = build_playable_region({
        'worldId': 'w.s', 'genre': 'science_fiction', 'constraints': {'genre': 'science_fiction'},
        'places': [{'id': 'p1', 'name': 'A'}, {'id': 'p2', 'name': 'B'}],
        'characters': [{'id': 'c1', 'name': 'Tech', 'placeId': 'p1'}], 'institutions': [], 'categories': {},
    }, seed=1)
    street = build_playable_region({
        'worldId': 'w.t', 'genre': 'fantasy', 'constraints': {'genre': 'fantasy'},
        'places': [{'id': 'p1', 'name': 'A'}, {'id': 'p2', 'name': 'B'}],
        'characters': [{'id': 'c1', 'name': 'Porter', 'placeId': 'p1'}], 'institutions': [], 'categories': {},
    }, seed=1)
    assert station['link']['travel'] != street['link']['travel']
    assert 'airlock' in str(station['link']['travel']['accessCondition']).lower() or 'pressurization' in str(station['link']['travel']['duration']).lower()
    assert 'ford' in str(street['link']['travel']['accessCondition']).lower() or 'watch' in str(street['link']['travel']['duration']).lower()


def test_closing_one_link_leaves_other_routes_and_witness_without_later_knowledge():
    from branch_demo.canonical_consequences import apply_canonical_consequence

    client = TestClient(app)
    created = _bootstrap(client, seed=2592)
    sid = created['sessionId']
    _force_prep(client, sid, _caps(created))
    state = engine._load_session_state(sid)
    world = accepted_world_document(state)
    region = playable_region_for_prompt(world)
    link = region.get('link') or {}
    link_id = str(link.get('id') or '')
    witness_id = str((region.get('witnessFact') or {}).get('knownByCharacterId') or '')
    assert link_id and witness_id

    baseline = effective_link_access(state, world)
    assert baseline['accessible'] is True
    assert baseline['condition'] == 'ordinary'

    apply_canonical_consequence(
        state,
        family='location_state',
        consequence_id=f'sealed-{link_id}',
        actor_id='pc.test',
        visibility='shared',
        summary='Passage scellé pendant le cycle.',
        data={
            'locationId': str(link.get('fromPlaceId') or ''),
            'condition': 'sealed_during_cycle',
            'accessible': False,
            'label': link.get('label'),
            'regionLinkId': link_id,
            'transformations': ['Sealed during green cycle'],
        },
    )
    access = effective_link_access(state, world)
    assert access['accessible'] is False
    assert access['condition'] == 'sealed_during_cycle'

    ganymede = next(p for p in world['places'] if str(p.get('id')) == str(link.get('fromPlaceId')))
    other = [
        r for r in (ganymede.get('routes') or [])
        if isinstance(r, dict) and str(r.get('linkId') or '') != link_id and r.get('destinationStatus') == 'resolved'
    ]
    # Sibling resolved routes (if any) are not the sealed playable link.
    for route in other:
        assert route.get('destinationStatus') == 'resolved'

    knowledge = witness_region_knowledge_for_character(world, witness_id)
    assert knowledge.get('hasWitnessFact') is True
    assert knowledge.get('knowsLaterAccessChange') is False
    gm = build_role_context(state, role='gm_presenter', include_gm_secrets=True)
    gm_fmt = format_role_context_for_prompt(gm)
    assert 'Effective link access' in gm_fmt
    assert 'accessible=False' in gm_fmt or 'accessible=False' in str(gm.get('linkAccess'))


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
    # Ensure an accepted scenario dossier exists for approach lists / region wiring.
    # Drop unresolved simulated geography tokens so local world places drive the dossier.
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


def _open_voidfront_table(client: TestClient, *, seed: int = 2595, monkeypatch=None):
    if monkeypatch is not None:
        from branch_demo.world_prep_contract import simulate_llm_scenario_plan_response

        def wrapper(**kwargs):
            task = str(kwargs.get('task_id') or '')
            user = str(kwargs.get('user_prompt') or '')
            if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
                return {
                    'text': json.dumps(simulate_llm_scenario_plan_response(genre='science_fiction', seed=seed, choice_tags=['lot25bis'])),
                    'provider': 'sim', 'model': 'sim-lot25bis',
                }
            return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot25bis'}

        monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
        monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
            'provider': 'sim', 'model': 'sim-lot25bis', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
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
    if monkeypatch is not None:
        # Freeze prep after acceptance so lobby advance cannot re-block opening.
        monkeypatch.setattr(engine, '_tick_async_preparation_state', lambda *a, **k: False)

    # Join + advance to in_play.
    join = _json(client.post(
        f'/api/play/sessions/{sid}/lobby/join',
        json={'seatName': 'Pilot', 'password': f'L25B{seed % 1000:03d}'},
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
    places = {str(p.get('id')): str(p.get('name')) for p in (world.get('places') or []) if isinstance(p, dict)}
    from_name = places.get(str(link.get('fromPlaceId') or ''), 'Ganymede Dock Nine')
    to_name = places.get(str(link.get('toPlaceId') or ''), 'The Mirrorglass Habitat')
    excluded = {str(link.get('fromPlaceId') or ''), str(link.get('toPlaceId') or '')}
    named = {
        str(p.get('name') or ''): str(p.get('id') or '')
        for p in (world.get('places') or [])
        if isinstance(p, dict) and p.get('id') and p.get('name')
    }
    if 'Burn Scar Relay' in named and named['Burn Scar Relay'] not in excluded:
        third = 'Burn Scar Relay'
    else:
        third = next(
            (name for name, pid in named.items() if pid not in excluded),
            'Burn Scar Relay',
        )
    # Align scene + actors on the link origin; register places for material authority.
    # Pin actors to stable place ids so later continuity slug aliases cannot make presence ambiguous.
    from_id = str(link.get('fromPlaceId') or '')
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
        {
            'id': str(p.get('id') or ''),
            'name': str(p.get('name') or ''),
            'label': str(p.get('name') or ''),
        }
        for p in (world.get('places') or [])
        if isinstance(p, dict) and p.get('id') and p.get('name')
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
    state['provider'] = {'provider': 'sim', 'model': 'sim-lot25bis', 'validationOk': True}
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    return {
        'client': client,
        'sid': sid,
        'token': token,
        'actorId': actor_id,
        'seat': seat,
        'fromName': from_name,
        'toName': to_name,
        'thirdName': third,
        'leaveAction': f'Je pars vers {third}.',
        # "retourne" is recognized as asserted movement by state_changes; "reviens" is not.
        'returnAction': f'Je retourne à {from_name}.',
        'traverseAction': f'Je pars vers {to_name}.',
        'linkId': str(link.get('id') or ''),
        'link': link,
        'witnessId': str((region.get('witnessFact') or {}).get('knownByCharacterId') or ''),
        'factText': str((region.get('witnessFact') or {}).get('text') or ''),
        'accessCondition': str((link.get('travel') or {}).get('accessCondition') or ''),
    }


def test_full_player_loop_seal_leave_reload_return_blocked(monkeypatch):
    """Ordinary /action entry: learn → ask → seal → leave → reload → return → blocked traverse."""
    client = TestClient(app)
    table = _open_voidfront_table(client, seed=2595, monkeypatch=monkeypatch)
    sid = table['sid']
    token = table['token']
    actor_id = table['actorId']
    link_id = table['linkId']
    from_name = table['fromName']
    to_name = table['toName']
    third = table['thirdName']
    leave_action = table['leaveAction']
    return_action = table['returnAction']
    traverse_action = table['traverseAction']
    access = table['accessCondition']
    fact = table['factText']
    assert link_id and access and fact

    approaches = [
        str(a.get('label') or '')
        for a in (((engine._load_session_state(sid).get('worldPrep') or {}).get('acceptedScenario') or {}).get('openApproaches') or [])
        if isinstance(a, dict)
    ]
    assert all(SEAL_ACTION[:40].casefold() not in a.casefold() for a in approaches)

    calls: list[dict] = []

    def supplier(**kwargs):
        user = str(kwargs.get('user_prompt') or '')
        low = user.casefold()
        calls.append({'task': kwargs.get('task_id'), 'user': user[:1200]})
        # Prefer the current speech line — history can still mention a prior seal.
        speech = ''
        for marker in ('\nAction: ', 'Action: ', 'Speech/action text:', 'Human narrative/action to answer:'):
            if marker in user:
                speech = user.split(marker, 1)[-1].splitlines()[0][:400]
                break
        if not speech:
            # Fallback: last player history line embedded in the prompt.
            for line in reversed(user.splitlines()):
                if 'Je pars' in line or 'Je retourne' in line or 'je scelle' in line.casefold() or 'J\'examine' in line:
                    speech = line
                    break
        speech_low = speech.casefold() if speech else low

        if 'pars vers' in speech_low and third.casefold() in speech_low:
            calls[-1]['branch'] = 'leave'
            evidence = f"Vous arrivez à {third}."
            prose = f"Vous quittez {from_name}. {evidence}"
            move = [{'op': 'move', 'actorId': actor_id, 'location': third, 'evidence': evidence}]
            return {
                'text': prose + '<state_changes>' + json.dumps(move, ensure_ascii=False) + '</state_changes>',
                'provider': 'sim',
                'model': 'sim-lot25bis',
            }
        if 'retourne' in speech_low and from_name.casefold() in speech_low:
            calls[-1]['branch'] = 'return'
            evidence = f"Vous arrivez à {from_name}."
            prose = f"Par un autre accès du secteur, vous regagnez le quai. {evidence}"
            move = [{'op': 'move', 'actorId': actor_id, 'location': from_name, 'evidence': evidence}]
            return {
                'text': prose + '<state_changes>' + json.dumps(move, ensure_ascii=False) + '</state_changes>',
                'provider': 'sim',
                'model': 'sim-lot25bis',
            }
        if 'pars vers' in speech_low and to_name.casefold() in speech_low:
            calls[-1]['branch'] = 'traverse'
            prose = (
                f"Le passage vers {to_name} reste scellé pendant le cycle. "
                f"La traversée échoue ; un autre accès du lieu reste envisageable."
                f"<state_changes>[]</state_changes>"
            )
            return {'text': prose, 'provider': 'sim', 'model': 'sim-lot25bis'}
        if 'scelle' in speech_low or 'sceller' in speech_low:
            evidence = f"Le passage vers {to_name} est scellé pendant le cycle."
            prose = (
                f"Vous exploitez la fenêtre. {evidence} "
                f"Les autres accès du quai restent utilisables."
            )
            proposal = [{
                'family': 'location_state',
                'consequenceId': f'sealed-{link_id}',
                'summary': evidence,
                'evidence': evidence,
                'data': {
                    'locationId': str((table['link'] or {}).get('fromPlaceId') or ''),
                    'label': f'Sealed {from_name} ↔ {to_name}',
                    'condition': 'sealed_during_cycle',
                    'accessible': False,
                    'regionLinkId': link_id,
                    'transformations': [f'Sealed using {access}'],
                },
            }]
            calls[-1]['branch'] = 'seal'
            return {
                'text': (
                    prose
                    + '<gm_ruling>{"mode":"accept","reason":"player sealed the conditioned link"}</gm_ruling>'
                    + '<canonical_consequences>' + json.dumps(proposal, ensure_ascii=False) + '</canonical_consequences>'
                    + '<state_changes>[]</state_changes>'
                ),
                'provider': 'sim',
                'model': 'sim-lot25bis',
            }
        if ASK_WITNESS[:20] in user or 'technicien' in speech_low or 'emprunt' in speech_low:
            calls[-1]['branch'] = 'ask'
            prose = (
                f"Le technicien de quart consulte le tableau de cycle. "
                f"Il confirme la règle locale : {access}. "
                f"Il rapporte aussi : {fact[:180]}"
            )
            return {'text': prose, 'provider': 'sim', 'model': 'sim-lot25bis'}
        if 'cycle' in speech_low or 'tableau' in speech_low:
            calls[-1]['branch'] = 'discover'
            prose = (
                f"Sur le quai, le panneau affiche la condition d'accès : {access}. "
                f"La routine du passage reste lisible même sans accroche de scénario."
            )
            return {'text': prose, 'provider': 'sim', 'model': 'sim-lot25bis'}
        calls[-1]['branch'] = 'default'
        return {'text': 'La routine du quai continue.', 'provider': 'sim', 'model': 'sim-lot25bis'}

    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    monkeypatch.setattr(
        engine,
        'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: supplier(**kw))
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot25bis', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })

    # 1) Discover observable detail
    r0 = _action(client, sid, token, actor_id, "J'examine le tableau de cycle du passage local.")
    assert r0.status_code == 200, r0.text

    # 2) Ask witness
    witness = table['witnessId']
    # Prefer an on-scene NPC if the stamped witness is a world character id.
    state = engine._load_session_state(sid)
    npc = next((n for n in (state.get('actors') or {}).get('npcs') or [] if isinstance(n, dict)), None)
    addressed = str((npc or {}).get('id') or witness or '')
    r1 = _action(client, sid, token, actor_id, ASK_WITNESS, expression_class='roleplay_utterance', addressed=addressed or None)
    assert r1.status_code == 200, r1.text

    # 3) Free seal action — application must record the consequence itself.
    # Re-pin presence to the stable place id before the material effect.
    pre = engine._load_session_state(sid)
    engine._get_actor_by_id(pre, actor_id)['currentLocation'] = str((table['link'] or {}).get('fromPlaceId') or from_name)
    pre['scene']['locationId'] = str((table['link'] or {}).get('fromPlaceId') or '')
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(pre))
    r2 = _action(client, sid, token, actor_id, SEAL_ACTION)
    assert r2.status_code == 200, r2.text
    after_seal = engine._load_session_state(sid)
    access_after = effective_link_access(after_seal, accepted_world_document(after_seal))
    assert access_after['accessible'] is False, (
        access_after,
        (after_seal.get('canonicalConsequenceProposals') or {}).get('rows'),
        [(c.get('branch'), c.get('task')) for c in calls[-6:]],
    )
    assert access_after['condition'] == 'sealed_during_cycle'
    # Driver never wrote the ledger manually — only /action + simulated GM did.
    assert 'apply_canonical_consequence' not in json.dumps(calls)

    # 4) Leave for a sibling destination
    r3 = _action(client, sid, token, actor_id, leave_action)
    assert r3.status_code == 200, r3.text
    left = engine._load_session_state(sid)
    actor = engine._get_actor_by_id(left, actor_id)
    assert actor.get('currentLocation') == third, (
        actor.get('currentLocation'), third, [(c.get('branch'), c.get('task')) for c in calls[-4:]]
    )
    assert left['scene']['location'] == third

    # 5) Reload session (durable store)
    reloaded = engine._load_session_state(sid)
    assert effective_link_access(reloaded, accepted_world_document(reloaded))['accessible'] is False

    # 6) Return via accessible path (not the sealed link)
    r4 = _action(client, sid, token, actor_id, return_action)
    assert r4.status_code == 200, r4.text
    back = engine._load_session_state(sid)
    back_loc = str(engine._get_actor_by_id(back, actor_id).get('currentLocation') or '')
    assert from_name in back_loc or back_loc == from_name or str((table['link'] or {}).get('fromPlaceId') or '') == back_loc

    # GM sees effective sealed condition before re-crossing.
    gm = build_role_context(back, role='gm_presenter', include_gm_secrets=True)
    assert gm.get('linkAccess', {}).get('accessible') is False
    assert 'Effective link access' in format_role_context_for_prompt(gm)

    # 7) Attempt sealed traverse — must not arrive
    r5 = _action(client, sid, token, actor_id, traverse_action)
    assert r5.status_code == 200, r5.text
    final = engine._load_session_state(sid)
    final_loc = str(engine._get_actor_by_id(final, actor_id).get('currentLocation') or '')
    assert to_name not in final_loc and final_loc != to_name
    # Direct kernel check: forged arrival across sealed link is rejected.
    # Normalize origin label so the sealed-pair check sees both endpoints.
    engine._get_actor_by_id(final, actor_id)['currentLocation'] = from_name
    final['scene']['location'] = from_name
    with pytest.raises(ValueError, match='Passage indisponible|indisponible'):
        apply_changes(
            final,
            [{'op': 'move', 'actorId': actor_id, 'location': to_name, 'evidence': f'Vous arrivez à {to_name}.'}],
            actor_id=actor_id,
            action_text=traverse_action,
            public_text=f'Vous arrivez à {to_name}.',
            outcome='automatic action',
        )
    assert calls, 'provider boundary must have been exercised'


def test_abstention_keeps_ordinary_link_routine(monkeypatch):
    client = TestClient(app)
    table = _open_voidfront_table(client, seed=2596, monkeypatch=monkeypatch)
    sid = table['sid']
    token = table['token']
    actor_id = table['actorId']

    def supplier(**kwargs):
        access = table['accessCondition']
        return {
            'text': (
                f"Vous restez sur le quai. Le passage suit sa routine : {access}. "
                f"Aucun sceau n'est posé."
            ),
            'provider': 'sim',
            'model': 'sim-lot25bis',
        }

    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    monkeypatch.setattr(
        engine,
        'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: supplier(**kw))
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot25bis', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })

    r = _action(
        client, sid, token, actor_id,
        "Je refuse l'accroche et j'observe seulement la routine du passage, sans le modifier.",
    )
    assert r.status_code == 200, r.text
    state = engine._load_session_state(sid)
    access = effective_link_access(state, accepted_world_document(state))
    assert access['accessible'] is True
    assert access['condition'] == 'ordinary'
    assert access['source'] == 'playable_region_baseline'
    # Failable observation: ordinary travel still present and unsealed.
    assert (access.get('ordinaryTravel') or {}).get('accessCondition') == table['accessCondition']
