"""Lot25 — playable region: pack-compat frame, link/witness, foundry/validation, GM/NPC wiring, free play proof."""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot25-region-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
from branch_demo.canonical_consequences import apply_canonical_consequence, consequence_summary
from branch_demo.content import get_pack, list_catalog
from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo.launch_game_generation import normalize_launch_intent
from branch_demo.role_context import build_role_context, format_role_context_for_prompt
from branch_demo.world_prep_contract import (
    accepted_world_document,
    enrich_world_from_provider_foundry,
    materialize_world_artifacts_for_session,
    normalize_and_validate_place_routes,
    playable_region_for_prompt,
    simulate_llm_world_foundry_response,
)


WORLD_DIR = Path(__file__).resolve().parents[1] / 'branch_demo_content' / 'worlds'
LIBRARY_WORLD_IDS = sorted(p.stem for p in WORLD_DIR.glob('*.json'))


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _caps(created: dict) -> dict:
    return {'X-Table-Capability': created['operatorCapability']['token']}


def _bootstrap(client: TestClient, *, seed: int, **extra):
    payload = {
        'campaignName': f'Lot25 region {seed}',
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
        'joinCode': f'L25{seed % 10000:04d}',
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
        'provider': 'sim', 'model': 'sim-lot25', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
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


def _mask_proper_names(text: str) -> str:
    """Strip likely proper nouns so contrast rests on mechanics, not labels."""
    return re.sub(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', 'NAME', str(text or ''))


def _capture_scenario_provider_request(monkeypatch):
    from branch_demo.world_prep_contract import simulate_llm_scenario_plan_response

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
                'text': json.dumps(simulate_llm_scenario_plan_response(genre='science_fiction', seed=2501, choice_tags=['lot25'])),
                'provider': 'sim',
                'model': 'sim-lot25',
            }
        if task == 'npc_and_cast' or 'refine_npc_and_cast' in user:
            return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot25'}
        if task == 'opening_frame' or 'write_opening_frame' in user:
            return {
                'text': json.dumps({
                    'text': 'La routine du quart continue sur le relais. Une invitation discrète ouvre la table.',
                    'certainty': 'prepared',
                    'locationRef': {'id': '', 'label': 'Opening'},
                }),
                'provider': 'sim',
                'model': 'sim-lot25',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot25'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot25', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda _state: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _state: False)
    return captured


def test_bare_voidfront_public_bootstrap_uses_pack_compat_not_fantasy_default():
    """Public entry omitting settingGenre/era must not inherit schema fantasy as explicit."""
    client = TestClient(app)
    created = _bootstrap(client, seed=2501, worldId='voidfront_transhuman')
    sid = created['sessionId']
    caps = _caps(created)
    intent = ((created['state'].get('config') or {}).get('launchIntent') or {})
    assert intent.get('settingGenre') == 'science_fiction'
    assert intent.get('settingGenreSource') == 'pack_compat'
    assert intent.get('era') == 'far_future'
    assert intent.get('eraSource') == 'pack_compat'

    _force_prep(client, sid, caps)
    world = accepted_world_document(engine._load_session_state(sid))
    assert world
    assert world['constraints']['genre'] == 'science_fiction'
    assert world['constraints']['techLevel'] == 'posthuman'
    assert world['constraints']['magicLevel'] == 'none'
    region = world.get('playableRegion') or {}
    assert region.get('ready') is True
    travel = ((region.get('link') or {}).get('travel') or {})
    assert 'pressurization' in str(travel.get('duration') or '').lower() or 'airlock' in str(travel.get('accessCondition') or '').lower()
    assert 'ford' not in str(travel).lower()
    assert 'medieval' not in str(((world.get('categories') or {}).get('geography') or {}).get('summary') or '').lower()


def test_hybrid_explicit_fantasy_on_voidfront_preserved():
    client = TestClient(app)
    created = _bootstrap(
        client, seed=2502, worldId='voidfront_transhuman', settingGenre='fantasy',
        managerCode='MJ2502', joinCode='L2502',
    )
    intent = ((created['state'].get('config') or {}).get('launchIntent') or {})
    assert intent.get('settingGenre') == 'fantasy'
    assert intent.get('settingGenreSource') == 'explicit'
    _force_prep(client, created['sessionId'], _caps(created))
    world = accepted_world_document(engine._load_session_state(created['sessionId']))
    travel = ((((world or {}).get('playableRegion') or {}).get('link') or {}).get('travel') or {})
    assert 'ford' in str(travel.get('accessCondition') or '').lower() or 'watch' in str(travel.get('duration') or '').lower()


def test_pack_compat_inference_uses_metadata_not_world_id_table():
    pack = get_pack('worlds', 'voidfront_transhuman')
    intent = normalize_launch_intent(
        {'_explicitFields': ['worldId'], 'worldId': 'voidfront_transhuman', 'settingGenre': 'fantasy'},
        pack=pack,
    )
    assert intent['settingGenreSource'] == 'pack_compat'
    assert intent['settingGenre'] == 'science_fiction'
    # Explicit fantasy still wins when the field is marked set.
    hybrid = normalize_launch_intent(
        {'_explicitFields': ['settingGenre', 'worldId'], 'settingGenre': 'fantasy', 'worldId': 'voidfront_transhuman'},
        pack=pack,
    )
    assert hybrid['settingGenre'] == 'fantasy'
    assert hybrid['settingGenreSource'] == 'explicit'


def test_contrasted_frames_differ_when_names_masked():
    client = TestClient(app)
    void = _bootstrap(client, seed=2510, worldId='voidfront_transhuman', managerCode='MJ2510', joinCode='L2510')
    _force_prep(client, void['sessionId'], _caps(void))
    void_world = accepted_world_document(engine._load_session_state(void['sessionId']))
    terra = _bootstrap(
        client, seed=2511, worldId='sunfall_realms_high_fantasy',
        managerCode='MJ2511', joinCode='L2511',
    )
    _force_prep(client, terra['sessionId'], _caps(terra))
    terra_world = accepted_world_document(engine._load_session_state(terra['sessionId']))

    v_travel = ((((void_world or {}).get('playableRegion') or {}).get('link') or {}).get('travel') or {})
    t_travel = ((((terra_world or {}).get('playableRegion') or {}).get('link') or {}).get('travel') or {})
    v_fact = str((((void_world or {}).get('playableRegion') or {}).get('witnessFact') or {}).get('text') or '')
    t_fact = str((((terra_world or {}).get('playableRegion') or {}).get('witnessFact') or {}).get('text') or '')
    assert _mask_proper_names(str(v_travel)) != _mask_proper_names(str(t_travel))
    assert 'pressurization' in _mask_proper_names(str(v_travel)).lower() or 'airlock' in _mask_proper_names(str(v_travel)).lower()
    assert 'ford' in _mask_proper_names(str(t_travel)).lower() or 'watch' in _mask_proper_names(str(t_travel)).lower()
    assert _mask_proper_names(v_fact) != _mask_proper_names(t_fact)


def test_foundry_aim_alias_and_broken_vs_unexplored_routes():
    world = {
        'worldId': 'w.test',
        'genre': 'science_fiction',
        'constraints': {'genre': 'science_fiction'},
        'places': [
            {'id': 'place.a', 'name': 'Dock Alpha', 'routes': []},
            {'id': 'place.b', 'name': 'Ring Beta', 'routes': []},
        ],
        'institutions': [],
        'characters': [
            {'id': 'char.w', 'name': 'Cycle Keeper', 'placeId': 'place.a', 'knownInfo': []},
        ],
        'categories': {
            'geography': {'summary': '', 'entries': []},
            'history': {'summary': '', 'entries': []},
            'civilizations': {'summary': '', 'entries': []},
            'establishments': {'summary': '', 'entries': []},
            'technologies': {'summary': '', 'entries': []},
            'fauna_flora': {'summary': '', 'entries': []},
            'characters': {'summary': '', 'entries': []},
        },
    }
    foundry = {
        'factions': [{'name': 'Airlock Guild', 'aim': 'Hold the green-cycle board'}],
        'geography': [{
            'name': 'Dock Alpha',
            'routes': [
                {'to': 'Ring Beta', 'distance': 'one cycle'},
                {'to': 'Phantom Deck', 'unexplored': True},
                {'to': 'Missing Spire'},  # broken — neither accepted nor marked unexplored
            ],
        }],
    }
    enriched = enrich_world_from_provider_foundry(world, foundry, None, seed=77)
    guild = next(i for i in enriched['institutions'] if i.get('name') == 'Airlock Guild')
    assert guild.get('agenda') == 'Hold the green-cycle board'
    assert 'Hold the green-cycle board' in (guild.get('objectives') or [])

    dock = next(p for p in enriched['places'] if p.get('name') == 'Dock Alpha')
    routes = [r for r in (dock.get('routes') or []) if isinstance(r, dict)]
    assert any(r.get('destinationStatus') == 'resolved' for r in routes), routes
    assert any(r.get('destinationStatus') == 'unexplored' for r in routes), routes
    assert any(r.get('destinationStatus') == 'broken' for r in routes), routes
    validation = enriched.get('routeValidation') or {}
    assert validation.get('ok') is False
    assert any(i.get('kind') == 'route_broken_destination' for i in (validation.get('issues') or []))
    issue = next(i for i in validation['issues'] if i.get('kind') == 'route_broken_destination')
    assert issue.get('placeId') == 'place.a'
    assert 'Missing Spire' in str(issue.get('destination') or '')
    # Validation failure names the place to redo without wiping the accepted world id.
    assert enriched.get('worldId') == 'w.test'


def test_foundry_prompt_asks_agenda_not_aim_and_marks_unexplored():
    system, user = engine._world_foundry_prompt_bundle({
        'content': {'world': {'id': 'w', 'title': 'T', 'summary': 's'}},
        'config': {'language': 'fr', 'prepNotes': ''},
        'actors': {'humans': [], 'npcs': [], 'aiPlayers': []},
        'scene': {},
    })
    payload = json.loads(user)
    shape = payload['requiredJsonShape']
    assert 'agenda' in str(shape.get('factions'))
    assert 'aim' not in str(shape.get('factions'))
    assert any('agenda' in str(c).lower() for c in payload.get('hardConstraints') or [])
    assert any('unexplored' in str(c).lower() for c in payload.get('hardConstraints') or [])


def test_scenario_gm_npc_receive_region_facts_not_json_only(monkeypatch):
    captured = _capture_scenario_provider_request(monkeypatch)
    client = TestClient(app)
    created = _bootstrap(client, seed=2520, worldId='voidfront_transhuman', managerCode='MJ2520', joinCode='L2520')
    sid = created['sessionId']
    caps = _caps(created)
    _force_prep(client, sid, caps)
    state = engine._load_session_state(sid)
    world = accepted_world_document(state)
    assert world and (world.get('playableRegion') or {}).get('ready')
    region = playable_region_for_prompt(world)
    link_id = str((region.get('link') or {}).get('id') or '')
    fact = region.get('witnessFact') or {}
    witness_id = str(fact.get('knownByCharacterId') or '')
    assert link_id and fact.get('text') and witness_id

    payload = captured.get('scenario_payload')
    assert isinstance(payload, dict), 'scenario planner must be invoked with a JSON user prompt'
    pr = ((payload.get('world') or {}).get('playableRegion') or {})
    assert (pr.get('link') or {}).get('id') == link_id
    assert (pr.get('witnessFact') or {}).get('text')
    assert (pr.get('link') or {}).get('travel')

    gm = build_role_context(state, role='gm_presenter', include_gm_secrets=True)
    gm_fmt = format_role_context_for_prompt(gm)
    assert 'worldPrep.playableRegion' in (gm.get('sources') or [])
    assert link_id in gm_fmt or str((region.get('link') or {}).get('label') or '')[:20] in gm_fmt
    duration = str((((region.get('link') or {}).get('travel') or {}).get('duration') or ''))
    assert (duration and duration in gm_fmt) or ('Playable region link' in gm_fmt)

    # Witness NPC gets the fact; a different NPC does not.
    witness_actor = {'id': witness_id, 'name': 'Witness', 'type': 'npc'}
    other_id = next(
        (str(c.get('id')) for c in (world.get('characters') or []) if str(c.get('id')) != witness_id),
        'char.other.nonwitness',
    )
    other_actor = {'id': other_id, 'name': 'Other', 'type': 'npc'}
    w_packet = build_role_context(state, role='npc_director', actor=witness_actor, query='passage')
    o_packet = build_role_context(state, role='npc_director', actor=other_actor, query='passage')
    assert w_packet.get('regionKnowledge', {}).get('hasWitnessFact') is True
    assert 'worldPrep.witnessFact' in (w_packet.get('sources') or [])
    w_fmt = format_role_context_for_prompt(w_packet)
    assert 'Witness region fact (this actor only):' in w_fmt
    assert str(fact.get('text') or '')[:80] in w_fmt
    assert o_packet.get('regionKnowledge', {}).get('hasWitnessFact') is False
    assert 'worldPrep.witnessFact.absent_for_actor' in (o_packet.get('sources') or [])
    assert 'Witness region fact: [none for this actor]' in format_role_context_for_prompt(o_packet)


def test_refuse_hook_leaves_region_routine_intelligible():
    client = TestClient(app)
    created = _bootstrap(client, seed=2530, worldId='voidfront_transhuman', managerCode='MJ2530', joinCode='L2530')
    _force_prep(client, created['sessionId'], _caps(created))
    state = engine._load_session_state(created['sessionId'])
    world = accepted_world_document(state)
    region = world.get('playableRegion') or {}
    link = region.get('link') or {}
    fact = region.get('witnessFact') or {}
    assert fact.get('usefulWithoutScenarioHook') is True
    assert link.get('ordinaryUse')
    assert (region.get('dependentActor') or {}).get('routine')
    # Scenario approaches exist, but region facts stand alone.
    scenario = ((state.get('worldPrep') or {}).get('acceptedScenario') or {})
    approaches = [str(a.get('label') or '') for a in (scenario.get('openApproaches') or []) if isinstance(a, dict)]
    assert fact.get('text')
    # Refusing the scenario hook must leave an intelligible local routine.
    # Approaches may be empty if scenario dossier is still provisional; the region itself must stand alone.
    assert (link.get('travel') or {}).get('accessCondition')
    assert (region.get('dependentActor') or {}).get('routine')
    assert fact.get('usefulWithoutScenarioHook') is True
    assert 'cycle board' in str(fact.get('text') or '').casefold() or 'crossing' in str(fact.get('text') or '').casefold() or 'register' in str(fact.get('text') or '').casefold()
    if approaches:
        assert all(str(fact.get('text'))[:48] not in a for a in approaches)


def test_free_action_uses_region_detail_then_survives_save_reload(monkeypatch):
    """PJ uses region access window (not a prepared approach); consequence survives resume."""
    _capture_scenario_provider_request(monkeypatch)
    client = TestClient(app)
    created = _bootstrap(client, seed=2540, worldId='voidfront_transhuman', managerCode='MJ2540', joinCode='L2540')
    sid = created['sessionId']
    caps = _caps(created)
    _force_prep(client, sid, caps)
    state = engine._load_session_state(sid)
    world = accepted_world_document(state)
    region = playable_region_for_prompt(world)
    link = region.get('link') or {}
    travel = link.get('travel') or {}
    fact = region.get('witnessFact') or {}
    place_from = str(link.get('fromPlaceId') or '')
    assert place_from and travel.get('accessCondition') and fact.get('text')

    approaches = [
        str(a.get('label') or '')
        for a in (((state.get('worldPrep') or {}).get('acceptedScenario') or {}).get('openApproaches') or [])
        if isinstance(a, dict)
    ]
    # Free action: seal / exploit the pressurization window — not listed as an approach.
    free_text = (
        f"Pendant la fenêtre d'accès ({travel.get('accessCondition')}), "
        f"je scelle le passage {link.get('label')} pour bloquer le retour non journalisé."
    )
    assert all(free_text[:40].casefold() not in a.casefold() for a in approaches)

    humans = ((state.get('actors') or {}).get('humans') or [])
    actor = humans[0] if humans else {'id': 'pc.lot25', 'name': 'Pilot'}
    actor_id = str(actor.get('id') or 'pc.lot25')

    # MJ consults prepared region facts (must appear in role packet, not only worldPrep JSON).
    gm = build_role_context(state, role='gm_presenter', actor=actor, query=free_text, include_gm_secrets=True)
    gm_fmt = format_role_context_for_prompt(gm)
    assert 'Playable region link' in gm_fmt
    consulted_fact = str(fact.get('text') or '')
    assert consulted_fact

    # Arbitrate via the normal consequence register (location_state change on the link origin).
    applied = apply_canonical_consequence(
        state,
        family='location_state',
        consequence_id=f"sealed-{link.get('id') or 'link'}",
        actor_id=actor_id,
        visibility='shared',
        source='lot25_free_region_action',
        summary=f"Passage scellé pendant la fenêtre: {travel.get('accessCondition')}",
        data={
            'locationId': place_from,
            'condition': 'sealed_during_cycle',
            'accessible': False,
            'label': f"Sealed link {link.get('label')}",
            'transformations': [f"Used region access: {travel.get('accessCondition')}"],
            'regionLinkId': link.get('id'),
            'witnessFactId': fact.get('id'),
        },
    )
    assert applied.get('unchanged') is not True
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))

    # Leave / save / resume.
    reloaded = engine._load_session_state(sid)
    summary = consequence_summary(reloaded, actor_id='')
    match = next(
        (r for r in summary.get('records') or [] if 'sealed' in str(r.get('consequenceId') or '')),
        None,
    )
    assert match is not None, summary.get('records')
    value = match.get('value') if isinstance(match.get('value'), dict) else {}
    assert value.get('condition') == 'sealed_during_cycle'
    assert value.get('accessible') is False
    assert value.get('regionLinkId') == link.get('id')
    # Observable after return: GM still sees the sealed state + region routine.
    gm2 = build_role_context(reloaded, role='gm_presenter', actor=actor, query='retour au passage', include_gm_secrets=True)
    gm2_fmt = format_role_context_for_prompt(gm2)
    assert 'Playable region link' in gm2_fmt
    assert any(
        'sealed' in str(r.get('consequenceId') or '') or 'sealed_during_cycle' in str(r.get('value') or '')
        for r in (consequence_summary(reloaded, actor_id=actor_id).get('records') or [])
    )


@pytest.mark.parametrize('world_id', LIBRARY_WORLD_IDS)
def test_lot25_preserves_eight_library_packs_structurally(world_id):
    assert world_id in {row['id'] for row in list_catalog()['worlds']}
    pack = get_pack('worlds', world_id)
    starts = [str(x) for x in (pack.game.get('startingLocations') or []) if str(x).strip()]
    snap = engine._pack_snapshot(pack)
    from branch_demo.compatibility import setting_genre_from_pack
    setting = setting_genre_from_pack(pack) or 'fantasy'
    state = {
        'seed': 2599,
        'content': {'world': snap},
        'config': {
            'launchIntent': {
                'settingGenre': setting,
                'era': 'far_future' if setting in {'science_fiction', 'hard_science', 'cyberpunk'} else '',
                'gameTypes': ['adventure'],
                'scenarioMode': 'generate',
            },
            'worldComplexity': 'medium',
        },
        'actors': {'npcs': [], 'humans': [], 'aiPlayers': []},
        'preparedScenario': {},
        'meta': {},
    }
    wp = materialize_world_artifacts_for_session(state, seed=2599)
    assert wp.get('worldReady') is True, (world_id, wp.get('readiness'))
    world = wp.get('world') or {}
    place_names = {str(p.get('name') or '') for p in (world.get('places') or [])}
    for start in starts:
        assert start in place_names, (world_id, start)
    assert (world.get('playableRegion') or {}).get('ready') is True
    assert len(LIBRARY_WORLD_IDS) == 8


def test_hard_science_and_romance_transport_still_normalize():
    hs = normalize_launch_intent({
        '_explicitFields': ['settingGenre', 'era', 'gameTypes'],
        'settingGenre': 'hard_science',
        'era': 'far_future',
        'gameTypes': ['investigation'],
    })
    assert hs['settingGenre'] == 'hard_science'
    assert hs['era'] == 'far_future'
    assert hs['settingGenreSource'] == 'explicit'
    romance = normalize_launch_intent({
        '_explicitFields': ['settingGenre', 'gameTypes'],
        'settingGenre': 'realistic',
        'gameTypes': ['romance'],
    })
    assert romance['gameTypes'] == ['romance']
    assert romance['settingGenre'] == 'realistic'
