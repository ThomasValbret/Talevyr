"""Lot24 — table world choice survives pack → acceptedWorld → scenario planner (free / simulated)."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

_TMP = tempfile.mkdtemp(prefix='talevyr-lot24-world-choice-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo.launch_game_generation import normalize_launch_intent
from branch_demo.world_prep_contract import (
    accepted_world_document,
    simulate_llm_scenario_plan_response,
)


DISTINCTIVE_PLACE_NAME = 'Quay of Glass Lanterns'
DISTINCTIVE_PLACE_ID = 'place.author.quay-of-glass-lanterns'
AUTHOR_CONSTRAINT = 'Author law: tide clocks never skip a chime without a recorded cause.'


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _caps(created: dict) -> dict:
    return {'X-Table-Capability': created['operatorCapability']['token']}


def _bootstrap(client: TestClient, *, seed: int, **extra):
    """Bootstrap with free local_smoke gate, then inject a simulated validated provider."""
    payload = {
        'campaignName': f'Lot24 world choice {seed}',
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
        'joinCode': f'L24{seed % 10000:04d}',
        'asyncPreparationSpeed': 'test',
        'scenarioMode': 'generate',
        'gmMode': 'ai_gm',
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
        'provider': 'sim', 'model': 'sim-lot24', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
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


def _capture_scenario_provider_request(monkeypatch, *, genre: str = 'hard_science', seed: int = 2310):
    """Capture the real scenario_plan user prompt sent through the simulated provider boundary."""
    captured: dict = {'calls': []}

    def wrapper(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        captured['calls'].append({'task_id': task, 'user_prompt': user})
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            captured['scenario_user'] = user
            try:
                captured['scenario_payload'] = json.loads(user)
            except json.JSONDecodeError:
                captured['scenario_payload'] = None
            return {
                'text': json.dumps(simulate_llm_scenario_plan_response(genre=genre, seed=seed, choice_tags=['lot24'])),
                'provider': 'sim',
                'model': 'sim-lot24',
            }
        if task == 'npc_and_cast' or 'refine_npc_and_cast' in user:
            return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot24'}
        if task == 'opening_frame' or 'write_opening_frame' in user:
            state = kwargs.get('state') if isinstance(kwargs.get('state'), dict) else {}
            frame = state.get('campaignFrame') if isinstance(state.get('campaignFrame'), dict) else {}
            place = next((p for p in (frame.get('locations') or []) if p.get('id') == frame.get('sceneLocationId')), {})
            loc_ref = {
                'id': str(frame.get('sceneLocationId') or ''),
                'label': str(place.get('name') or 'Opening'),
            }
            text = (
                f"À {loc_ref['label']}, la routine du quart continue. "
                f"Une invitation discrète ouvre la table sans crise forcée, "
                f"avec assez de détail pour ancrer le lieu accepté."
            )
            return {
                'text': json.dumps({
                    'text': text,
                    'certainty': 'prepared',
                    'locationRef': loc_ref,
                }),
                'provider': 'sim',
                'model': 'sim-lot24',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot24'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot24', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda _state: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _state: False)
    return captured


def test_normalize_launch_intent_preserves_romance_activity():
    intent = normalize_launch_intent({
        'settingGenre': 'realistic',
        'gameTypes': ['romance'],
        'scenarioMode': 'generate',
    })
    assert intent['gameTypes'] == ['romance']
    assert intent['settingGenre'] == 'realistic'


def test_hard_science_seed_2310_survives_prep_save_reload_and_scenario_prompt(monkeypatch):
    captured = _capture_scenario_provider_request(monkeypatch)
    client = TestClient(app)
    created = _bootstrap(
        client,
        seed=2310,
        settingGenre='hard_science',
        era='far_future',
        gameTypes=['investigation'],
    )
    sid = created['sessionId']
    caps = _caps(created)

    # Pack already encodes the table choice before prep.
    pack_frame = (((created['state'].get('content') or {}).get('world') or {}).get('gameSnapshot') or {}).get('frame') or {}
    assert pack_frame.get('techLevel') == 'hard_science'
    assert pack_frame.get('magicLevel') == 'none'
    assert pack_frame.get('era') == 'far_future'

    _force_prep(client, sid, caps)
    state = engine._load_session_state(sid)
    world = accepted_world_document(state)
    assert world
    assert world['constraints']['techLevel'] == 'hard_science'
    assert world['constraints']['magicLevel'] == 'none'
    assert world['constraints']['era'] == 'far_future'
    tech_summary = ((world.get('categories') or {}).get('technologies') or {}).get('summary') or ''
    geo_summary = ((world.get('categories') or {}).get('geography') or {}).get('summary') or ''
    assert 'tech=hard_science' in tech_summary
    assert 'magic=none' in tech_summary
    assert 'iron' not in tech_summary
    assert 'far future' in geo_summary.lower()
    assert 'medieval' not in geo_summary.lower()

    # Save/reload via durable session store (same DB_PATH).
    reloaded = engine._load_session_state(sid)
    world2 = accepted_world_document(reloaded)
    assert world2['worldId'] == world['worldId']
    assert world2['constraints']['era'] == 'far_future'
    assert world2['constraints']['techLevel'] == 'hard_science'
    assert world2['constraints']['magicLevel'] == 'none'

    payload = captured.get('scenario_payload')
    assert isinstance(payload, dict), 'scenario planner request must be captured at the provider boundary'
    w = payload.get('world') or {}
    assert (w.get('constraints') or {}).get('techLevel') == 'hard_science'
    assert (w.get('constraints') or {}).get('magicLevel') == 'none'
    assert (w.get('constraints') or {}).get('era') == 'far_future'
    assert w.get('places'), 'planner must receive identifiable accepted places'
    assert 'far future' in str((w.get('geography') or {}).get('summary') or '').lower()
    assert payload.get('launchIntent', {}).get('era') == 'far_future'


def test_era_change_alters_world_fact_used_by_scenario(monkeypatch):
    captured_far = _capture_scenario_provider_request(monkeypatch)
    client = TestClient(app)
    far = _bootstrap(
        client, seed=2310, settingGenre='hard_science', era='far_future', gameTypes=['investigation'],
        joinCode='L24FAR1', managerCode='MJ2310A',
    )
    _force_prep(client, far['sessionId'], _caps(far))
    far_world = accepted_world_document(engine._load_session_state(far['sessionId']))
    far_payload = captured_far.get('scenario_payload') or {}
    far_geo = str(((far_payload.get('world') or {}).get('geography') or {}).get('summary') or '')
    far_era_fact = str((far_world.get('constraints') or {}).get('era') or '')

    # Fresh capture for industrial era (same seed, only era changes).
    captured_ind = _capture_scenario_provider_request(monkeypatch)
    ind = _bootstrap(
        client, seed=2310, settingGenre='hard_science', era='industrial', gameTypes=['investigation'],
        joinCode='L24IND1', managerCode='MJ2310B',
    )
    _force_prep(client, ind['sessionId'], _caps(ind))
    ind_world = accepted_world_document(engine._load_session_state(ind['sessionId']))
    ind_payload = captured_ind.get('scenario_payload') or {}
    ind_geo = str(((ind_payload.get('world') or {}).get('geography') or {}).get('summary') or '')
    ind_era_fact = str((ind_world.get('constraints') or {}).get('era') or '')

    assert far_era_fact == 'far_future'
    assert ind_era_fact == 'industrial'
    assert far_geo != ind_geo
    assert 'far future' in far_geo.lower()
    assert 'industrial' in ind_geo.lower()
    # Difference must be a world fact the planner actually received, not only a UI label.
    assert (far_payload.get('world') or {}).get('constraints', {}).get('era') == 'far_future'
    assert (ind_payload.get('world') or {}).get('constraints', {}).get('era') == 'industrial'


def test_custom_pack_place_and_author_constraint_reach_scenario_and_resume(monkeypatch):
    captured = _capture_scenario_provider_request(monkeypatch)
    client = TestClient(app)
    custom_world = {
        'id': 'custom_station_glass',
        'title': 'Station Harbor Brief',
        'description': 'Custom station pack for transmission proof.',
        'game': {
            'summary': f'Realistic harbor station. {AUTHOR_CONSTRAINT}',
            'frame': {
                'genre': 'realistic',
                'era': 'modern',
                'techLevel': 'modern',
                'magicLevel': 'none',
                'tone': 'heroic',
                'secrecy': 'open',
                'complexityLevel': 'medium',
            },
            'places': [
                {
                    'id': DISTINCTIVE_PLACE_ID,
                    'name': DISTINCTIVE_PLACE_NAME,
                    'kind': 'location',
                    'summary': 'Author-marked quay used only for identity transmission proofs.',
                    'tags': ['author', 'harbor'],
                },
                {
                    'id': 'place.author.relay-hall',
                    'name': 'Relay Hall',
                    'kind': 'location',
                    'summary': 'Secondary authored room.',
                },
                {
                    'id': 'place.author.customs-arch',
                    'name': 'Customs Arch',
                    'kind': 'location',
                    'summary': 'Inspection gate for incoming crews.',
                },
                {
                    'id': 'place.author.dry-dock',
                    'name': 'Dry Dock Seven',
                    'kind': 'location',
                    'summary': 'Maintenance berth under quiet lamps.',
                },
            ],
            'startingLocations': [DISTINCTIVE_PLACE_NAME, 'Relay Hall'],
            'npcs': [
                {'id': 'char.author.keeper', 'name': 'Quay Keeper', 'role': 'witness', 'summary': 'Watches the lanterns.', 'placeId': DISTINCTIVE_PLACE_ID},
            ],
            'worldFoundry': {
                'premise': f'Realistic harbor station. {AUTHOR_CONSTRAINT}',
                'regions': [
                    {'name': DISTINCTIVE_PLACE_NAME, 'function': 'social hinge', 'pressure': 'debt', 'landmark': 'glass lantern row'},
                    {'name': 'Outer Breakwater', 'function': 'frontier choke-point', 'pressure': 'weather', 'landmark': 'signal mast'},
                    {'name': 'Inland Freight Slope', 'function': 'trade artery', 'pressure': 'scarcity', 'landmark': 'crane line'},
                ],
                'factions': [
                    {'name': 'Harbor Board', 'agenda': 'keep schedules', 'method': 'permits', 'weakness': 'bribes', 'signature': 'tide ledger'},
                    {'name': 'Night Stevedores', 'agenda': 'control night berths', 'method': 'soft blackmail', 'weakness': 'internal schism', 'signature': 'wharf mark'},
                ],
                'invariants': [AUTHOR_CONSTRAINT],
                'pillars': ['Harbor logistics constrain every rendezvous.'],
            },
        },
    }
    created = _bootstrap(
        client,
        seed=2410,
        settingGenre='realistic',
        era='modern',
        gameTypes=['investigation'],
        customWorld=custom_world,
        prepNotes='Brief for the harbor investigation. No lantern quay name here.',
    )
    sid = created['sessionId']
    caps = _caps(created)
    pack_title = ((created['state'].get('content') or {}).get('world') or {}).get('title') or ''
    assert DISTINCTIVE_PLACE_NAME not in pack_title
    assert DISTINCTIVE_PLACE_NAME not in str(created['state'].get('config', {}).get('prepNotes') or '')

    _force_prep(client, sid, caps)
    state = engine._load_session_state(sid)
    world = accepted_world_document(state)
    assert world
    place = next(p for p in world['places'] if p.get('id') == DISTINCTIVE_PLACE_ID)
    assert place['name'] == DISTINCTIVE_PLACE_NAME
    assert AUTHOR_CONSTRAINT in str(world.get('categories', {}).get('geography', {}).get('summary') or '') or AUTHOR_CONSTRAINT in str(
        (world.get('categories') or {}).get('technologies', {}).get('entries') or []
    )

    reloaded = engine._load_session_state(sid)
    world2 = accepted_world_document(reloaded)
    assert any(p.get('id') == DISTINCTIVE_PLACE_ID for p in (world2.get('places') or []))

    payload = captured.get('scenario_payload')
    assert isinstance(payload, dict)
    planner_places = (payload.get('world') or {}).get('places') or []
    match = next((p for p in planner_places if p.get('id') == DISTINCTIVE_PLACE_ID), None)
    assert match is not None, planner_places
    assert match.get('name') == DISTINCTIVE_PLACE_NAME
    # Distinctive name is absent from brief/title but present for the planner via accepted world.
    assert DISTINCTIVE_PLACE_NAME not in str(payload.get('tableBrief') or '')
    assert DISTINCTIVE_PLACE_NAME not in str((payload.get('world') or {}).get('title') or '')


def test_same_world_different_activity_keeps_station_facts_and_romance_intent(monkeypatch):
    client = TestClient(app)
    station = {
        'id': 'custom_shared_station',
        'title': 'Shared Orbital Station',
        'game': {
            'summary': 'Hard science station with sealed decks and life-support law.',
            'frame': {
                'genre': 'hard_science',
                'era': 'far_future',
                'techLevel': 'hard_science',
                'magicLevel': 'none',
                'tone': 'heroic',
                'secrecy': 'open',
                'complexityLevel': 'medium',
            },
            'places': [
                {'id': 'place.station.spin-deck', 'name': 'Spin Deck Market', 'kind': 'location', 'summary': 'Ring market under life support.'},
                {'id': 'place.station.observatory', 'name': 'Quiet Observatory', 'kind': 'location', 'summary': 'Low-g quiet decks.'},
                {'id': 'place.station.hydroponics', 'name': 'Hydroponics Spoke', 'kind': 'location', 'summary': 'Crop rings and water reclaim.'},
                {'id': 'place.station.dock-ring', 'name': 'Dock Ring C', 'kind': 'location', 'summary': 'Arrival locks and cargo cradles.'},
            ],
            'startingLocations': ['Spin Deck Market', 'Quiet Observatory'],
            'worldFoundry': {
                'premise': 'Hard science station with sealed decks and life-support law.',
                'regions': [
                    {'name': 'Spin Deck Market', 'function': 'trade artery', 'pressure': 'scarcity', 'landmark': 'airlock plaza'},
                    {'name': 'Quiet Observatory', 'function': 'political hinge', 'pressure': 'surveillance', 'landmark': 'dome rail'},
                    {'name': 'Hydroponics Spoke', 'function': 'military buffer', 'pressure': 'disease', 'landmark': 'filter banks'},
                ],
                'factions': [
                    {'name': 'Life Support Guild', 'agenda': 'ration air', 'method': 'schedules', 'weakness': 'maintenance debt', 'signature': 'pressure gauges'},
                    {'name': 'Dock Controllers', 'agenda': 'monetize berths', 'method': 'bureaucratic capture', 'weakness': 'overstretched logistics', 'signature': 'manifest stamps'},
                ],
                'invariants': ['Life support pressure is a measurable physical law.'],
            },
        },
    }

    captured_romance = _capture_scenario_provider_request(monkeypatch)
    romance = _bootstrap(
        client, seed=2420, settingGenre='hard_science', era='far_future',
        gameTypes=['romance'], customWorld=station,
        joinCode='L24ROM1', managerCode='MJ2420A',
    )
    assert romance['state']['config']['launchIntent']['gameTypes'] == ['romance']
    _force_prep(client, romance['sessionId'], _caps(romance))
    romance_world = accepted_world_document(engine._load_session_state(romance['sessionId']))
    romance_payload = captured_romance.get('scenario_payload') or {}

    captured_invest = _capture_scenario_provider_request(monkeypatch)
    invest = _bootstrap(
        client, seed=2420, settingGenre='hard_science', era='far_future',
        gameTypes=['investigation'], customWorld=station,
        joinCode='L24INV1', managerCode='MJ2420B',
    )
    _force_prep(client, invest['sessionId'], _caps(invest))
    invest_world = accepted_world_document(engine._load_session_state(invest['sessionId']))
    invest_payload = captured_invest.get('scenario_payload') or {}

    # Romance arrives intact at the scenario planner.
    assert (romance_payload.get('launchIntent') or {}).get('gameTypes') == ['romance']
    assert romance_payload.get('activityTypes') == ['romance']
    assert 'romance' in (romance_payload.get('activityTypes') or [])
    assert 'adventure' not in (romance_payload.get('activityTypes') or [])

    # Established station facts stay stable across activities.
    for key in ('era', 'techLevel', 'magicLevel', 'genre'):
        assert romance_world['constraints'][key] == invest_world['constraints'][key]
    romance_ids = sorted(p['id'] for p in romance_world['places'])
    invest_ids = sorted(p['id'] for p in invest_world['places'])
    assert romance_ids == invest_ids
    assert 'place.station.spin-deck' in romance_ids
    assert ((romance_payload.get('world') or {}).get('constraints') or {}).get('techLevel') == 'hard_science'
    assert ((invest_payload.get('world') or {}).get('constraints') or {}).get('techLevel') == 'hard_science'
