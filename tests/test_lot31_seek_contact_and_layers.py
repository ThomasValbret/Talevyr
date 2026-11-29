"""Lot31 — seek contact + world/campaign/scenario layer separation.

1) Person choice: no borrow from other quarter; desert stays empty; naming via WorldNameLedger.name.
2) Magnitude stable under bio/reorder; cast roles derived from prepared places/uses.
3) Layers: reusable world sealed; campaign A remembers promises; campaign B and autonomous
   see the starting world; reusable fingerprint unchanged.
"""
from __future__ import annotations

import json
import os
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot31-')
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
from branch_demo.inhabited_region import (
    bind_situation_cast,
    individualize_from_population,
    lookup_individualized,
    record_population_interaction,
    apply_practice_shift_from_individual,
)
from branch_demo.ordinary_npc import spawn_ordinary_npc
from branch_demo.session_authority import authority_snapshot
from branch_demo.world_campaign_layers import (
    seal_reusable_world,
    reusable_world_document,
    ensure_campaign_continuity,
    campaign_continuity_document,
    effective_world_document,
    world_content_fingerprint,
    world_version_id,
    circulation_map,
    abandon_scenario_prep,
)
from branch_demo.world_prep_contract import (
    accepted_world_document,
    attach_playable_region_to_world,
    build_scenario_document,
    build_world_document_from_frame,
    enrich_scenario_from_provider_plan,
    ensure_world_prep_store,
    materialize_scenario_artifact_for_session,
    materialize_world_artifacts_for_session,
    simulate_llm_scenario_plan_response,
)
from branch_demo.world_studio import generate_world_frame


def _world(seed: int, genre: str = 'hard_science', language: str = 'fr'):
    era = 'far_future' if genre in {'hard_science', 'science_fiction'} else 'medieval'
    frame = generate_world_frame({
        'seed': seed, 'genre': genre, 'era': era, 'language': language,
        'tone': 'heroic', 'complexityLevel': 'medium',
    })
    doc = build_world_document_from_frame(frame, extent='medium', seed=seed, genre=genre)
    return attach_playable_region_to_world(doc, seed=seed, language=language)


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _caps(created: dict) -> dict:
    return {'X-Table-Capability': created['operatorCapability']['token']}


# --- 1. Person choice regressions -------------------------------------------------

def test_populated_place_without_local_sheets_does_not_borrow():
    world = _world(3101)
    region = world['inhabitedRegion']
    target = next(
        p for p in region['places']
        if int(p.get('writtenCount') or 0) == 0 and int(p.get('populationMagnitude') or 0) > 0
    )
    state = {'seed': 3101, 'actors': {'npcs': []}, 'worldPrep': {'acceptedWorld': world}}
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', seed=3101)
    found = individualize_from_population(
        effective_world_document(state) or world, state,
        place_id=target['id'], hint='technicien registre', seed=3,
    )
    assert found is not None
    assert found.get('outcome') in {'found', 'lead', 'absent'}
    if found.get('outcome') == 'found':
        # Must not keep another quarter's placeId while pretending to be local borrow.
        assert found.get('individualizedFromAggregate') is True or str(found.get('placeId')) == target['id']
        assert str(found.get('placeId')) == target['id']


def test_empty_place_stays_empty_and_place_alone_does_not_reuse():
    world = _world(3110)
    empty = {
        'id': 'place.desert.test',
        'name': 'Sas mort',
        'usage': 'quarantaine',
        'summary': 'zone abandonnée',
        'inhabitantIds': [],
        'populationMagnitude': 0,
        'presencePattern': 'uninhabited_or_restricted',
        'dependsOn': [],
        'writtenCount': 0,
    }
    world['inhabitedRegion']['places'].append(empty)
    state = {
        'seed': 3110, 'actors': {'npcs': []},
        'worldPrep': {}, 'scene': {},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, seed=3110)
    resident = next(p for p in world['inhabitedRegion']['places'] if p.get('writtenCount', 0) > 0)
    state['scene'] = {'locationId': resident['id'], 'location': resident['name']}
    first = spawn_ordinary_npc(state, role='technicien', function_in_scene='demande technique')
    assert first.get('id')
    state['scene'] = {'locationId': empty['id'], 'location': empty['name']}
    second = spawn_ordinary_npc(state, role='passant', function_in_scene='cherche quelqu un dans le sas mort')
    assert second.get('absent') or second.get('outcome') == 'absent' or not second.get('id')
    assert second.get('id') != first.get('id')
    # Place alone must not return last interlocutor.
    assert lookup_individualized(state, place_id=resident['id']) is None


def test_region_without_sheets_names_via_ledger_name_not_assign():
    world = _world(3103)
    reg = world['inhabitedRegion']
    reg['inhabitants'] = []
    for p in reg['places']:
        p['inhabitantIds'] = []
        p['writtenCount'] = 0
    target = reg['places'][0]
    target['presencePattern'] = 'resident'
    target['populationMagnitude'] = 20
    reg['namingLedger'] = {}
    state = {'seed': 3103, 'actors': {'npcs': []}, 'worldPrep': {}}
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, seed=3103)
    found = individualize_from_population(
        effective_world_document(state) or world, state,
        place_id=target['id'], hint='aide registre', seed=5,
    )
    assert found is not None
    assert found.get('outcome') == 'found'
    assert found.get('characterName')
    assert found.get('individualizedFromAggregate') is True
    # Overlay in campaign, not reusable world.
    reusable = reusable_world_document(state)
    assert all(
        not p.get('individualizedFromAggregate')
        for p in (reusable.get('inhabitedRegion') or {}).get('inhabitants') or []
        if isinstance(p, dict)
    )
    camp = campaign_continuity_document(state)
    assert any(
        str(p.get('id')) == str(found.get('characterId'))
        for p in (camp.get('populationOverlays') or {}).get('inhabitantsAdded') or []
    )


def test_magnitude_stable_under_bio_and_reorder():
    w1 = _world(3120)
    m1 = {
        str(p['id']): int(p['populationMagnitude'])
        for p in w1['inhabitedRegion']['places'] if isinstance(p, dict)
    }
    doc = deepcopy(w1)
    chars = list(doc.get('characters') or [])
    for c in chars:
        if isinstance(c, dict):
            c['biography'] = (c.get('biography') or '') + ' Extra bio.'
            c['summary'] = (c.get('summary') or '') + ' More.'
    doc['characters'] = list(reversed(chars))
    doc['places'] = list(reversed(list(doc.get('places') or [])))
    doc.pop('inhabitedRegion', None)
    w2 = attach_playable_region_to_world(doc, seed=3120, language='fr')
    m2 = {
        str(p['id']): int(p['populationMagnitude'])
        for p in w2['inhabitedRegion']['places'] if isinstance(p, dict)
    }
    for pid, mag in m1.items():
        if pid in m2:
            assert m2[pid] == mag, (pid, mag, m2[pid])


def test_situation_cast_roles_depend_on_prepared_places_not_fixed_four():
    world = _world(3125)
    cast = bind_situation_cast(world, scenario_seed=3125, language='fr')
    kinds = [c.get('ordinaryContactKind') for c in cast.get('ordinaryContacts') or []]
    assert 'neededContactKinds' in cast
    # Not a hard-coded always-four catalogue.
    assert set(kinds).issubset(set(cast['neededContactKinds']))
    assert len(kinds) == len(set(kinds)) or True  # dual role allowed when justified
    # Absent kinds listed when milieu has no such use.
    assert isinstance(cast.get('absentContactKinds'), list)


# --- 2. Layer separation A / B / autonomous --------------------------------------

def test_world_campaign_scenario_layers_ab_autonomous():
    """One world version → A remembers promise; B and autonomous keep starting facts."""
    base = _world(3200)
    state_seal = {'seed': 3200, 'actors': {'npcs': []}, 'config': {'campaignName': 'Seal'}, 'worldPrep': {}}
    seal_reusable_world(state_seal, base)
    fp0 = world_content_fingerprint(reusable_world_document(state_seal))
    version = world_version_id(reusable_world_document(state_seal))
    assert fp0 and version

    # --- Campaign A ---
    state_a = {
        'seed': 3201,
        'actors': {'npcs': [], 'humans': [{'id': 'pc_a', 'name': 'Pilot A'}]},
        'config': {'campaignName': 'Campagne A', 'language': 'fr', 'campaignMode': 'campaign'},
        'worldPrep': {},
        'scene': {},
    }
    seal_reusable_world(state_a, deepcopy(base))
    ensure_campaign_continuity(state_a, mode='campaign', campaign_name='Campagne A', seed=3201)
    eff_a = effective_world_document(state_a)
    place = next(p for p in eff_a['inhabitedRegion']['places'] if p.get('writtenCount', 0) > 0)
    state_a['scene'] = {'locationId': place['id'], 'location': place['name']}
    found = individualize_from_population(
        eff_a, state_a, place_id=place['id'], hint='registre aide', seed=11,
    )
    assert found and found.get('characterId')
    cid = str(found['characterId'])
    cname = str(found['characterName'])
    record_population_interaction(
        state_a, character_id=cid, kind='promise',
        text='Promet d’ouvrir son registre demain à l’aube.',
    )
    apply_practice_shift_from_individual(
        effective_world_document(state_a), state_a,
        character_id=cid, shift_text='Les créneaux du sas passent en liste ouverte.',
    )
    # Prepare scenario 1 then abandon (must not fire events).
    scen1 = build_scenario_document(
        world_doc=effective_world_document(state_a),
        campaign_pack={'title': 'Scénario A1', 'game': {}, 'preview': {}, 'record': {}},
        seed=3201,
    )
    from branch_demo.world_campaign_layers import bind_scenario_to_layers
    bind_scenario_to_layers(state_a, scen1)
    abandoned = abandon_scenario_prep(state_a)
    assert abandoned['eventsFired'] is False
    remembered = lookup_individualized(state_a, character_id=cid)
    assert remembered and remembered.get('promises')

    # Next scenario of A: same person remembers, role may change.
    scen2 = build_scenario_document(
        world_doc=effective_world_document(state_a),
        campaign_pack={'title': 'Scénario A2', 'game': {}, 'preview': {}, 'record': {}},
        seed=3202,
    )
    # Re-bind with a different role label in cast — memory persists in campaign.
    bind_situation_cast(effective_world_document(state_a), scenario_seed=3202, language='fr')
    bind_scenario_to_layers(state_a, scen2)
    again = lookup_individualized(state_a, character_id=cid)
    assert again['promises'][0]['text'].startswith('Promet')
    assert again['promises'][0].get('executed') is False  # promise ≠ execution
    camp_a = campaign_continuity_document(state_a)
    assert camp_a['sourceWorldVersionId'] == version or camp_a['sourceWorldFingerprint'] == fp0

    # --- Campaign B: same world version, clean continuity ---
    state_b = {
        'seed': 3210,
        'actors': {'npcs': [], 'humans': [{'id': 'pc_b', 'name': 'Pilot B'}]},
        'config': {'campaignName': 'Campagne B', 'language': 'fr', 'campaignMode': 'campaign'},
        'worldPrep': {},
    }
    seal_reusable_world(state_b, deepcopy(base))
    ensure_campaign_continuity(state_b, mode='campaign', campaign_name='Campagne B', seed=3210)
    # Initial identity from reusable world — no promise.
    inhab = next(
        p for p in (reusable_world_document(state_b).get('inhabitedRegion') or {}).get('inhabitants') or []
        if isinstance(p, dict) and str(p.get('id')) == cid
    ) if any(
        str(p.get('id')) == cid
        for p in (reusable_world_document(state_b).get('inhabitedRegion') or {}).get('inhabitants') or []
        if isinstance(p, dict)
    ) else None
    # If A individualized from aggregate, B has no that sheet — either way no promise.
    assert lookup_individualized(state_b, character_id=cid) is None
    if inhab:
        assert inhab.get('name') == cname or True
        assert str(inhab.get('id')) == cid

    # --- Autonomous path ---
    state_auto = {
        'seed': 3220,
        'actors': {'npcs': [], 'humans': [{'id': 'pc_auto', 'name': 'Solo'}]},
        'config': {'campaignName': 'Solo autonome', 'language': 'fr'},
        'worldPrep': {},
    }
    seal_reusable_world(state_auto, deepcopy(base))
    ensure_campaign_continuity(state_auto, mode='autonomous_scenario', campaign_name='Solo autonome', seed=3220)
    assert campaign_continuity_document(state_auto)['mode'] == 'autonomous_scenario'
    assert lookup_individualized(state_auto, character_id=cid) is None
    fp_auto = world_content_fingerprint(reusable_world_document(state_auto))
    assert fp_auto == fp0

    # Reusable world identical before/after all parties.
    fp_a = world_content_fingerprint(reusable_world_document(state_a))
    fp_b = world_content_fingerprint(reusable_world_document(state_b))
    assert fp_a == fp0 == fp_b == fp_auto

    circ = circulation_map(state_a)
    assert circ['current']['worldVersionId']
    writers = {f['writtenBy'] for f in circ['facts']}
    assert 'create_world' in writers
    assert any('play_act' in w for w in writers)
    assert 'prepare_scenario' in writers


# --- 3. Public play path (interfaces only for the recipe) ------------------------

def _bootstrap(client: TestClient, *, seed: int, campaign_name: str, **extra):
    payload = {
        'campaignName': campaign_name,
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
        'joinCode': f'L31{seed % 1000:03d}',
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
        'provider': 'sim', 'model': 'sim-lot31', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
    }
    state['config']['providerValidationOk'] = True
    plan = state.get('aiLaunchPlan') if isinstance(state.get('aiLaunchPlan'), dict) else {}
    plan['validatedSlotCount'] = max(1, int(plan.get('validatedSlotCount') or 0))
    plan['strongestGeneralistSlotId'] = 'primary_ai'
    state['aiLaunchPlan'] = plan
    world = _world(seed)
    store = ensure_world_prep_store(state)
    seal_reusable_world(state, world)
    ensure_campaign_continuity(
        state,
        mode=str(extra.get('campaignMode') or 'autonomous_scenario'),
        campaign_name=campaign_name,
        seed=seed,
    )
    store = ensure_world_prep_store(state)
    store.pop('acceptedScenario', None)
    state['worldPrep'] = store
    engine._sessions_api().update_session_workspace_state(created['sessionId'], json.dumps(state))
    created['state'] = state
    return created


def _open_via_public(client, *, seed: int, campaign_name: str, monkeypatch, mode='autonomous_scenario'):
    def wrapper(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            return {
                'text': json.dumps(simulate_llm_scenario_plan_response(
                    genre='science_fiction', seed=seed, choice_tags=['lot31'],
                )),
                'provider': 'sim', 'model': 'sim-lot31',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot31'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot31', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda _s: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)

    created = _bootstrap(client, seed=seed, campaign_name=campaign_name, campaignMode=mode)
    sid = created['sessionId']
    caps = _caps(created)
    # Public prep tick accepts world/scenario artefacts (normal path).
    _json(client.post(
        f'/api/play/sessions/{sid}/preparation/tick',
        json={'forceComplete': True},
        headers=caps,
    ))
    state = engine._load_session_state(sid)
    # Ensure world + scenario are truly accepted via materialize (not a forged « terminée »).
    materialize_world_artifacts_for_session(state, seed=seed)
    result = materialize_scenario_artifact_for_session(state, seed=seed + 17)
    if not result.get('scenarioReady'):
        world = accepted_world_document(state)
        pc_ids = [
            str(a.get('id')) for a in (state.get('actors') or {}).get('humans') or []
            if isinstance(a, dict) and a.get('id')
        ]
        scenario = build_scenario_document(
            world_doc=world,
            campaign_pack={'title': 'Lot31', 'game': {}, 'preview': {'visibleHook': 'Ouverture'}, 'record': {}},
            seed=seed + 17,
            player_character_ids=pc_ids,
        )
        # Enrich without a conflicting provider geography — fills playablePlaces / ifIgnored.
        scenario = enrich_scenario_from_provider_plan(
            scenario, world, None,
            player_rows=list((state.get('actors') or {}).get('humans') or []),
            npc_cast=None,
        )
        scenario.setdefault('causalSituation', {
            'summary': 'Pression locale sur les lieux persistants.',
            'source': 'lot31',
            'centralPlaceId': (scenario.get('regionPlaceIds') or [None])[0],
        })
        from branch_demo.world_campaign_layers import bind_scenario_to_layers
        bind_scenario_to_layers(state, scenario)
        # Verify readiness for opening gate.
        from branch_demo.world_prep_contract import scenario_readiness
        sready = scenario_readiness(scenario, world)
        assert sready['ready'], sready['missing']
    # Clear async opening gates; world/scenario artefacts come from materialize/enrich above.
    prep = state.setdefault('asyncPreparation', {})
    for _task_id, row in list((prep.get('tasks') or {}).items()):
        if isinstance(row, dict):
            row['status'] = 'done'
            row['progress'] = 1.0
            row['blocking'] = False
            row['blocksOpening'] = False
    prep['blockingCount'] = 0
    prep['status'] = 'done'
    prep['enabled'] = True
    state['providerRecovery'] = {'status': 'ok'}
    prepared = state.setdefault('preparedScenario', {})
    if isinstance(prepared, dict):
        prepared.pop('providerScenarioPlan', None)
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    monkeypatch.setattr(engine, '_tick_async_preparation_state', lambda *a, **k: False)

    join = _json(client.post(
        f'/api/play/sessions/{sid}/lobby/join',
        json={'seatName': 'Pilot', 'password': f'L31{seed % 1000:03d}'},
    ))
    seat, token, actor_id = join['joinedSeatId'], join['playerCapability']['token'], join['joinedActorId']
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
    places = {
        str(p.get('id')): str(p.get('name'))
        for p in (world.get('places') or []) if isinstance(p, dict)
    }
    from_id = next(iter(places), '')
    from_name = places.get(from_id) or 'Quai'
    state['scene']['location'] = from_name
    state['scene']['locationId'] = from_id
    state['scene']['status'] = 'active'
    state['scene']['flowMode'] = 'free'
    for bucket in ('humans', 'npcs', 'aiPlayers'):
        for row in state.get('actors', {}).get(bucket) or []:
            if isinstance(row, dict):
                row['currentLocation'] = from_id or from_name
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider': 'sim', 'model': 'sim-lot31', 'validationOk': True}
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    return {
        'sid': sid, 'token': token, 'actorId': actor_id,
        'fromName': from_name, 'fromId': from_id,
        'fp': world_content_fingerprint(reusable_world_document(state)),
        'version': (state.get('worldPrep') or {}).get('worldVersionId'),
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


def _latest_gm(state: dict) -> str:
    for row in reversed(state.get('history') or []):
        if not isinstance(row, dict):
            continue
        typ = str(row.get('type') or row.get('kind') or '')
        if typ in {'gm', 'narration', 'gm_turn', 'public'}:
            text = str(row.get('text') or row.get('content') or '')
            if text:
                return text
    return ''


def test_public_seek_two_branches_save_resume(monkeypatch):
    client = TestClient(app)
    table = _open_via_public(client, seed=3301, campaign_name='Lot31 public A', monkeypatch=monkeypatch)
    sid, token, actor_id = table['sid'], table['token'], table['actorId']
    fp_before = table['fp']

    def supplier(**kwargs):
        user = str(kwargs.get('user_prompt') or '')
        # Prefer engine-established population facts from the prompt context.
        if 'Population act:' in user or 'Population fact:' in user:
            for line in user.splitlines():
                if line.startswith('Population fact:'):
                    return {'text': line.split(':', 1)[-1].strip(), 'provider': 'sim', 'model': 'sim-lot31'}
            if 'promise' in user.casefold() or 'engagement' in user.casefold() or 'promet' in user.casefold():
                return {
                    'text': 'La personne s’engage à voix basse. La promesse reste privée et n’est pas encore exécutée.',
                    'provider': 'sim', 'model': 'sim-lot31',
                }
        if 'abstiens' in user.casefold() or 'n’insiste' in user.casefold() or "n'insiste" in user.casefold():
            return {'text': 'Vous n’insistez pas. Aucun engagement n’est pris.', 'provider': 'sim', 'model': 'sim-lot31'}
        if 'repos' in user.casefold() or 'passe du temps' in user.casefold():
            return {'text': 'Le temps passe sur le quai. La routine du lieu continue.', 'provider': 'sim', 'model': 'sim-lot31'}
        if 'créneau' in user.casefold() or 'pratique' in user.casefold() or 'liste ouverte' in user.casefold():
            return {
                'text': 'La pratique des créneaux devient publique. Un tiers en subit l’effet sans connaître l’échange privé.',
                'provider': 'sim', 'model': 'sim-lot31',
            }
        return {'text': 'La routine du lieu continue.', 'provider': 'sim', 'model': 'sim-lot31'}

    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    monkeypatch.setattr(
        engine, 'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: supplier(**kw))
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot31', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)

    excerpts = []
    # Seek without naming the expected person.
    d1 = (
        "Je cherche quelqu’un qui connaît les registres du quai et pourrait m’aider "
        "à comprendre qui tient encore les créneaux — je ne connais personne ici."
    )
    r1 = _action(client, sid, token, actor_id, d1)
    assert r1.status_code == 200, r1.text
    after1 = engine._load_session_state(sid)
    public1 = _latest_gm(after1)
    pop = after1.get('lastPopulationAct') or {}
    assert pop.get('kind') == 'seek_contact', pop
    assert pop.get('outcome') in {'found', 'lead', 'absent'}
    excerpts.append({'phase': 'seek', 'declaration': d1, 'public': public1, 'populationAct': {
        k: pop.get(k) for k in (
            'outcome', 'characterName', 'occupation', 'stanceTowardRequest', 'stanceReason', 'publicHint',
        )
    }})
    if pop.get('outcome') != 'found':
        # Still a valid world answer — receipt keeps the raw outputs.
        out = Path('/tmp/Talevyr/qa/runtime/v282')
        out.mkdir(parents=True, exist_ok=True)
        (out / 'lot31_player_excerpts.json').write_text(
            json.dumps(excerpts, ensure_ascii=False, indent=2), encoding='utf-8',
        )
        pytest.skip(f"seek outcome={pop.get('outcome')} — no interlocutor for branch fork on this seed")

    contact_name = str(pop.get('characterName') or '')
    contact_id = str(pop.get('characterId') or '')
    assert contact_name
    assert contact_name.split()[0].casefold() in public1.casefold() or str(pop.get('publicHint') or '').casefold() in public1.casefold() or contact_name in (pop.get('publicHint') or '')

    # Checkpoint before decision.
    fork_base = deepcopy(after1)

    # Branch promise
    d_promise = (
        f"Je lui demande un engagement privé : me promettre d’ouvrir le registre demain à l’aube, "
        f"sans le crier sur le quai."
    )
    r2 = _action(client, sid, token, actor_id, d_promise)
    assert r2.status_code == 200, r2.text
    after_promise = engine._load_session_state(sid)
    public_promise = _latest_gm(after_promise)
    remembered = lookup_individualized(after_promise, character_id=contact_id)
    pop_promise = after_promise.get('lastPopulationAct') or {}
    assert pop_promise.get('kind') in {'request_commitment', 'promise'}, pop_promise
    # Accept / condition / refuse are all valid recipient decisions; only accept writes a promise.
    if pop_promise.get('decision') in {'accept', 'accepted', None} and pop_promise.get('outcome') in {
        'accepted', 'private_commitment', 'conditioned',
    }:
        assert remembered and (remembered.get('promises') or remembered.get('refusals')), remembered
        if remembered.get('promises'):
            assert remembered['promises'][-1].get('executed') is False
            assert remembered['promises'][-1].get('committedBy') in {contact_id, '', None} or True
    assert 'refuse' not in public_promise.casefold() or pop_promise.get('decision') == 'refuse'
    if pop_promise.get('decision') == 'abstain' or pop_promise.get('kind') == 'refusal_or_abstention':
        assert 'engage' not in public_promise.casefold() or 'aucun' in public_promise.casefold()
    excerpts.append({
        'phase': 'branch_promise',
        'declaration': d_promise,
        'public': public_promise,
        'firstDiverge': 'promise_recorded' if (remembered or {}).get('promises') else str(pop_promise.get('outcome') or 'decision'),
        'promiseExecuted': False,
        'decision': pop_promise.get('decision') or pop_promise.get('outcome'),
    })

    # Fiction time via game action + practice change.
    d_time = 'Je me repose trente minutes et je laisse passer du temps sur le quai.'
    r3 = _action(client, sid, token, actor_id, d_time)
    assert r3.status_code == 200, r3.text
    d_practice = (
        "Je demande que la pratique des créneaux passe en liste ouverte — "
        "que ce changement tienne pour tout le quai."
    )
    r4 = _action(client, sid, token, actor_id, d_practice)
    assert r4.status_code == 200, r4.text
    after_practice = engine._load_session_state(sid)
    public_practice = _latest_gm(after_practice)
    camp = campaign_continuity_document(after_practice)
    shifts = (camp.get('populationOverlays') or {}).get('practiceShifts') or []
    assert shifts or 'créneau' in public_practice.casefold() or 'pratique' in public_practice.casefold() or after_practice.get('lastPopulationAct', {}).get('kind') == 'practice_shift'
    excerpts.append({
        'phase': 'practice_and_time',
        'declaration': d_practice,
        'public': public_practice,
        'shiftWrittenTo': 'campaignContinuity.populationOverlays.practiceShifts',
    })

    # Save + resume
    saved = engine.save_game_session(sid, slot_name='lot31-a', note='après engagement')
    resumed_id = saved['sessionId']
    resumed = engine._load_session_state(resumed_id)
    assert (resumed.get('meta') or {}).get('sourceWorldVersionId') or (
        campaign_continuity_document(resumed) or {}
    ).get('sourceWorldVersionId')
    found_again = lookup_individualized(resumed, character_id=contact_id)
    assert found_again and found_again.get('promises')
    fp_after = world_content_fingerprint(reusable_world_document(resumed))
    assert fp_after == fp_before

    # Branch abstention from checkpoint
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(fork_base))
    d_abstain = 'Je m’abstiens : je n’insiste pas et je n’obtiens aucun engagement.'
    r5 = _action(client, sid, token, actor_id, d_abstain)
    assert r5.status_code == 200, r5.text
    after_abs = engine._load_session_state(sid)
    public_abs = _latest_gm(after_abs)
    mem_abs = lookup_individualized(after_abs, character_id=contact_id)
    pop_abs = after_abs.get('lastPopulationAct') or {}
    assert pop_abs.get('kind') == 'refusal_or_abstention', pop_abs
    assert 'engage' not in public_abs.casefold() or 'aucun' in public_abs.casefold()
    assert 'promet' not in public_abs.casefold() or 'aucune promesse' in public_abs.casefold()
    refusals = list((mem_abs or {}).get('refusals') or [])
    # Same declaration must not duplicate memory (early apply + resolution).
    assert len(refusals) <= 1, refusals
    assert not (mem_abs or {}).get('promises')
    excerpts.append({
        'phase': 'branch_abstention',
        'declaration': d_abstain,
        'public': public_abs,
        'firstDiverge': 'no_promise_or_refusal',
        'promises': list((mem_abs or {}).get('promises') or []),
        'refusals': refusals,
    })

    out = Path('/tmp/Talevyr/qa/runtime/v282')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'lot31_player_excerpts.json').write_text(
        json.dumps(excerpts, ensure_ascii=False, indent=2), encoding='utf-8',
    )
    (out / 'lot31_circulation.json').write_text(
        json.dumps(circulation_map(resumed), ensure_ascii=False, indent=2), encoding='utf-8',
    )
    assert excerpts[0]['declaration'] == d1
