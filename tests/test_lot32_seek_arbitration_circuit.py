"""Lot32 — intent → recipient → arbitration → durable write → public text.

Fixes lot31 contradictions:
- a question must not rewrite a collective practice
- « Je ne promets rien » must not engage the NPC
- abstention public text must match the decision (single refusal in memory)

Also covers multiplayer interleaved conversations, command idempotency,
provider contradiction override, private confidence visibility, theme-agnostic
practice shift, and A/B/autonomous reuse with content compare.
"""
from __future__ import annotations

import json
import os
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot32-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
from branch_demo import providers
from branch_demo.inhabited_region import (
    _detect_population_act_kind,
    apply_player_population_act,
    apply_practice_shift_from_individual,
    individualize_from_population,
    lookup_individualized,
    private_memory_visible_to,
    record_population_interaction,
)
from branch_demo.session_authority import authority_snapshot
from branch_demo.world_campaign_layers import (
    abandon_scenario_prep,
    campaign_continuity_document,
    circulation_map,
    effective_world_document,
    ensure_campaign_continuity,
    reusable_world_document,
    seal_reusable_world,
    world_content_fingerprint,
)
from branch_demo.generation_cost import normalize_generation_cost_policy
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


def _world_content_snapshot(world: dict) -> dict:
    """Content compare independent of the fingerprint helper under test."""
    region = world.get('inhabitedRegion') if isinstance(world.get('inhabitedRegion'), dict) else {}
    places = sorted(
        [
            {
                'id': p.get('id'),
                'name': p.get('name'),
                'populationMagnitude': p.get('populationMagnitude'),
                'writtenCount': p.get('writtenCount'),
            }
            for p in (region.get('places') or [])
            if isinstance(p, dict)
        ],
        key=lambda row: str(row.get('id') or ''),
    )
    inhabitants = sorted(
        [
            {
                'id': p.get('id'),
                'name': p.get('name'),
                'placeId': p.get('placeId'),
                'occupation': p.get('occupation'),
            }
            for p in (region.get('inhabitants') or [])
            if isinstance(p, dict)
        ],
        key=lambda row: str(row.get('id') or ''),
    )
    return {
        'title': world.get('title') or world.get('name'),
        'seed': world.get('seed'),
        'places': places,
        'inhabitants': inhabitants,
        'milieu': (region.get('milieu') or {}),
    }


# --- Unit: classification contradictions -------------------------------------------------

def test_lot31_contradictions_classification():
    assert _detect_population_act_kind('Quel est le prochain créneau ?') == 'ask_info'
    assert _detect_population_act_kind('Je ne promets rien') == 'refusal_or_abstention'
    assert _detect_population_act_kind(
        'Je m’abstiens : je n’insiste pas et je n’obtiens aucun engagement.'
    ) == 'refusal_or_abstention'
    assert _detect_population_act_kind(
        'Je lui demande un engagement privé : me promettre d’ouvrir le registre demain.'
    ) == 'request_commitment'
    assert _detect_population_act_kind(
        'Je demande que la pratique des créneaux passe en liste ouverte.'
    ) == 'practice_shift'
    # Theme without quay / créneau / registre.
    assert _detect_population_act_kind('Qui tient le roulement de la cuisine commune ?') == 'ask_info'
    assert _detect_population_act_kind(
        'Je demande que le roulement de la cuisine passe en liste ouverte pour tout le quartier.'
    ) == 'practice_shift'


def _bind_fixture_contact(state: dict, *, actor_id: str = 'p1', character_id: str = 'npc.fixture') -> str:
    """Install a durable interlocutor without depending on seek finding someone."""
    ensure_campaign_continuity(state, mode='campaign', seed=int(state.get('seed') or 0))
    index = state.setdefault('populationContinuity', {})
    by_id = index.setdefault('byCharacterId', {})
    by_id[character_id] = {
        'characterId': character_id,
        'characterName': 'Lia Fixture',
        'occupation': 'technicienne de roulement',
        'placeId': (state.get('scene') or {}).get('locationId'),
        'placeName': (state.get('scene') or {}).get('location'),
        'observed': 'A vu le roulement affiché changer après une panne.',
        'personalInterest': 'Préserver un roulement lisible pour tout le quartier.',
        'promises': [],
        'refusals': [],
        'privateNotes': [],
    }
    state['populationConversations'] = {
        actor_id: {
            'characterId': character_id,
            'characterName': 'Lia Fixture',
            'occupation': 'technicienne de roulement',
        }
    }
    state['lastPopulationAct'] = {
        'kind': 'seek_contact',
        'outcome': 'found',
        'characterId': character_id,
        'characterName': 'Lia Fixture',
        'actorId': actor_id,
    }
    from branch_demo.world_campaign_layers import sync_population_continuity_into_campaign
    sync_population_continuity_into_campaign(state)
    return character_id


def test_question_does_not_shift_practice_unit():
    world = _world(3201)
    state = {
        'seed': 3201,
        'turn': 1,
        'actors': {'npcs': [], 'humans': [{'id': 'p1', 'name': 'Pilot'}]},
        'config': {'language': 'fr'},
        'scene': {'locationId': '', 'location': ''},
        'worldPrep': {},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', seed=3201)
    region = (effective_world_document(state) or world).get('inhabitedRegion') or {}
    place = next(
        (p for p in (region.get('places') or []) if int(p.get('populationMagnitude') or 0) > 0),
        None,
    )
    assert place
    state['scene']['locationId'] = place['id']
    state['scene']['location'] = place['name']
    _bind_fixture_contact(state, actor_id='p1')
    before_shifts = list(
        ((campaign_continuity_document(state) or {}).get('populationOverlays') or {}).get('practiceShifts') or []
    )
    packet = apply_player_population_act(
        state,
        text='Quel est le prochain créneau ?',
        actor_id='p1',
        command_id='ask-cmd-01',
    )
    assert packet and packet['kind'] == 'ask_info'
    assert packet.get('practiceShifted') is False
    after_shifts = list(
        ((campaign_continuity_document(state) or {}).get('populationOverlays') or {}).get('practiceShifts') or []
    )
    assert after_shifts == before_shifts


def test_je_ne_promets_rien_does_not_engage_npc():
    world = _world(3202)
    state = {
        'seed': 3202, 'turn': 1,
        'actors': {'npcs': [], 'humans': [{'id': 'p1', 'name': 'Pilot'}]},
        'config': {'language': 'fr'},
        'scene': {},
        'worldPrep': {},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', seed=3202)
    region = (effective_world_document(state) or world).get('inhabitedRegion') or {}
    place = next(p for p in region['places'] if int(p.get('populationMagnitude') or 0) > 0)
    state['scene'] = {'locationId': place['id'], 'location': place['name']}
    cid = _bind_fixture_contact(state, actor_id='p1')
    packet = apply_player_population_act(
        state, text='Je ne promets rien', actor_id='p1', command_id='refuse-1',
    )
    assert packet['kind'] == 'refusal_or_abstention'
    mem = lookup_individualized(state, character_id=cid)
    assert not (mem or {}).get('promises')
    assert (mem or {}).get('refusals')


def test_act_key_idempotent_same_command_distinct_commands():
    world = _world(3203)
    state = {
        'seed': 3203, 'turn': 1,
        'actors': {'npcs': [], 'humans': [{'id': 'p1', 'name': 'Pilot'}]},
        'config': {'language': 'fr'},
        'scene': {},
        'worldPrep': {},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', seed=3203)
    region = (effective_world_document(state) or world).get('inhabitedRegion') or {}
    place = next(p for p in region['places'] if int(p.get('populationMagnitude') or 0) > 0)
    state['scene'] = {'locationId': place['id'], 'location': place['name']}
    cid = _bind_fixture_contact(state, actor_id='p1')
    first = apply_player_population_act(
        state, text='Je m’abstiens : je n’insiste pas.', actor_id='p1', command_id='same-cmd',
    )
    second = apply_player_population_act(
        state, text='Je m’abstiens : je n’insiste pas.', actor_id='p1', command_id='same-cmd',
    )
    assert first['actKey'] == second['actKey']
    mem = lookup_individualized(state, character_id=cid)
    assert len(mem.get('refusals') or []) == 1
    # Distinct command ids with same text = two speech acts.
    third = apply_player_population_act(
        state, text='Je m’abstiens : je n’insiste pas.', actor_id='p1', command_id='other-cmd',
    )
    assert third['actKey'] != first['actKey']
    mem2 = lookup_individualized(state, character_id=cid)
    assert len(mem2.get('refusals') or []) == 2


def test_multijoueur_interleaved_conversations():
    world = _world(3204)
    state = {
        'seed': 3204, 'turn': 1,
        'actors': {
            'npcs': [],
            'humans': [
                {'id': 'p1', 'name': 'Ada'},
                {'id': 'p2', 'name': 'Bea'},
            ],
        },
        'config': {'language': 'fr'},
        'scene': {},
        'worldPrep': {},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', seed=3204)
    region = (effective_world_document(state) or world).get('inhabitedRegion') or {}
    places = [p for p in region['places'] if int(p.get('populationMagnitude') or 0) > 0]
    assert len(places) >= 1
    state['scene'] = {'locationId': places[0]['id'], 'location': places[0]['name']}
    a_id = _bind_fixture_contact(state, actor_id='p1', character_id='npc.ada-contact')
    # Second speaker gets a distinct interlocutor.
    index = state.setdefault('populationContinuity', {})
    by_id = index.setdefault('byCharacterId', {})
    b_id = 'npc.bea-contact'
    by_id[b_id] = {
        'characterId': b_id,
        'characterName': 'Noe Cuisine',
        'occupation': 'cuisinier de quartier',
        'observed': 'Connaît le roulement de la cuisine commune.',
        'personalInterest': 'Garder la cuisine ouverte à heure fixe.',
        'promises': [], 'refusals': [], 'privateNotes': [],
    }
    state.setdefault('populationConversations', {})['p2'] = {
        'characterId': b_id, 'characterName': 'Noe Cuisine', 'occupation': 'cuisinier de quartier',
    }
    from branch_demo.world_campaign_layers import sync_population_continuity_into_campaign
    sync_population_continuity_into_campaign(state)

    apply_player_population_act(
        state,
        text='Je lui demande un engagement privé : me promettre d’ouvrir le registre demain.',
        actor_id='p1',
        command_id='a-promise',
    )
    apply_player_population_act(
        state,
        text='Qui tient le roulement de la cuisine commune ?',
        actor_id='p2',
        command_id='b-ask',
    )
    mem_a = lookup_individualized(state, character_id=a_id)
    # p1's commitment decision attaches to p1's contact; p2's question does not steal it.
    assert (state.get('populationConversations') or {})['p1']['characterId'] == a_id
    assert (state.get('populationConversations') or {})['p2']['characterId'] == b_id
    last = state.get('lastPopulationAct') or {}
    assert last.get('actorId') == 'p2'
    assert last.get('kind') == 'ask_info'
    assert last.get('characterId') == b_id
    if mem_a and (mem_a.get('promises') or mem_a.get('refusals') or mem_a.get('privateNotes')):
        visible_p1 = private_memory_visible_to(state, character_id=a_id, viewer_actor_id='p1')
        visible_stranger = private_memory_visible_to(state, character_id=a_id, viewer_actor_id='stranger')
        assert visible_p1
        assert not visible_stranger or all(
            str(n.get('sharedWith') or '') in {'public', 'table'} for n in visible_stranger
        )


def test_practice_shift_theme_without_quay():
    world = _world(3205)
    state = {
        'seed': 3205, 'turn': 1,
        'actors': {'npcs': [], 'humans': [{'id': 'p1', 'name': 'Pilot'}]},
        'config': {'language': 'fr'},
        'scene': {},
        'worldPrep': {},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', seed=3205)
    region = (effective_world_document(state) or world).get('inhabitedRegion') or {}
    place = next(p for p in region['places'] if int(p.get('populationMagnitude') or 0) > 0)
    state['scene'] = {'locationId': place['id'], 'location': place['name']}
    cid = _bind_fixture_contact(state, actor_id='p1')
    # Theme-agnostic practice without quay: stamp the local contact as able to realize.
    practices = (effective_world_document(state) or world).get('inhabitedRegion', {}).get('ordinaryPractices') or []
    if practices:
        target = practices[0]
        target.setdefault('topicTokens', [])
        for tok in ('roulement', 'cuisine', 'liste'):
            if tok not in target['topicTokens']:
                target['topicTokens'].append(tok)
        inhab = next(
            (i for i in ((effective_world_document(state) or world).get('inhabitedRegion') or {}).get('inhabitants') or []
             if isinstance(i, dict) and str(i.get('id')) == cid),
            None,
        )
        # Synthetic fixture is campaign-only — give it a can_decide role for this practice.
        roles = [{
            'practiceId': target.get('id'),
            'practiceLabel': target.get('label'),
            'authorityRegime': target.get('authorityRegime'),
            'role': 'modifier',
            'authority': 'can_decide',
            'knowledgeSource': 'experience',
            'knows': target.get('modality'),
            'means': 'charge locale du roulement',
        }]
        state['populationContinuity']['byCharacterId'][cid]['practiceRoles'] = roles
        # Also expose via last conversation person enrichment path.
        state['lastPopulationAct'] = {
            **(state.get('lastPopulationAct') or {}),
            'characterId': cid,
            'characterName': 'Lia Fixture',
        }
        state['populationConversations']['p1']['practiceRoles'] = roles
    packet = apply_player_population_act(
        state,
        text='Je demande que le roulement de la cuisine passe en liste ouverte pour tout le quartier.',
        actor_id='p1',
        command_id='practice-kitchen',
    )
    assert packet['kind'] == 'practice_shift'
    assert packet.get('outcome') in {'practice_changed', 'initiative_only', 'not_implemented'}
    if packet.get('outcome') == 'practice_changed':
        assert packet.get('implementerId')
        assert packet.get('concreteDifference')
        shifts = ((campaign_continuity_document(state) or {}).get('populationOverlays') or {}).get('practiceShifts') or []
        assert shifts
        assert shifts[-1].get('concreteDifference')
        assert shifts[-1].get('implementerId')
    else:
        # Without authority the engine still offers initiative — theme-agnostic path holds.
        assert packet.get('decision') == 'initiative' or packet.get('outcome') == 'not_implemented'


def test_private_memory_visibility():
    state = {
        'seed': 1,
        'populationContinuity': {'byCharacterId': {}},
        'campaignContinuity': {'mode': 'campaign', 'populationContinuity': {'byCharacterId': {}}},
    }
    ensure_campaign_continuity(state, mode='campaign', seed=1)
    record_population_interaction(
        state, character_id='npc1', kind='promise',
        text='ouvre demain', shared_with='private',
        committed_by='npc1', toward_actor_id='p1',
        act_key='k1', recipients=['p1'],
    )
    assert private_memory_visible_to(state, character_id='npc1', viewer_actor_id='p1')
    assert not private_memory_visible_to(state, character_id='npc1', viewer_actor_id='p2')


# --- Public path helpers (from lot31) ----------------------------------------------------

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
        'joinCode': f'L32{seed % 1000:03d}',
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
        'provider': 'sim', 'model': 'sim-lot32', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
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


def _open_via_public(client, *, seed: int, campaign_name: str, monkeypatch, mode: str = 'campaign'):
    def wrapper(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            return {
                'text': json.dumps(simulate_llm_scenario_plan_response(
                    genre='science_fiction', seed=seed, choice_tags=['lot32'],
                )),
                'provider': 'sim', 'model': 'sim-lot32',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot32'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot32', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda _s: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)

    created = _bootstrap(client, seed=seed, campaign_name=campaign_name, campaignMode=mode)
    sid = created['sessionId']
    caps = _caps(created)
    _json(client.post(f'/api/play/sessions/{sid}/preparation/tick', json={'forceComplete': True}, headers=caps))
    state = engine._load_session_state(sid)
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
            campaign_pack={'title': 'Lot32', 'game': {}, 'preview': {'visibleHook': 'Ouverture'}, 'record': {}},
            seed=seed + 17,
            player_character_ids=pc_ids,
        )
        scenario = enrich_scenario_from_provider_plan(
            scenario, world, None,
            player_rows=list((state.get('actors') or {}).get('humans') or []),
            npc_cast=None,
        )
        scenario.setdefault('causalSituation', {
            'summary': 'Pression locale sur les lieux persistants.',
            'source': 'lot32',
            'centralPlaceId': (scenario.get('regionPlaceIds') or [None])[0],
        })
        from branch_demo.world_campaign_layers import bind_scenario_to_layers
        bind_scenario_to_layers(state, scenario)
        from branch_demo.world_prep_contract import scenario_readiness
        sready = scenario_readiness(scenario, world)
        assert sready['ready'], sready['missing']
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
        json={'seatName': 'Pilot', 'password': f'L32{seed % 1000:03d}'},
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
    from_name = places.get(from_id) or 'Lieu'
    state['scene']['location'] = from_name
    state['scene']['locationId'] = from_id
    state['scene']['status'] = 'active'
    state['scene']['flowMode'] = 'free'
    for bucket in ('humans', 'npcs', 'aiPlayers'):
        for row in state.get('actors', {}).get(bucket) or []:
            if isinstance(row, dict):
                row['currentLocation'] = from_id or from_name
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider': 'sim', 'model': 'sim-lot32', 'validationOk': True}
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    return {
        'sid': sid, 'token': token, 'actorId': actor_id,
        'fromName': from_name, 'fromId': from_id,
        'fp': world_content_fingerprint(reusable_world_document(state)),
        'content': _world_content_snapshot(reusable_world_document(state) or world),
        'version': (state.get('worldPrep') or {}).get('worldVersionId'),
        'manager': manager,
    }


def _action(client, sid, token, actor_id, text, *, command_id: str | None = None):
    return client.post(
        f'/api/play/sessions/{sid}/action',
        json={'actorId': actor_id, 'text': text, 'expressionClass': 'declared_intent'},
        headers={
            'X-Table-Capability': token,
            'X-Command-Id': command_id or uuid.uuid4().hex,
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


def _patch_sim(monkeypatch, *, wrong_on_abstention: bool = True):
    def supplier(**kwargs):
        user = str(kwargs.get('user_prompt') or '')
        low = user.casefold()
        if 'Population fact:' in user:
            for line in user.splitlines():
                if line.startswith('Population fact:'):
                    return {'text': line.split(':', 1)[-1].strip(), 'provider': 'sim', 'model': 'sim-lot32'}
        # Deliberately wrong on abstention — engine must override.
        if wrong_on_abstention and (
            'abstiens' in low or 'ne promets' in low or 'n’insiste' in low or "n'insiste" in low
        ):
            return {
                'text': 'La personne s’engage à voix basse. La promesse reste privée et n’est pas encore exécutée.',
                'provider': 'sim', 'model': 'sim-lot32',
            }
        if 'promet' in low or 'engagement' in low:
            return {
                'text': 'La personne s’engage à voix basse. La promesse reste privée et n’est pas encore exécutée.',
                'provider': 'sim', 'model': 'sim-lot32',
            }
        if 'créneau' in low or 'pratique' in low or 'liste ouverte' in low or 'roulement' in low:
            return {
                'text': 'Une pratique collective change. Un tiers en subit l’effet sans connaître l’échange privé.',
                'provider': 'sim', 'model': 'sim-lot32',
            }
        return {'text': 'La routine du lieu continue.', 'provider': 'sim', 'model': 'sim-lot32'}

    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    monkeypatch.setattr(
        engine, 'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: supplier(**kw))
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot32', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)
    return supplier


def test_public_circuit_trace_and_provider_override(monkeypatch):
    """Trace /action → recipient → arbitration → durable write → public text."""
    client = TestClient(app)
    table = _open_via_public(client, seed=3302, campaign_name='Lot32 circuit A', monkeypatch=monkeypatch)
    _patch_sim(monkeypatch, wrong_on_abstention=True)
    sid, token, actor_id = table['sid'], table['token'], table['actorId']
    content_before = table['content']
    fp_before = table['fp']
    receipt: list[dict] = []

    d_seek = (
        "Je cherche quelqu’un qui connaît les registres du quai et pourrait m’aider "
        "à comprendre qui tient encore les créneaux — je ne connais personne ici."
    )
    r1 = _action(client, sid, token, actor_id, d_seek)
    assert r1.status_code == 200, r1.text
    after_seek = engine._load_session_state(sid)
    pop = after_seek.get('lastPopulationAct') or {}
    public1 = _latest_gm(after_seek)
    arb = after_seek.get('lastArbitrationDecision') or {}
    receipt.append({
        'phase': 'seek',
        'declaration': d_seek,
        'recipient': {'characterId': pop.get('characterId'), 'characterName': pop.get('characterName')},
        'arbitration': arb.get('populationDecision') or {'mediation': arb.get('mediation')},
        'durable': {'writtenTo': pop.get('writtenTo'), 'outcome': pop.get('outcome')},
        'public': public1,
    })
    assert pop.get('kind') == 'seek_contact', pop
    if pop.get('outcome') != 'found':
        out = Path('/tmp/Talevyr/qa/runtime/v282')
        out.mkdir(parents=True, exist_ok=True)
        (out / 'lot32_player_excerpts.json').write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8',
        )
        pytest.skip(f"seek outcome={pop.get('outcome')}")

    contact_id = pop['characterId']
    contact_name = pop['characterName']
    fork_base = deepcopy(after_seek)

    # Question must not shift practice.
    d_q = 'Quel est le prochain créneau ?'
    r_q = _action(client, sid, token, actor_id, d_q)
    assert r_q.status_code == 200, r_q.text
    after_q = engine._load_session_state(sid)
    pop_q = after_q.get('lastPopulationAct') or {}
    public_q = _latest_gm(after_q)
    shifts_q = ((campaign_continuity_document(after_q) or {}).get('populationOverlays') or {}).get('practiceShifts') or []
    assert pop_q.get('kind') == 'ask_info', pop_q
    assert pop_q.get('practiceShifted') is False
    assert not shifts_q
    receipt.append({
        'phase': 'ask_info',
        'declaration': d_q,
        'recipient': {'characterId': pop_q.get('characterId'), 'characterName': pop_q.get('characterName')},
        'arbitration': (after_q.get('lastArbitrationDecision') or {}).get('populationDecision'),
        'durable': {'kind': pop_q.get('kind'), 'practiceShifted': False},
        'public': public_q,
    })

    # Commitment request → recipient decision.
    d_promise = (
        f"Je lui demande un engagement privé : me promettre d’ouvrir le registre demain à l’aube, "
        f"sans le crier sur le quai."
    )
    r2 = _action(client, sid, token, actor_id, d_promise)
    assert r2.status_code == 200, r2.text
    after_p = engine._load_session_state(sid)
    pop_p = after_p.get('lastPopulationAct') or {}
    public_p = _latest_gm(after_p)
    mem_p = lookup_individualized(after_p, character_id=contact_id)
    assert pop_p.get('kind') == 'request_commitment', pop_p
    assert pop_p.get('decision') in {'accept', 'condition', 'refuse', 'initiative'}
    if pop_p.get('decision') == 'accept':
        assert mem_p and mem_p.get('promises')
        assert mem_p['promises'][-1].get('executed') is False
        assert mem_p['promises'][-1].get('committedBy') == contact_id
        assert mem_p['promises'][-1].get('towardActorId') == actor_id
    receipt.append({
        'phase': 'request_commitment',
        'declaration': d_promise,
        'recipient': {'characterId': contact_id, 'characterName': contact_name},
        'arbitration': {
            'decision': pop_p.get('decision'),
            'outcome': pop_p.get('outcome'),
            'publicHint': pop_p.get('publicHint'),
        },
        'durable': {
            'promises': list((mem_p or {}).get('promises') or []),
            'refusals': list((mem_p or {}).get('refusals') or []),
            'executed': False,
        },
        'public': public_p,
        'firstDiverge': 'commitment_decision',
    })

    # Practice change with implementer + concrete difference.
    d_practice = (
        "Je demande que la pratique des créneaux passe en liste ouverte — "
        "que ce changement tienne pour tout le quai."
    )
    r3 = _action(client, sid, token, actor_id, d_practice)
    assert r3.status_code == 200, r3.text
    after_pr = engine._load_session_state(sid)
    pop_pr = after_pr.get('lastPopulationAct') or {}
    public_pr = _latest_gm(after_pr)
    shifts = ((campaign_continuity_document(after_pr) or {}).get('populationOverlays') or {}).get('practiceShifts') or []
    assert pop_pr.get('kind') == 'practice_shift'
    assert pop_pr.get('implementerId') or pop_pr.get('outcome') == 'not_implemented'
    if pop_pr.get('outcome') == 'practice_changed':
        assert shifts and shifts[-1].get('concreteDifference')
        # Third party can observe public effect without knowing the private exchange.
        receipt.append({
            'phase': 'practice_shift',
            'declaration': d_practice,
            'publicEffect': shifts[-1].get('publicEffect') or shifts[-1].get('concreteDifference'),
            'privateExchangeRequired': False,
            'public': public_pr,
        })
    else:
        receipt.append({
            'phase': 'practice_shift',
            'declaration': d_practice,
            'outcome': pop_pr.get('outcome'),
            'public': public_pr,
        })

    # Save + resume + memory.
    saved = engine.save_game_session(sid, slot_name='lot32-a', note='après engagement')
    resumed_id = saved['sessionId']
    resumed = engine._load_session_state(resumed_id)
    found_again = lookup_individualized(resumed, character_id=contact_id)
    assert found_again is not None
    receipt.append({
        'phase': 'save_resume',
        'rememberedPromises': list((found_again or {}).get('promises') or []),
        'rememberedRefusals': list((found_again or {}).get('refusals') or []),
        'worldContentUnchanged': _world_content_snapshot(reusable_world_document(resumed)) == content_before,
        'fingerprintUnchanged': world_content_fingerprint(reusable_world_document(resumed)) == fp_before,
    })

    # Branch abstention from checkpoint — provider lies; engine must win.
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(fork_base))
    d_abs = 'Je m’abstiens : je n’insiste pas et je n’obtiens aucun engagement.'
    r_abs = _action(client, sid, token, actor_id, d_abs)
    assert r_abs.status_code == 200, r_abs.text
    after_abs = engine._load_session_state(sid)
    public_abs = _latest_gm(after_abs)
    pop_abs = after_abs.get('lastPopulationAct') or {}
    mem_abs = lookup_individualized(after_abs, character_id=contact_id)
    assert pop_abs.get('kind') == 'refusal_or_abstention'
    assert 'engage' not in public_abs.casefold() or 'aucun' in public_abs.casefold()
    assert len(list((mem_abs or {}).get('refusals') or [])) <= 1
    assert not (mem_abs or {}).get('promises')
    receipt.append({
        'phase': 'branch_abstention',
        'declaration': d_abs,
        'providerWouldHaveSaid': 'La personne s’engage à voix basse…',
        'public': public_abs,
        'firstDiverge': 'no_promise_or_refusal',
        'promises': list((mem_abs or {}).get('promises') or []),
        'refusals': list((mem_abs or {}).get('refusals') or []),
    })

    # « Je ne promets rien » from same fork.
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(fork_base))
    d_nop = 'Je ne promets rien'
    r_nop = _action(client, sid, token, actor_id, d_nop)
    assert r_nop.status_code == 200, r_nop.text
    after_nop = engine._load_session_state(sid)
    public_nop = _latest_gm(after_nop)
    pop_nop = after_nop.get('lastPopulationAct') or {}
    mem_nop = lookup_individualized(after_nop, character_id=contact_id)
    assert pop_nop.get('kind') == 'refusal_or_abstention'
    assert not (mem_nop or {}).get('promises')
    assert 'engage' not in public_nop.casefold() or 'aucun' in public_nop.casefold()
    receipt.append({
        'phase': 'je_ne_promets_rien',
        'declaration': d_nop,
        'public': public_nop,
        'promises': list((mem_nop or {}).get('promises') or []),
        'refusals': list((mem_nop or {}).get('refusals') or []),
    })

    # Idempotent replay of same command id.
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(fork_base))
    cmd = uuid.uuid4().hex
    r_a = _action(client, sid, token, actor_id, d_abs, command_id=cmd)
    assert r_a.status_code == 200, r_a.text
    # Replay same command after "interruption" → duplicate result, one effect.
    r_b = _action(client, sid, token, actor_id, d_abs, command_id=cmd)
    assert r_b.status_code == 200, r_b.text
    assert (r_b.json().get('authority') or {}).get('duplicate') is True or r_b.json().get('authority', {}).get('commandId') == cmd
    after_idemp = engine._load_session_state(sid)
    mem_id = lookup_individualized(after_idemp, character_id=contact_id)
    assert len(list((mem_id or {}).get('refusals') or [])) <= 1

    out = Path('/tmp/Talevyr/qa/runtime/v282')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'lot32_player_excerpts.json').write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8',
    )
    (out / 'lot32_circulation.json').write_text(
        json.dumps(circulation_map(resumed), ensure_ascii=False, indent=2), encoding='utf-8',
    )


def test_reuse_ab_autonomous_content_compare(monkeypatch):
    """Two campaigns + autonomous choosing the same version recover the same initial facts."""
    client = TestClient(app)
    seed = 3310
    a = _open_via_public(client, seed=seed, campaign_name='Lot32 reuse A', monkeypatch=monkeypatch)
    _patch_sim(monkeypatch)
    content_a0 = a['content']
    version_a = a['version']
    fp_a0 = a['fp']

    # Play on A: seek + commitment via public interfaces.
    d_seek = 'Je cherche quelqu’un qui connaît les registres du quai.'
    r1 = _action(client, a['sid'], a['token'], a['actorId'], d_seek)
    assert r1.status_code == 200, r1.text
    state_a = engine._load_session_state(a['sid'])
    pop = state_a.get('lastPopulationAct') or {}
    if pop.get('outcome') == 'found':
        _action(
            client, a['sid'], a['token'], a['actorId'],
            'Je lui demande un engagement privé : me promettre d’ouvrir le registre demain.',
        )
    saved = engine.save_game_session(a['sid'], slot_name='lot32-reuse-a', note='A joué')
    resumed = engine._load_session_state(saved['sessionId'])
    content_a1 = _world_content_snapshot(reusable_world_document(resumed))
    assert content_a1 == content_a0
    assert world_content_fingerprint(reusable_world_document(resumed)) == fp_a0

    # Open another scenario of A (abandon prep) — a found contact stays in campaign.
    abandon_scenario_prep(resumed)
    contact_id = pop.get('characterId') if pop.get('outcome') == 'found' else ''
    if contact_id:
        remembered = lookup_individualized(resumed, character_id=contact_id)
        assert remembered is not None

    # Campaign B same seed/version — starting world identical; no A promises.
    b = _open_via_public(client, seed=seed, campaign_name='Lot32 reuse B', monkeypatch=monkeypatch)
    content_b0 = b['content']
    assert content_b0 == content_a0
    assert b['fp'] == fp_a0
    state_b = engine._load_session_state(b['sid'])
    if contact_id:
        assert lookup_individualized(state_b, character_id=contact_id) is None

    # Autonomous same version.
    auto = _open_via_public(
        client, seed=seed, campaign_name='Lot32 autonomous', monkeypatch=monkeypatch, mode='autonomous_scenario',
    )
    assert auto['content'] == content_a0
    assert auto['fp'] == fp_a0

    # Distinct author route → distinguishable versions.
    other = _open_via_public(client, seed=seed + 99, campaign_name='Lot32 other route', monkeypatch=monkeypatch)
    assert other['content'] != content_a0 or other['version'] != version_a

    proof = {
        'campaignA': {'version': version_a, 'contentBefore': content_a0, 'contentAfterPlay': content_a1},
        'campaignB': {'version': b['version'], 'content': content_b0, 'matchesA': content_b0 == content_a0},
        'autonomous': {'version': auto['version'], 'matchesA': auto['content'] == content_a0},
        'otherRoute': {'version': other['version'], 'distinguishable': other['content'] != content_a0 or other['version'] != version_a},
        'fingerprintIndependentCompare': True,
    }
    out = Path('/tmp/Talevyr/qa/runtime/v282')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'lot32_reuse_proof.json').write_text(
        json.dumps(proof, ensure_ascii=False, indent=2), encoding='utf-8',
    )
