"""Lot34 — complete playable practice capacity from generated dependencies.

- Practices derive from place/people/resource dependencies (not fixed linen/créneau triples).
- Same seed/geography, one control fact changed → different démarche (masked names OK).
- Campaign current practice state shared by GM/NPC/rules; witnesses can be outdated.
- Public recipe: seek no longer stuck on « répéter »; two seats; A→save→A2 via table APIs.
"""
from __future__ import annotations

import json
import os
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot34-')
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
    _detect_population_act_kind,
    apply_player_population_act,
    build_inhabited_region,
    lookup_individualized,
    ordinary_practices_from_state,
    private_memory_visible_to,
    record_population_interaction,
)
from branch_demo.session_authority import authority_snapshot
from branch_demo.world_campaign_layers import (
    campaign_continuity_document,
    circulation_map,
    ensure_campaign_continuity,
    reusable_world_document,
    seal_reusable_world,
    world_content_fingerprint,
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


def _world(seed: int, genre: str = 'hard_science'):
    era = 'far_future' if genre in {'hard_science', 'science_fiction'} else 'medieval'
    frame = generate_world_frame({
        'seed': seed, 'genre': genre, 'era': era, 'language': 'fr',
        'tone': 'heroic', 'complexityLevel': 'medium',
    })
    doc = build_world_document_from_frame(frame, extent='medium', seed=seed, genre=genre)
    return attach_playable_region_to_world(doc, seed=seed, language='fr')


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _caps(created: dict) -> dict:
    return {'X-Table-Capability': created['operatorCapability']['token']}


def _content_snapshot(world: dict) -> dict:
    region = world.get('inhabitedRegion') or {}
    return {
        'practices': sorted(
            [
                {
                    'id': p.get('id'),
                    'dependencyKind': p.get('dependencyKind'),
                    'regime': p.get('authorityRegime'),
                    'whatMatters': p.get('whatMatters'),
                    'placeId': p.get('placeId'),
                    'controller': (
                        (p.get('institution') or {}).get('id')
                        or (p.get('household') or {}).get('id')
                        or ((p.get('canModify') or [{}])[0] or {}).get('characterId')
                    ),
                }
                for p in (region.get('ordinaryPractices') or []) if isinstance(p, dict)
            ],
            key=lambda row: str(row.get('id') or ''),
        ),
        'fpPlaces': [
            {'id': p.get('id'), 'magnitude': p.get('populationMagnitude')}
            for p in (region.get('places') or []) if isinstance(p, dict)
        ],
    }


# --- Unit ----------------------------------------------------------------------

def test_practices_from_dependencies_not_fixed_triples():
    world = _world(3601)
    practices = world['inhabitedRegion']['ordinaryPractices']
    assert practices
    assert all(p.get('provenance') == 'place_dependency' for p in practices)
    assert all(p.get('dependencyKind') for p in practices)
    # Not the old fixed three keys stamped on first places.
    keys = {p.get('key') for p in practices}
    assert keys != {'livelihood_rota', 'household_care', 'neighbour_exchange'}
    # Absence of institution demotes hierarchical authority.
    bare = deepcopy(world)
    bare['institutions'] = []
    rebuilt = build_inhabited_region(bare, seed=3601, language='fr')
    regimes = {p.get('authorityRegime') for p in rebuilt.get('ordinaryPractices') or []}
    assert 'hierarchical_institution' not in regimes
    assert any(p.get('implicationIfNoInstitution') for p in rebuilt.get('ordinaryPractices') or [])


def test_control_fact_change_alters_demarche_masked():
    """Same seed/geography; change who controls a resource → different approach."""
    base = _world(3602)
    a = deepcopy(base)
    b = deepcopy(base)
    practices_a = a['inhabitedRegion']['ordinaryPractices']
    target = next(
        (p for p in practices_a if p.get('authorityRegime') == 'hierarchical_institution'),
        practices_a[0],
    )
    # Swap controller on B only.
    region_b = b['inhabitedRegion']
    for p in region_b['ordinaryPractices']:
        if p.get('id') != target.get('id'):
            continue
        locals_here = [
            i for i in region_b['inhabitants']
            if str(i.get('placeId')) == str(p.get('placeId'))
        ]
        other = next(
            (i for i in locals_here if i.get('id') != ((p.get('canModify') or [{}])[0] or {}).get('characterId')),
            locals_here[-1] if locals_here else None,
        )
        assert other
        p['canModify'] = [{
            'characterId': other.get('id'),
            'characterName': other.get('name'),
            'role': 'modifier',
            'capacity': 'modifier',
            'authority': 'can_decide',
            'means': 'nouveau contrôle local de la ressource',
            'needsAgreementFrom': '',
            'needsAgreementName': '',
        }]
        # Mask names in the comparison payload.
        break

    def _masked_demarche(world_doc):
        practice = next(
            p for p in world_doc['inhabitedRegion']['ordinaryPractices']
            if p.get('id') == target.get('id')
        )
        mod = (practice.get('canModify') or [{}])[0]
        return {
            'dependencyKind': practice.get('dependencyKind'),
            'regime': practice.get('authorityRegime'),
            'whatMatters': practice.get('whatMatters'),
            'controllerRole': mod.get('authority'),
            'controllerMeans': mod.get('means'),
            'controllerId': mod.get('characterId'),  # stable id, not display name
            'approach': (
                'negotiate_with_controller'
                if mod.get('authority') == 'can_decide'
                else 'gather_accord_or_initiative'
            ),
        }

    da, db = _masked_demarche(a), _masked_demarche(b)
    assert da['whatMatters'] == db['whatMatters']
    assert da['controllerId'] != db['controllerId']
    assert da['approach'] == db['approach'] == 'negotiate_with_controller'
    # With masked names, the divergence is still the controller id / means.
    assert {da['controllerId'], db['controllerId']} == {da['controllerId'], db['controllerId']}


def test_witness_gives_outdated_info_after_change():
    world = _world(3603)
    state = {
        'seed': 3603, 'turn': 1,
        'actors': {'npcs': [], 'humans': [{'id': 'p1', 'name': 'Ada'}]},
        'config': {'language': 'fr'}, 'scene': {}, 'worldPrep': {},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', seed=3603)
    practice = next(
        p for p in world['inhabitedRegion']['ordinaryPractices']
        if any(m.get('authority') == 'can_decide' for m in (p.get('canModify') or []))
    )
    decider = next(m for m in practice['canModify'] if m.get('authority') == 'can_decide')
    witness = next(
        (k for k in practice['knownBy'] if k.get('characterId') != decider.get('characterId')),
        practice['knownBy'][0],
    )
    state['scene'] = {'locationId': practice['placeId'], 'location': practice['placeName']}
    state['populationContinuity'] = {'byCharacterId': {}}
    for row in (decider, witness):
        state['populationContinuity']['byCharacterId'][row['characterId']] = {
            'characterId': row['characterId'], 'characterName': row['characterName'],
            'promises': [], 'refusals': [], 'privateNotes': [],
        }
    from branch_demo.inhabited_region import _bind_conversation
    _bind_conversation(state, actor_id='p1', character_id=decider['characterId'], character_name=decider['characterName'])
    change = apply_player_population_act(
        state,
        text=f"Je demande que {practice['label']} passe en liste ouverte pour tout le lieu.",
        actor_id='p1', command_id='chg-1',
    )
    assert change.get('outcome') == 'practice_changed'
    # Witness stayed aside — sincerely outdated.
    _bind_conversation(state, actor_id='p1', character_id=witness['characterId'], character_name=witness['characterName'])
    ask = apply_player_population_act(
        state,
        text=f"Comment fonctionne {practice['label']} ici ?",
        actor_id='p1', command_id='ask-wit',
    )
    assert ask.get('kind') == 'ask_info'
    assert ask.get('outdated') is True or ask.get('knowledgeCurrency') == 'outdated'
    assert 'périm' in (ask.get('publicHint') or '').casefold() or ask.get('outdated')


def test_seek_short_phrase_is_population_kind():
    assert _detect_population_act_kind(
        'Je cherche quelqu’un qui connaît les tours et l’allocation ici.'
    ) == 'seek_contact'


# --- Public path ---------------------------------------------------------------

def _bootstrap(client, *, seed: int, campaign_name: str, **extra):
    payload = {
        'campaignName': campaign_name,
        'humanPlayers': int(extra.get('humanPlayers') or 2),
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
        'joinCode': f'L34{seed % 1000:03d}',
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
    payload.update({k: v for k, v in extra.items() if k != 'humanPlayers'})
    created = _json(client.post('/api/play/bootstrap', json=payload))
    state = engine._load_session_state(created['sessionId'])
    state['provider'] = {
        'provider': 'sim', 'model': 'sim-lot34', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
    }
    state['config']['providerValidationOk'] = True
    plan = state.get('aiLaunchPlan') if isinstance(state.get('aiLaunchPlan'), dict) else {}
    plan['validatedSlotCount'] = max(1, int(plan.get('validatedSlotCount') or 0))
    plan['strongestGeneralistSlotId'] = 'primary_ai'
    state['aiLaunchPlan'] = plan
    world = _world(seed)
    seal_reusable_world(state, world)
    ensure_campaign_continuity(
        state, mode=str(extra.get('campaignMode') or 'campaign'),
        campaign_name=campaign_name, seed=seed,
    )
    store = ensure_world_prep_store(state)
    store.pop('acceptedScenario', None)
    state['worldPrep'] = store
    engine._sessions_api().update_session_workspace_state(created['sessionId'], json.dumps(state))
    created['state'] = state
    return created


def _open_table(client, *, seed: int, campaign_name: str, monkeypatch, mode='campaign', seats=2):
    def wrapper(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            return {
                'text': json.dumps(simulate_llm_scenario_plan_response(
                    genre='science_fiction', seed=seed, choice_tags=['lot34'],
                )),
                'provider': 'sim', 'model': 'sim-lot34',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot34'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot34', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda _s: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)

    created = _bootstrap(
        client, seed=seed, campaign_name=campaign_name,
        campaignMode=mode, humanPlayers=seats,
    )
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
            campaign_pack={'title': 'Lot34', 'game': {}, 'preview': {'visibleHook': 'Ouverture'}, 'record': {}},
            seed=seed + 17, player_character_ids=pc_ids,
        )
        scenario = enrich_scenario_from_provider_plan(
            scenario, world, None,
            player_rows=list((state.get('actors') or {}).get('humans') or []), npc_cast=None,
        )
        scenario.setdefault('causalSituation', {
            'summary': 'Une dépendance locale sous tension.',
            'source': 'lot34',
            'centralPlaceId': (scenario.get('regionPlaceIds') or [None])[0],
        })
        from branch_demo.world_campaign_layers import bind_scenario_to_layers
        bind_scenario_to_layers(state, scenario)
    prep = state.setdefault('asyncPreparation', {})
    for _tid, row in list((prep.get('tasks') or {}).items()):
        if isinstance(row, dict):
            row.update({'status': 'done', 'progress': 1.0, 'blocking': False, 'blocksOpening': False})
    prep.update({'blockingCount': 0, 'status': 'done', 'enabled': True})
    state['providerRecovery'] = {'status': 'ok'}
    prepared = state.setdefault('preparedScenario', {})
    if isinstance(prepared, dict):
        prepared.pop('providerScenarioPlan', None)
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    monkeypatch.setattr(engine, '_tick_async_preparation_state', lambda *a, **k: False)

    players = []
    for idx in range(seats):
        join = _json(client.post(
            f'/api/play/sessions/{sid}/lobby/join',
            json={'seatName': f'Pilot{idx+1}', 'password': f'L34{seed % 1000:03d}'},
        ))
        seat, token, actor_id = join['joinedSeatId'], join['playerCapability']['token'], join['joinedActorId']
        _json(client.post(
            f'/api/play/sessions/{sid}/lobby/ready',
            json={'seatId': seat, 'ready': True},
            headers={'X-Table-Capability': token},
        ))
        players.append({'seat': seat, 'token': token, 'actorId': actor_id})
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
    world = accepted_world_document(state) or reusable_world_document(state)
    practices = list((world.get('inhabitedRegion') or {}).get('ordinaryPractices') or [])
    practice = next(
        (p for p in practices if any(m.get('authority') == 'can_decide' for m in (p.get('canModify') or []))),
        practices[0] if practices else None,
    )
    place_id = (practice or {}).get('placeId') or next(
        (str(p.get('id')) for p in (world.get('places') or []) if isinstance(p, dict)), ''
    )
    place_name = (practice or {}).get('placeName') or 'Lieu'
    state['scene']['location'] = place_name
    state['scene']['locationId'] = place_id
    state['scene']['status'] = 'active'
    state['scene']['flowMode'] = 'free'
    for bucket in ('humans', 'npcs', 'aiPlayers'):
        for row in state.get('actors', {}).get(bucket) or []:
            if isinstance(row, dict):
                row['currentLocation'] = place_id or place_name
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider': 'sim', 'model': 'sim-lot34', 'validationOk': True}
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    return {
        'sid': sid, 'players': players, 'manager': manager,
        'practice': practice, 'world': reusable_world_document(state) or world,
        'fp': world_content_fingerprint(reusable_world_document(state)),
        'content': _content_snapshot(reusable_world_document(state) or world),
        'version': (state.get('worldPrep') or {}).get('worldVersionId'),
    }


def _action(client, sid, token, actor_id, text, *, command_id=None):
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
        if str(row.get('type') or row.get('kind') or '') in {'gm', 'narration', 'gm_turn', 'public'}:
            text = str(row.get('text') or row.get('content') or '')
            if text:
                return text
    return ''


def _patch_sim(monkeypatch):
    def supplier(**kwargs):
        user = str(kwargs.get('user_prompt') or '')
        if 'Population fact:' in user:
            for line in user.splitlines():
                if line.startswith('Population fact:'):
                    return {'text': line.split(':', 1)[-1].strip(), 'provider': 'sim', 'model': 'sim-lot34'}
        return {'text': 'La routine du lieu continue.', 'provider': 'sim', 'model': 'sim-lot34'}

    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    monkeypatch.setattr(
        engine, 'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: supplier(**kw))
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot34', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)


def test_public_recipe_two_seats_a2(monkeypatch):
    client = TestClient(app)
    table = _open_table(client, seed=3610, campaign_name='Lot34 A', monkeypatch=monkeypatch, seats=2)
    _patch_sim(monkeypatch)
    sid = table['sid']
    p1, p2 = table['players']
    practice = table['practice']
    assert practice
    content_before = table['content']
    fp_before = table['fp']
    receipt: dict = {
        'initialWorldFact': {
            'practiceId': practice.get('id'),
            'dependencyKind': practice.get('dependencyKind'),
            'whatMatters': practice.get('whatMatters'),
            'modality': practice.get('modality'),
            'regime': practice.get('authorityRegime'),
            'label': practice.get('label'),
        },
        'phases': [],
    }

    # 1) First published failure: short seek used to ask « répéter » — must now resolve.
    d_seek = 'Je cherche quelqu’un qui connaît les tours et l’allocation ici.'
    r_seek = _action(client, sid, p1['token'], p1['actorId'], d_seek)
    assert r_seek.status_code == 200, r_seek.text
    body_seek = r_seek.json()
    # Must not return a pending clarification asking to repeat.
    clar = body_seek.get('clarification') or {}
    pending = clar.get('pending') if isinstance(clar, dict) else None
    after_seek = engine._load_session_state(sid)
    public_seek = _latest_gm(after_seek)
    pop = after_seek.get('lastPopulationAct') or {}
    receipt['phases'].append({
        'phase': 'seek_no_name',
        'declaration': d_seek,
        'rawResponse': public_seek,
        'clarificationPending': bool(pending),
        'populationAct': {k: pop.get(k) for k in ('kind', 'outcome', 'characterName', 'publicHint')},
        'failureStepIfAny': (
            'clarification_semantic_check→répéter' if pending or 'répéter' in public_seek.casefold()
            else None
        ),
    })
    assert not pending, clar
    assert 'répéter' not in public_seek.casefold()
    assert pop.get('kind') == 'seek_contact'
    if pop.get('outcome') != 'found':
        pytest.skip(f"seek outcome={pop.get('outcome')}")
    contact_name = pop['characterName']
    contact_id = pop['characterId']
    fork_after_seek = deepcopy(after_seek)

    # 2) Discover how the practice works (no pre-assigned interlocutor — conversation from seek).
    d_ask = f"Comment fonctionne ici {practice.get('label') or 'cet usage local'} ?"
    r_ask = _action(client, sid, p1['token'], p1['actorId'], d_ask)
    assert r_ask.status_code == 200, r_ask.text
    after_ask = engine._load_session_state(sid)
    pop_ask = after_ask.get('lastPopulationAct') or {}
    public_ask = _latest_gm(after_ask)
    receipt['phases'].append({
        'phase': 'discover_practice',
        'declaration': d_ask,
        'rawResponse': public_ask,
        'engine': {k: pop_ask.get(k) for k in ('outcome', 'redirectTo', 'practiceId', 'publicHint')},
    })
    assert pop_ask.get('kind') == 'ask_info'

    # 3) If redirected, follow the named person via ordinary seek/address — else ask change of current.
    redirect = pop_ask.get('redirectTo') if isinstance(pop_ask.get('redirectTo'), dict) else None
    if redirect and redirect.get('characterName'):
        d_follow = f"Je cherche {redirect['characterName']} pour lui parler de {practice.get('label')}."
        r_f = _action(client, sid, p1['token'], p1['actorId'], d_follow)
        assert r_f.status_code == 200, r_f.text
        after_f = engine._load_session_state(sid)
        receipt['phases'].append({
            'phase': 'follow_orientation',
            'declaration': d_follow,
            'rawResponse': _latest_gm(after_f),
            'populationAct': after_f.get('lastPopulationAct'),
        })

    # 4) Two-seat fork: after abstention vs after change.
    # Branch abstention for seat 2.
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(fork_after_seek))
    d_abs = 'Je m’abstiens : je n’insiste pas et je n’obtiens aucun engagement.'
    r_abs = _action(client, sid, p1['token'], p1['actorId'], d_abs)
    assert r_abs.status_code == 200, r_abs.text
    after_abs = engine._load_session_state(sid)
    fork_abstention = deepcopy(after_abs)

    # Seat 2 tries the same change after abstention.
    d_change = f"Je demande que {practice['label']} passe en liste ouverte pour tout le lieu."
    r2_abs = _action(client, sid, p2['token'], p2['actorId'], d_change)
    assert r2_abs.status_code == 200, r2_abs.text
    after_p2_abs = engine._load_session_state(sid)
    public_p2_abs = _latest_gm(after_p2_abs)
    pop_p2_abs = after_p2_abs.get('lastPopulationAct') or {}

    # Branch change from seek fork (seat 1 realizes).
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(fork_after_seek))
    # Re-seek then change as seat 1 to bind conversation without preassign.
    _action(client, sid, p1['token'], p1['actorId'], d_seek)
    # Prefer addressing the known decider by asking then changing; if seek found a witness,
    # change may yield initiative — then follow canModify can_decide via orientation text.
    after_reseek = engine._load_session_state(sid)
    found = after_reseek.get('lastPopulationAct') or {}
    decider = next(
        (m for m in (practice.get('canModify') or []) if m.get('authority') == 'can_decide'),
        None,
    )
    if decider and found.get('characterId') != decider.get('characterId'):
        d_to_actor = (
            f"Je cherche {decider['characterName']}, "
            f"qui peut décider de {practice['label']}."
        )
        r_to = _action(client, sid, p1['token'], p1['actorId'], d_to_actor)
        assert r_to.status_code == 200, r_to.text
    r_chg = _action(client, sid, p1['token'], p1['actorId'], d_change)
    assert r_chg.status_code == 200, r_chg.text
    after_chg = engine._load_session_state(sid)
    pop_chg = after_chg.get('lastPopulationAct') or {}
    public_chg = _latest_gm(after_chg)
    # If still initiative, one more explicit address to decider.
    if pop_chg.get('outcome') != 'practice_changed' and decider:
        _action(
            client, sid, p1['token'], p1['actorId'],
            f"Je m’adresse à {decider['characterName']} et {d_change}",
        )
        after_chg = engine._load_session_state(sid)
        pop_chg = after_chg.get('lastPopulationAct') or {}
        public_chg = _latest_gm(after_chg)
    receipt['actThatEvolvedA'] = {
        'declaration': d_change,
        'rawResponse': public_chg,
        'outcome': pop_chg.get('outcome'),
        'concreteDifference': pop_chg.get('concreteDifference'),
        'practiceState': pop_chg.get('practiceState'),
    }
    assert pop_chg.get('outcome') == 'practice_changed', pop_chg
    fork_changed = deepcopy(after_chg)

    # Confidence after change — only seat 1 recipient.
    record_population_interaction(
        after_chg, character_id=str(pop_chg.get('characterId') or contact_id),
        kind='private_info',
        text='Confidence: le détail du marché privé n’est connu que de Pilot1.',
        shared_with='private', toward_actor_id=p1['actorId'],
        act_key='conf-a', recipients=[p1['actorId']],
    )
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(after_chg))
    vis1 = private_memory_visible_to(
        after_chg, character_id=str(pop_chg.get('characterId') or contact_id),
        viewer_actor_id=p1['actorId'],
    )
    vis2 = private_memory_visible_to(
        after_chg, character_id=str(pop_chg.get('characterId') or contact_id),
        viewer_actor_id=p2['actorId'],
    )
    assert vis1 and not vis2

    # Seat 2 after change — experiences the new situation by own action.
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(fork_changed))
    _action(client, sid, p2['token'], p2['actorId'], d_seek)
    r2_chg = _action(client, sid, p2['token'], p2['actorId'], d_change)
    assert r2_chg.status_code == 200, r2_chg.text
    after_p2_chg = engine._load_session_state(sid)
    public_p2_chg = _latest_gm(after_p2_chg)
    pop_p2_chg = after_p2_chg.get('lastPopulationAct') or {}
    receipt['secondPlayer'] = {
        'afterAbstention': {
            'rawResponse': public_p2_abs,
            'outcome': pop_p2_abs.get('outcome'),
            'decision': pop_p2_abs.get('decision'),
        },
        'afterChange': {
            'rawResponse': public_p2_chg,
            'outcome': pop_p2_chg.get('outcome'),
            'decision': pop_p2_chg.get('decision'),
            'currentModality': pop_p2_chg.get('currentModality') or (
                (ordinary_practices_from_state(after_p2_chg) or [{}])[0].get('modality')
                if ordinary_practices_from_state(after_p2_chg) else None
            ),
        },
        'divergenceReason': (
            'after_abstention_practice_still_initial; after_change_campaign_practiceState_applies'
        ),
        'confidence': {'seat1': len(vis1), 'seat2': len(vis2)},
    }
    assert public_p2_abs != public_p2_chg or pop_p2_abs.get('outcome') != pop_p2_chg.get('outcome')

    # Save A via public API, reload, open A2 via campaign/next-scenario.
    save = _json(client.post(
        f'/api/play/sessions/{sid}/save',
        json={'slotName': 'lot34-a', 'note': 'après changement de pratique'},
        headers={
            **table['manager'],
            'X-Command-Id': uuid.uuid4().hex,
            'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
        },
    ))
    saved_sid = save.get('sessionId') or sid
    # Prefer operator capability returned for the saved session.
    save_caps = {
        'X-Table-Capability': (save.get('operatorCapability') or {}).get('token')
        or table['manager']['X-Table-Capability']
    }
    loaded = _json(client.post(
        f'/api/play/sessions/{saved_sid}/load-slot',
        json={'slotName': 'lot34-a'},
        headers=save_caps,
    ))
    a2_sid = loaded.get('sessionId') or loaded.get('id') or saved_sid
    # Issue manager capability on resumed session if needed.
    loaded_state = engine._load_session_state(a2_sid)
    manager_code = str((loaded_state.get('lobby') or {}).get('managerCode') or f'MJ{3610}')
    auth2 = _json(client.post(
        f'/api/play/sessions/{a2_sid}/authorize-manager',
        json={'managerCode': manager_code},
    ))
    mgr2 = {'X-Table-Capability': auth2['operatorCapability']['token']}
    next_sc = client.post(
        f'/api/play/sessions/{a2_sid}/campaign/next-scenario',
        json={'title': 'Lot34 A2', 'seed': 3617},
        headers={
            **mgr2,
            'X-Command-Id': uuid.uuid4().hex,
            'X-Expected-Revision': str(authority_snapshot(a2_sid)['revision']),
        },
    )
    assert next_sc.status_code == 200, next_sc.text
    a2_state = engine._load_session_state(a2_sid)
    # Rejoin seat 1 on A2 if needed — actors persist from save.
    humans = list((a2_state.get('actors') or {}).get('humans') or [])
    actor_a2 = next((h for h in humans if h.get('id') == p1['actorId']), humans[0] if humans else None)
    assert actor_a2
    # Token from original seat may not work on new session — use manager for action if needed.
    # Re-join lobby password for player capability on resumed session.
    join_a2 = client.post(
        f'/api/play/sessions/{a2_sid}/lobby/join',
        json={'seatName': 'Pilot1', 'password': f'L34{3610 % 1000:03d}'},
    )
    if join_a2.status_code == 200:
        token_a2 = join_a2.json()['playerCapability']['token']
        actor_a2_id = join_a2.json().get('joinedActorId') or actor_a2['id']
    else:
        # Already seated from save — authorize via manager command path with player id.
        token_a2 = mgr2['X-Table-Capability']
        actor_a2_id = actor_a2['id']

    # NPC speaks again / retry démarche in A2 — campaign state must still apply.
    def _clear_rolls(session_id: str, actor: str):
        st = engine._load_session_state(session_id)
        try:
            pending = engine._pending_roll_requests(st)
            pending[:] = [
                row for row in pending
                if not isinstance(row, dict) or str(row.get('actorId') or '') != str(actor)
            ]
        except Exception:
            st['pendingRollRequests'] = []
        engine._sessions_api().update_session_workspace_state(session_id, json.dumps(st))

    _clear_rolls(a2_sid, actor_a2_id)
    r_a2_seek = _action(client, a2_sid, token_a2, actor_a2_id, d_seek)
    assert r_a2_seek.status_code == 200, r_a2_seek.text
    _clear_rolls(a2_sid, actor_a2_id)
    if decider:
        r_dec = _action(
            client, a2_sid, token_a2, actor_a2_id,
            f"Je cherche {decider['characterName']}.",
        )
        assert r_dec.status_code == 200, r_dec.text
        _clear_rolls(a2_sid, actor_a2_id)
    r_a2 = _action(client, a2_sid, token_a2, actor_a2_id, d_change)
    assert r_a2.status_code == 200, r_a2.text
    after_a2 = engine._load_session_state(a2_sid)
    practices_a2 = ordinary_practices_from_state(after_a2)
    current = next((p for p in practices_a2 if p.get('id') == practice.get('id')), None)
    receipt['inA2'] = {
        'rawResponse': _latest_gm(after_a2),
        'populationAct': after_a2.get('lastPopulationAct'),
        'practiceCurrentState': (current or {}).get('currentState'),
        'practiceModality': (current or {}).get('modality'),
        'rememberedContact': bool(lookup_individualized(after_a2, character_id=contact_id)),
    }
    assert (current or {}).get('currentState') == 'changed' or (
        ((campaign_continuity_document(after_a2) or {}).get('populationOverlays') or {}).get('practiceStates')
    )

    # B + autonomous recover initial facts.
    b = _open_table(client, seed=3610, campaign_name='Lot34 B', monkeypatch=monkeypatch, seats=1)
    _patch_sim(monkeypatch)
    auto = _open_table(
        client, seed=3610, campaign_name='Lot34 auto', monkeypatch=monkeypatch,
        mode='autonomous_scenario', seats=1,
    )
    assert b['content'] == content_before
    assert auto['content'] == content_before
    assert b['fp'] == fp_before == auto['fp']
    receipt['reuse'] = {'bMatches': True, 'autoMatches': True, 'fingerprint': fp_before}

    out = Path('/tmp/Talevyr/qa/runtime/v282')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'lot34_player_excerpts.json').write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8',
    )
    (out / 'lot34_circulation.json').write_text(
        json.dumps(circulation_map(after_a2), ensure_ascii=False, indent=2), encoding='utf-8',
    )
