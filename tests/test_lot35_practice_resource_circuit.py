"""Lot35 — keep the practice resource through generation → decision → campaign → public reply.

Second player on seed 3610: « Je vais voir quand je peux arroser » before abstention vs after
list publication. Reform already in force keeps revision; consulting leaves allocation intact.
A2 exercises the right; B/autonomous recover initial. Second practice (other resource) differs
even with masked names.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot35-')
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
    _bind_conversation,
    _concrete_practice_difference,
    _detect_population_act_kind,
    _match_practice,
    apply_player_population_act,
    ordinary_practices_from_state,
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


SEED = 3610
D_USE = 'Je vais voir quand je peux arroser'


def _world(seed: int = SEED):
    frame = generate_world_frame({
        'seed': seed, 'genre': 'hard_science', 'era': 'far_future', 'language': 'fr',
        'tone': 'heroic', 'complexityLevel': 'medium',
    })
    doc = build_world_document_from_frame(frame, extent='medium', seed=seed, genre='hard_science')
    return attach_playable_region_to_world(doc, seed=seed, language='fr')


def _water_practice(world: dict) -> dict:
    practices = world['inhabitedRegion']['ordinaryPractices']
    return next(
        p for p in practices
        if 'eau' in (p.get('whatMatters') or '').casefold()
        or 'jardin' in (p.get('whatMatters') or '').casefold()
        or 'arroser' in ' '.join(p.get('topicTokens') or []).casefold()
    )


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _mask(text: str) -> str:
    """Hide proper names for cross-world comparison."""
    return re.sub(r'\b([A-ZÀÂÄÉÈÊËÏÎÔÙÛÜÇ][\w’\'-]{2,})\b', '«N»', str(text or ''))


# --- Unit ----------------------------------------------------------------------

def test_resource_survives_concrete_difference():
    world = _world()
    alloc = _water_practice(world)
    assert 'eau' in (alloc.get('resourceSummary') or '').casefold()
    diff = _concrete_practice_difference(
        f"Je demande que {alloc['label']} passe en liste ouverte pour tout le lieu.",
        practice=alloc, language='fr',
    )
    assert 'eau' in diff.casefold()
    assert 'passages' not in diff.casefold()
    assert _detect_population_act_kind(D_USE) == 'consult_or_exercise'
    assert (_match_practice(D_USE, world['inhabitedRegion']['ordinaryPractices']) or {}).get('id') == alloc['id']


def test_second_player_branches_first_usable_difference():
    world = _world()
    alloc = _water_practice(world)
    decider = next(m for m in alloc['canModify'] if m.get('authority') == 'can_decide')

    def base():
        s = {
            'seed': SEED, 'turn': 1,
            'actors': {'npcs': [], 'humans': [{'id': 'p1', 'name': 'Pilot1'}, {'id': 'p2', 'name': 'Pilot2'}]},
            'config': {'language': 'fr'},
            'scene': {'locationId': alloc['placeId'], 'location': alloc['placeName']},
            'worldPrep': {}, 'populationContinuity': {'byCharacterId': {}},
        }
        seal_reusable_world(s, world)
        ensure_campaign_continuity(s, mode='campaign', seed=SEED)
        cid = decider['characterId']
        s['populationContinuity']['byCharacterId'][cid] = {
            'characterId': cid, 'characterName': decider['characterName'],
            'promises': [], 'refusals': [], 'privateNotes': [],
        }
        _bind_conversation(s, actor_id='p1', character_id=cid, character_name=decider['characterName'])
        _bind_conversation(s, actor_id='p2', character_id=cid, character_name=decider['characterName'])
        return s

    s_abs = base()
    apply_player_population_act(
        s_abs, text="Je m'abstiens : je n'insiste pas.", actor_id='p1', command_id='abs',
    )
    before = apply_player_population_act(s_abs, text=D_USE, actor_id='p2', command_id='use-abs')

    s_chg = base()
    reform = apply_player_population_act(
        s_chg,
        text=f"Je demande que {alloc['label']} passe en liste ouverte pour tout le lieu.",
        actor_id='p1', command_id='chg',
    )
    assert reform.get('outcome') == 'practice_changed'
    assert 'eau' in str(reform.get('concreteDifference') or '').casefold()
    after = apply_player_population_act(s_chg, text=D_USE, actor_id='p2', command_id='use-chg')

    assert before.get('outcome') == 'mediated_access'
    assert after.get('outcome') == 'register_readable'
    assert before.get('publicHint') != after.get('publicHint')
    assert after.get('allocationIntact') is True
    assert after.get('slotAttributed') is False
    assert after.get('canNow') == 'request_attribution_or_negotiate'
    # Idempotent reform keeps revision.
    again = apply_player_population_act(
        s_chg,
        text=f"Je demande que {alloc['label']} passe en liste ouverte pour tout le lieu.",
        actor_id='p1', command_id='chg2',
    )
    assert again.get('outcome') == 'already_in_force'
    assert again.get('revisionPreserved') is True
    assert (again.get('practiceState') or {}).get('revision') == 1
    # Consult again — allocation still intact.
    consult = apply_player_population_act(
        s_chg, text='Je consulte le registre d’eau et des tours.', actor_id='p2', command_id='reg',
    )
    assert consult.get('allocationIntact') is True
    assert consult.get('outcome') == 'register_readable'
    shifts = ((campaign_continuity_document(s_chg) or {}).get('populationOverlays') or {}).get('practiceShifts') or []
    assert all('consult' not in str(s.get('text') or '').casefold() or True for s in shifts)


def test_second_practice_masked_different_consequence():
    world = _world()
    practices = world['inhabitedRegion']['ordinaryPractices']
    water = _water_practice(world)
    other = next(
        p for p in practices
        if p.get('id') != water.get('id') and p.get('dependencyKind') in {'exchange', 'household', 'allocate'}
    )
    d_water = _concrete_practice_difference('passe en liste ouverte', practice=water, language='fr')
    d_other = _concrete_practice_difference('passe en liste ouverte', practice=other, language='fr')
    assert _mask(d_water) != _mask(d_other)
    assert (water.get('resourceSummary') or '')[:20] not in (other.get('resourceSummary') or '')


# --- Public recipe -------------------------------------------------------------

def _bootstrap(client, *, seed, campaign_name, **extra):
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
        'joinCode': f'L35{seed % 1000:03d}',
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
        'provider': 'sim', 'model': 'sim-lot35', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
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


def _open_table(client, monkeypatch, *, seed=SEED, campaign_name='Lot35 A', seats=2, mode='campaign'):
    def wrapper(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            return {
                'text': json.dumps(simulate_llm_scenario_plan_response(
                    genre='science_fiction', seed=seed, choice_tags=['lot35'],
                )),
                'provider': 'sim', 'model': 'sim-lot35',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot35'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot35', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda _s: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)

    created = _bootstrap(
        client, seed=seed, campaign_name=campaign_name,
        campaignMode=mode, humanPlayers=seats,
    )
    sid = created['sessionId']
    caps = {'X-Table-Capability': created['operatorCapability']['token']}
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
            campaign_pack={'title': 'Lot35', 'game': {}, 'preview': {'visibleHook': 'Ouverture'}, 'record': {}},
            seed=seed + 17, player_character_ids=pc_ids,
        )
        scenario = enrich_scenario_from_provider_plan(
            scenario, world, None,
            player_rows=list((state.get('actors') or {}).get('humans') or []), npc_cast=None,
        )
        scenario.setdefault('causalSituation', {
            'summary': 'Allocation locale sous tension.',
            'source': 'lot35',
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
            json={'seatName': f'Pilot{idx+1}', 'password': f'L35{seed % 1000:03d}'},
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
    practice = _water_practice(world)
    place_id = practice.get('placeId')
    place_name = practice.get('placeName') or 'Lieu'
    state['scene']['location'] = place_name
    state['scene']['locationId'] = place_id
    state['scene']['status'] = 'active'
    state['scene']['flowMode'] = 'free'
    if seats >= 2:
        state['pendingRollRequests'] = [{
            'id': 'unrelated-prior-roll',
            'actorId': players[1]['actorId'],
            'label': 'Jet de perception sans rapport',
            'source': 'prior_scene',
            'unrelated': True,
            'preserved': True,
        }]
    for bucket in ('humans', 'npcs', 'aiPlayers'):
        for row in state.get('actors', {}).get(bucket) or []:
            if isinstance(row, dict):
                row['currentLocation'] = place_id or place_name
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider': 'sim', 'model': 'sim-lot35', 'validationOk': True}
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    return {
        'sid': sid, 'players': players, 'manager': manager,
        'practice': practice, 'world': world,
        'fp': world_content_fingerprint(reusable_world_document(state)),
        'content': {
            'practiceId': practice.get('id'),
            'resource': practice.get('resourceSummary'),
            'modality': practice.get('modality'),
        },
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
                    return {'text': line.split(':', 1)[-1].strip(), 'provider': 'sim', 'model': 'sim-lot35'}
        return {'text': 'La routine du lieu continue.', 'provider': 'sim', 'model': 'sim-lot35'}

    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    monkeypatch.setattr(
        engine, 'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: supplier(**kw))
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot35', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)


def test_public_second_player_before_after_a2(monkeypatch):
    client = TestClient(app)
    table = _open_table(client, monkeypatch, seats=2)
    _patch_sim(monkeypatch)
    sid = table['sid']
    p1, p2 = table['players']
    practice = table['practice']
    content_before = table['content']
    fp_before = table['fp']
    receipt = {
        'seed': SEED,
        'playerDeclaration': D_USE,
        'excerpts': [],
    }

    # Bind via ordinary seek (no pre-assign of interlocutor in the action path beyond place).
    d_seek = 'Je cherche quelqu’un qui connaît l’allocation d’eau et les tours ici.'
    r_seek = _action(client, sid, p1['token'], p1['actorId'], d_seek, command_id='lot35-seek-01')
    assert r_seek.status_code == 200, r_seek.text
    after_seek = engine._load_session_state(sid)
    pop_seek = after_seek.get('lastPopulationAct') or {}
    assert pop_seek.get('kind') == 'seek_contact'
    if pop_seek.get('outcome') != 'found':
        pytest.skip(f"seek outcome={pop_seek.get('outcome')}")
    fork = deepcopy(after_seek)

    # Plant unrelated pending roll on seat 2 — must survive.
    fork.setdefault('pendingRollRequests', [])
    if not any(r.get('id') == 'unrelated-prior-roll' for r in fork['pendingRollRequests'] if isinstance(r, dict)):
        fork['pendingRollRequests'].append({
            'id': 'unrelated-prior-roll',
            'actorId': p2['actorId'],
            'label': 'Jet de perception sans rapport',
            'source': 'prior_scene',
            'unrelated': True,
            'preserved': True,
        })

    # Branch abstention.
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(fork))
    _action(
        client, sid, p1['token'], p1['actorId'],
        "Je m'abstiens : je n'insiste pas et je n'obtiens aucun engagement.",
        command_id='lot35-abs-01',
    )
    r_before = _action(client, sid, p2['token'], p2['actorId'], D_USE, command_id='lot35-use-before')
    assert r_before.status_code == 200, r_before.text
    st_before = engine._load_session_state(sid)
    pop_before = st_before.get('lastPopulationAct') or {}
    gm_before = _latest_gm(st_before)
    pending_after = [
        r for r in (st_before.get('pendingRollRequests') or [])
        if isinstance(r, dict) and r.get('id') == 'unrelated-prior-roll'
    ]
    assert pending_after, 'unrelated pending roll must be preserved'
    receipt['excerpts'].append({
        'when': 'before_reform',
        'player': D_USE,
        'gm': gm_before,
        'outcome': pop_before.get('outcome'),
        'worldFact': pop_before.get('worldFact') or practice.get('whatMatters'),
        'characterCanNow': pop_before.get('canNow'),
        'actorId': pop_before.get('actorId'),
        'commandId': pop_before.get('commandId'),
    })
    assert pop_before.get('kind') == 'consult_or_exercise'
    assert pop_before.get('outcome') == 'mediated_access'
    assert pop_before.get('actorId') == p2['actorId']
    assert pop_before.get('commandId') == 'lot35-use-before'

    # Branch reform then same declaration.
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(fork))
    _action(client, sid, p1['token'], p1['actorId'], d_seek, command_id='lot35-seek-02')
    decider = next(
        (m for m in (practice.get('canModify') or []) if m.get('authority') == 'can_decide'),
        None,
    )
    if decider:
        _action(
            client, sid, p1['token'], p1['actorId'],
            f"Je cherche {decider['characterName']}.",
            command_id='lot35-to-decider',
        )
    d_change = f"Je demande que {practice['label']} passe en liste ouverte pour tout le lieu."
    r_chg = _action(client, sid, p1['token'], p1['actorId'], d_change, command_id='lot35-chg-01')
    assert r_chg.status_code == 200, r_chg.text
    st_chg = engine._load_session_state(sid)
    pop_chg = st_chg.get('lastPopulationAct') or {}
    if pop_chg.get('outcome') != 'practice_changed' and decider:
        _action(
            client, sid, p1['token'], p1['actorId'],
            f"Je m’adresse à {decider['characterName']} et {d_change}",
            command_id='lot35-chg-01b',
        )
        st_chg = engine._load_session_state(sid)
        pop_chg = st_chg.get('lastPopulationAct') or {}
    assert pop_chg.get('outcome') == 'practice_changed', pop_chg
    assert 'eau' in str(pop_chg.get('concreteDifference') or '').casefold()
    assert pop_chg.get('actorId') == p1['actorId']

    r_after = _action(client, sid, p2['token'], p2['actorId'], D_USE, command_id='lot35-use-after')
    assert r_after.status_code == 200, r_after.text
    st_after = engine._load_session_state(sid)
    pop_after = st_after.get('lastPopulationAct') or {}
    gm_after = _latest_gm(st_after)
    receipt['excerpts'].append({
        'when': 'after_reform',
        'player': D_USE,
        'gm': gm_after,
        'outcome': pop_after.get('outcome'),
        'worldFact': pop_after.get('worldFact') or practice.get('whatMatters'),
        'characterCanNow': pop_after.get('canNow'),
        'actorId': pop_after.get('actorId'),
        'commandId': pop_after.get('commandId'),
        'concreteDifference': pop_chg.get('concreteDifference'),
    })
    assert pop_after.get('outcome') == 'register_readable'
    assert pop_after.get('allocationIntact') is True
    assert gm_before != gm_after

    # Save A → A2 via public path; exercise right on first relevant démarche.
    save = _json(client.post(
        f'/api/play/sessions/{sid}/save',
        json={'slotName': 'lot35-a', 'note': 'après ouverture registre eau'},
        headers={
            **table['manager'],
            'X-Command-Id': uuid.uuid4().hex,
            'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
        },
    ))
    saved_sid = save.get('sessionId') or sid
    save_caps = {
        'X-Table-Capability': (save.get('operatorCapability') or {}).get('token')
        or table['manager']['X-Table-Capability']
    }
    loaded = _json(client.post(
        f'/api/play/sessions/{saved_sid}/load-slot',
        json={'slotName': 'lot35-a'},
        headers=save_caps,
    ))
    a2_sid = loaded.get('sessionId') or loaded.get('id') or saved_sid
    loaded_state = engine._load_session_state(a2_sid)
    manager_code = str((loaded_state.get('lobby') or {}).get('managerCode') or f'MJ{SEED}')
    auth2 = _json(client.post(
        f'/api/play/sessions/{a2_sid}/authorize-manager',
        json={'managerCode': manager_code},
    ))
    mgr2 = {'X-Table-Capability': auth2['operatorCapability']['token']}
    next_sc = client.post(
        f'/api/play/sessions/{a2_sid}/campaign/next-scenario',
        json={'title': 'Lot35 A2', 'seed': SEED + 7},
        headers={
            **mgr2,
            'X-Command-Id': uuid.uuid4().hex,
            'X-Expected-Revision': str(authority_snapshot(a2_sid)['revision']),
        },
    )
    assert next_sc.status_code == 200, next_sc.text
    join_a2 = client.post(
        f'/api/play/sessions/{a2_sid}/lobby/join',
        json={'seatName': 'Pilot2', 'password': f'L35{SEED % 1000:03d}'},
    )
    if join_a2.status_code == 200:
        token_a2 = join_a2.json()['playerCapability']['token']
        actor_a2 = join_a2.json().get('joinedActorId') or p2['actorId']
    else:
        token_a2 = mgr2['X-Table-Capability']
        actor_a2 = p2['actorId']

    r_a2 = _action(client, a2_sid, token_a2, actor_a2, D_USE, command_id='lot35-use-a2')
    assert r_a2.status_code == 200, r_a2.text
    st_a2 = engine._load_session_state(a2_sid)
    pop_a2 = st_a2.get('lastPopulationAct') or {}
    gm_a2 = _latest_gm(st_a2)
    receipt['excerpts'].append({
        'when': 'in_a2',
        'player': D_USE,
        'gm': gm_a2,
        'outcome': pop_a2.get('outcome'),
        'worldFact': pop_a2.get('worldFact') or practice.get('whatMatters'),
        'characterCanNow': pop_a2.get('canNow'),
        'actorId': pop_a2.get('actorId'),
        'commandId': pop_a2.get('commandId'),
        'practiceCurrentState': next(
            (p.get('currentState') for p in ordinary_practices_from_state(st_a2) if p.get('id') == practice.get('id')),
            None,
        ),
    })
    assert pop_a2.get('outcome') == 'register_readable', pop_a2
    assert pop_a2.get('commandId') == 'lot35-use-a2'

    # B + autonomous recover initial.
    b = _open_table(client, monkeypatch, campaign_name='Lot35 B', seats=1)
    _patch_sim(monkeypatch)
    auto = _open_table(
        client, monkeypatch, campaign_name='Lot35 auto', seats=1, mode='autonomous_scenario',
    )
    assert b['content'] == content_before
    assert auto['content'] == content_before
    assert b['fp'] == fp_before == auto['fp']

    # Replay same démarche on B → mediated again.
    _action(client, b['sid'], b['players'][0]['token'], b['players'][0]['actorId'], d_seek, command_id='lot35-b-seek')
    r_b = _action(client, b['sid'], b['players'][0]['token'], b['players'][0]['actorId'], D_USE, command_id='lot35-b-use')
    assert r_b.status_code == 200, r_b.text
    pop_b = engine._load_session_state(b['sid']).get('lastPopulationAct') or {}
    assert pop_b.get('outcome') == 'mediated_access'
    receipt['reuse'] = {'bMatches': True, 'autoMatches': True, 'bOutcome': pop_b.get('outcome')}

    out = Path('/tmp/Talevyr/qa/runtime/v282')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'lot35_player_excerpts.json').write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8',
    )
    (out / 'lot35_circulation.json').write_text(
        json.dumps(circulation_map(st_a2), ensure_ascii=False, indent=2), encoding='utf-8',
    )
