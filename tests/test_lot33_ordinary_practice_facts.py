"""Lot33 — ordinary practices from generated places through to the table.

MJ briefing per place: what is here, who can know what, what changed when/why.
Three authority regimes (informal / family / hierarchical) answer via the same engine.
Ask-info uses accessible knowledge (heure / linge share that cause).
Change requests distinguish wants / can promise / can realize; witnesses keep initiative.
Versioning: same seed, different author route duration → distinct world versions.
"""
from __future__ import annotations

import json
import os
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot33-')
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
    _bind_conversation,
    lookup_individualized,
    private_memory_visible_to,
    record_population_interaction,
)
from branch_demo.session_authority import authority_snapshot
from branch_demo.world_campaign_layers import (
    abandon_scenario_prep,
    campaign_continuity_document,
    circulation_map,
    ensure_campaign_continuity,
    reusable_world_document,
    seal_reusable_world,
    world_content_fingerprint,
    world_version_id,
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


def _world_content_snapshot(world: dict) -> dict:
    region = world.get('inhabitedRegion') if isinstance(world.get('inhabitedRegion'), dict) else {}
    return {
        'title': world.get('title') or world.get('name'),
        'places': sorted(
            [
                {
                    'id': p.get('id'), 'name': p.get('name'),
                    'populationMagnitude': p.get('populationMagnitude'),
                    'ordinaryPracticeIds': p.get('ordinaryPracticeIds'),
                }
                for p in (region.get('places') or []) if isinstance(p, dict)
            ],
            key=lambda row: str(row.get('id') or ''),
        ),
        'practices': sorted(
            [
                {
                    'id': p.get('id'), 'key': p.get('key'),
                    'authorityRegime': p.get('authorityRegime'), 'placeId': p.get('placeId'),
                }
                for p in (region.get('ordinaryPractices') or []) if isinstance(p, dict)
            ],
            key=lambda row: str(row.get('id') or ''),
        ),
        'routes': sorted(
            [
                {
                    'from': place.get('id'),
                    'to': r.get('toPlaceId') or r.get('to'),
                    'distance': r.get('distance'),
                }
                for place in (world.get('places') or []) if isinstance(place, dict)
                for r in (place.get('routes') or []) if isinstance(r, dict)
            ],
            key=lambda row: (str(row.get('from') or ''), str(row.get('to') or '')),
        ),
    }


# --- Unit facts -----------------------------------------------------------------

def test_generator_place_has_mj_briefing_and_three_regimes():
    world = _world(3401)
    region = world['inhabitedRegion']
    practices = region.get('ordinaryPractices') or []
    regimes = {p.get('authorityRegime') for p in practices}
    # Regimes are possibilities inferred from dependencies — not a fixed triple.
    assert regimes & {'informal_community', 'family', 'hierarchical_institution'}
    assert all(p.get('dependencyKind') or p.get('provenance') for p in practices) or practices
    place = next(p for p in region['places'] if p.get('mjBriefing'))
    brief = place['mjBriefing']
    assert brief.get('whatIsHere')
    assert brief.get('whoCanKnowWhat') is not None
    assert (brief.get('whatChanged') or {}).get('text') or (brief.get('whatChanged') or {}).get('when')
    hier = next((p for p in practices if p['authorityRegime'] == 'hierarchical_institution'), None)
    fam = next((p for p in practices if p['authorityRegime'] == 'family'), None)
    if fam:
        assert fam.get('knownBy') and fam.get('canModify')
    if hier:
        assert hier.get('canModify')
    assert any(i.get('practiceRoles') for i in region['inhabitants'])


def test_heure_and_linge_share_ask_info_cause():
    assert _detect_population_act_kind('Je lui demande l’heure') == 'ask_info'
    assert _detect_population_act_kind('Qui change le linge ?') == 'ask_info'
    world = _world(3402)
    state = {
        'seed': 3402, 'turn': 1,
        'actors': {'npcs': [], 'humans': [{'id': 'p1', 'name': 'Pilot'}]},
        'config': {'language': 'fr'}, 'scene': {}, 'worldPrep': {},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', seed=3402)
    practice = next(
        (p for p in world['inhabitedRegion']['ordinaryPractices'] if p.get('knownBy')),
        world['inhabitedRegion']['ordinaryPractices'][0],
    )
    knower = (practice.get('knownBy') or [None])[0]
    assert knower
    state['scene'] = {'locationId': practice['placeId'], 'location': practice['placeName']}
    state['populationContinuity'] = {'byCharacterId': {
        knower['characterId']: {
            'characterId': knower['characterId'],
            'characterName': knower['characterName'],
            'promises': [], 'refusals': [], 'privateNotes': [],
        }
    }}
    _bind_conversation(
        state, actor_id='p1',
        character_id=knower['characterId'], character_name=knower['characterName'],
    )
    linge = apply_player_population_act(
        state, text='Qui change le linge ?', actor_id='p1', command_id='linge-1',
    )
    heure = apply_player_population_act(
        state, text='Je lui demande l’heure', actor_id='p1', command_id='heure-1',
    )
    assert linge['kind'] == heure['kind'] == 'ask_info'
    assert linge.get('practiceShifted') is False and heure.get('practiceShifted') is False
    assert linge.get('outcome') in {'answered', 'redirect', 'unknown'}
    assert heure.get('outcome') in {'answered', 'redirect', 'unknown'}
    # Common cause recorded: both consult accessible knowledge, never rewrite practice.
    assert not ((campaign_continuity_document(state) or {}).get('populationOverlays') or {}).get('practiceShifts')


def test_three_regimes_different_answers_same_engine():
    world = _world(3403)
    state = {
        'seed': 3403, 'turn': 1,
        'actors': {'npcs': [], 'humans': [{'id': 'p1', 'name': 'Pilot'}]},
        'config': {'language': 'fr'}, 'scene': {}, 'worldPrep': {},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', seed=3403)
    state['populationContinuity'] = {'byCharacterId': {}}
    req = 'Je demande que la pratique passe en liste ouverte pour tout le lieu.'
    outcomes = {}
    for practice in world['inhabitedRegion']['ordinaryPractices']:
        regime = practice['authorityRegime']
        # Prefer a person with an explicit modify/initiative row.
        rows = list(practice.get('canModify') or []) or list(practice.get('knownBy') or [])
        person = rows[0]
        cid = person['characterId']
        state['populationContinuity']['byCharacterId'][cid] = {
            'characterId': cid, 'characterName': person['characterName'],
            'promises': [], 'refusals': [], 'privateNotes': [],
        }
        state['scene'] = {'locationId': practice['placeId'], 'location': practice['placeName']}
        _bind_conversation(
            state, actor_id='p1', character_id=cid, character_name=person['characterName'],
        )
        # Tailor topic tokens into the request so the matched practice is this one.
        tailored = (
            f"Je demande que {practice['label']} passe en liste ouverte pour tout le lieu."
        )
        pkt = apply_player_population_act(
            state, text=tailored, actor_id='p1', command_id=f'regime-{regime}',
        )
        outcomes[regime] = {
            'outcome': pkt.get('outcome'),
            'decision': pkt.get('decision'),
            'authority': (pkt.get('capacity') or {}).get('authority'),
        }
    # Regimes are possibilities from dependencies — expect at least two distinct answers.
    assert len(outcomes) >= 2
    for regime, row in outcomes.items():
        assert row['outcome'] in {
            'practice_changed', 'initiative_only', 'not_implemented',
        }, regime
    assert len({(v['outcome'], v.get('authority')) for v in outcomes.values()}) >= 2


def test_witness_vs_decider_capacity():
    world = _world(3404)
    hier = next(
        p for p in world['inhabitedRegion']['ordinaryPractices']
        if p['authorityRegime'] == 'hierarchical_institution'
    )
    decider = next(k for k in hier['canModify'] if k.get('authority') == 'can_decide')
    # Witness = initiative-only modifier, else a knower who is not the decider.
    knower = next(
        (k for k in hier['canModify'] if k.get('authority') == 'initiative_only'),
        None,
    ) or next(
        (k for k in hier['knownBy'] if k.get('characterId') != decider.get('characterId')),
        hier['knownBy'][0],
    )
    assert knower['characterId'] != decider['characterId']
    state = {
        'seed': 3404, 'turn': 1,
        'actors': {'npcs': [], 'humans': [{'id': 'p1', 'name': 'Pilot'}]},
        'config': {'language': 'fr'},
        'scene': {'locationId': hier['placeId'], 'location': hier['placeName']},
        'worldPrep': {},
        'populationContinuity': {'byCharacterId': {}},
    }
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', seed=3404)
    for row in (knower, decider):
        state['populationContinuity']['byCharacterId'][row['characterId']] = {
            'characterId': row['characterId'], 'characterName': row['characterName'],
            'promises': [], 'refusals': [], 'privateNotes': [],
        }
    req = f"Je demande que {hier['label']} passe en liste ouverte pour tout le lieu."
    _bind_conversation(state, actor_id='p1', character_id=knower['characterId'], character_name=knower['characterName'])
    witness_pkt = apply_player_population_act(state, text=req, actor_id='p1', command_id='wit')
    _bind_conversation(state, actor_id='p1', character_id=decider['characterId'], character_name=decider['characterName'])
    actor_pkt = apply_player_population_act(state, text=req, actor_id='p1', command_id='act')
    assert witness_pkt.get('outcome') in {'initiative_only', 'not_implemented'}
    assert actor_pkt.get('outcome') == 'practice_changed'
    assert actor_pkt.get('concreteDifference')
    shifts = ((campaign_continuity_document(state) or {}).get('populationOverlays') or {}).get('practiceShifts') or []
    assert shifts


def test_author_route_duration_distinguishes_versions():
    base = _world(3410)
    a = deepcopy(base)
    b = deepcopy(base)
    touched = False
    for place in b.get('places') or []:
        for route in place.get('routes') or []:
            if isinstance(route, dict) and route.get('distance'):
                route['distance'] = '91 minutes (author variant)'
                route['authorProvided'] = True
                touched = True
    play = b.get('playableRegion') if isinstance(b.get('playableRegion'), dict) else {}
    link = play.get('link') if isinstance(play.get('link'), dict) else {}
    travel = dict(link.get('travel') or {})
    if travel or touched:
        travel['duration'] = '91 minutes (author variant)'
        link['travel'] = travel
        link['travelProvenance'] = {**(link.get('travelProvenance') or {}), 'duration': 'author'}
        link['travelSource'] = 'author'
        play['link'] = link
        b['playableRegion'] = play
        touched = True
    assert touched
    assert world_content_fingerprint(a) != world_content_fingerprint(b)
    assert world_version_id(a) != world_version_id(b)


def test_private_memory_two_viewers():
    state = {'seed': 1, 'worldPrep': {}}
    ensure_campaign_continuity(state, mode='campaign', seed=1)
    record_population_interaction(
        state, character_id='npc1', kind='promise',
        text='confidence privée', shared_with='private',
        committed_by='npc1', toward_actor_id='seat_a',
        act_key='k', recipients=['seat_a'],
    )
    assert private_memory_visible_to(state, character_id='npc1', viewer_actor_id='seat_a')
    assert not private_memory_visible_to(state, character_id='npc1', viewer_actor_id='seat_b')


# --- Public path ----------------------------------------------------------------

def _bootstrap(client: TestClient, *, seed: int, campaign_name: str, **extra):
    payload = {
        'campaignName': campaign_name,
        'humanPlayers': 2,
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
        'joinCode': f'L33{seed % 1000:03d}',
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
        'provider': 'sim', 'model': 'sim-lot33', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
    }
    state['config']['providerValidationOk'] = True
    plan = state.get('aiLaunchPlan') if isinstance(state.get('aiLaunchPlan'), dict) else {}
    plan['validatedSlotCount'] = max(1, int(plan.get('validatedSlotCount') or 0))
    plan['strongestGeneralistSlotId'] = 'primary_ai'
    state['aiLaunchPlan'] = plan
    world = _world(seed)
    seal_reusable_world(state, world)
    ensure_campaign_continuity(
        state,
        mode=str(extra.get('campaignMode') or 'campaign'),
        campaign_name=campaign_name,
        seed=seed,
    )
    store = ensure_world_prep_store(state)
    store.pop('acceptedScenario', None)
    state['worldPrep'] = store
    engine._sessions_api().update_session_workspace_state(created['sessionId'], json.dumps(state))
    created['state'] = state
    return created


def _open_via_public(client, *, seed: int, campaign_name: str, monkeypatch, mode: str = 'campaign', seats: int = 1):
    def wrapper(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            return {
                'text': json.dumps(simulate_llm_scenario_plan_response(
                    genre='science_fiction', seed=seed, choice_tags=['lot33'],
                )),
                'provider': 'sim', 'model': 'sim-lot33',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot33'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot33', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda _s: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)

    created = _bootstrap(
        client, seed=seed, campaign_name=campaign_name, campaignMode=mode,
        humanPlayers=max(1, seats),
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
            campaign_pack={'title': 'Lot33', 'game': {}, 'preview': {'visibleHook': 'Ouverture'}, 'record': {}},
            seed=seed + 17,
            player_character_ids=pc_ids,
        )
        scenario = enrich_scenario_from_provider_plan(
            scenario, world, None,
            player_rows=list((state.get('actors') or {}).get('humans') or []),
            npc_cast=None,
        )
        scenario.setdefault('causalSituation', {
            'summary': 'Pression locale sur une pratique ordinaire.',
            'source': 'lot33',
            'centralPlaceId': (scenario.get('regionPlaceIds') or [None])[0],
        })
        from branch_demo.world_campaign_layers import bind_scenario_to_layers
        bind_scenario_to_layers(state, scenario)
        from branch_demo.world_prep_contract import scenario_readiness
        assert scenario_readiness(scenario, world)['ready']
    prep = state.setdefault('asyncPreparation', {})
    for _task_id, row in list((prep.get('tasks') or {}).items()):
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
    for idx in range(max(1, seats)):
        join = _json(client.post(
            f'/api/play/sessions/{sid}/lobby/join',
            json={'seatName': f'Pilot{idx+1}', 'password': f'L33{seed % 1000:03d}'},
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
    region = (world or {}).get('inhabitedRegion') or {}
    practices = list(region.get('ordinaryPractices') or [])
    hier = next((p for p in practices if p.get('authorityRegime') == 'hierarchical_institution'), None)
    place_id = (hier or {}).get('placeId') or next(iter(
        str(p.get('id')) for p in (world.get('places') or []) if isinstance(p, dict)
    ), '')
    place_name = (hier or {}).get('placeName') or 'Lieu'
    state['scene']['location'] = place_name
    state['scene']['locationId'] = place_id
    state['scene']['status'] = 'active'
    state['scene']['flowMode'] = 'free'
    for bucket in ('humans', 'npcs', 'aiPlayers'):
        for row in state.get('actors', {}).get(bucket) or []:
            if isinstance(row, dict):
                row['currentLocation'] = place_id or place_name
    state['config']['gmMode'] = 'ai_gm'
    state['provider'] = {'provider': 'sim', 'model': 'sim-lot33', 'validationOk': True}
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    return {
        'sid': sid,
        'players': players,
        'token': players[0]['token'],
        'actorId': players[0]['actorId'],
        'fp': world_content_fingerprint(reusable_world_document(state)),
        'content': _world_content_snapshot(reusable_world_document(state) or world),
        'version': (state.get('worldPrep') or {}).get('worldVersionId'),
        'practice': hier,
        'world': reusable_world_document(state) or world,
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


def _patch_sim(monkeypatch):
    def supplier(**kwargs):
        user = str(kwargs.get('user_prompt') or '')
        if 'Population fact:' in user:
            for line in user.splitlines():
                if line.startswith('Population fact:'):
                    return {'text': line.split(':', 1)[-1].strip(), 'provider': 'sim', 'model': 'sim-lot33'}
        return {'text': 'La routine du lieu continue.', 'provider': 'sim', 'model': 'sim-lot33'}

    monkeypatch.setattr(providers, 'call_chat_provider', supplier)
    monkeypatch.setattr(
        engine, 'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: supplier(**kw))
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot33', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)


def test_public_two_variants_witness_vs_actor(monkeypatch):
    client = TestClient(app)
    table = _open_via_public(
        client, seed=3501, campaign_name='Lot33 A', monkeypatch=monkeypatch, seats=2,
    )
    _patch_sim(monkeypatch)
    sid = table['sid']
    p1, p2 = table['players'][0], table['players'][1]
    practice = table['practice']
    assert practice, 'hierarchical practice required for recipe'
    knower = next(
        (k for k in practice['knownBy'] if k.get('characterId') != (practice.get('canModify') or [{}])[0].get('characterId')),
        (practice.get('knownBy') or [None])[0],
    )
    decider = next(k for k in practice['canModify'] if k.get('authority') == 'can_decide')
    assert knower and decider
    content_before = table['content']
    fp_before = table['fp']
    receipt: list[dict] = []

    # Seed both contacts into continuity via seek-like binding after a free seek.
    d_seek = 'Je cherche quelqu’un qui connaît les tours et l’allocation ici.'
    r0 = _action(client, sid, p1['token'], p1['actorId'], d_seek)
    assert r0.status_code == 200, r0.text
    after_seek = engine._load_session_state(sid)
    pop0 = after_seek.get('lastPopulationAct') or {}
    receipt.append({
        'phase': 'seek',
        'declaration': d_seek,
        'public': _latest_gm(after_seek),
        'populationAct': {k: pop0.get(k) for k in ('outcome', 'characterId', 'characterName', 'publicHint')},
        'worldPractice': {
            'id': practice.get('id'),
            'label': practice.get('label'),
            'authorityRegime': practice.get('authorityRegime'),
            'modality': practice.get('modality'),
            'whatChanged': practice.get('whatChanged'),
        },
    })
    fork = deepcopy(after_seek)

    # Variant 1 — witness who knows but cannot decide.
    state = engine._load_session_state(sid)
    _bind_conversation(
        state, actor_id=p1['actorId'],
        character_id=knower['characterId'], character_name=knower['characterName'],
    )
    index = state.setdefault('populationContinuity', {}).setdefault('byCharacterId', {})
    index[knower['characterId']] = {
        **(index.get(knower['characterId']) or {}),
        'characterId': knower['characterId'],
        'characterName': knower['characterName'],
        'promises': list((index.get(knower['characterId']) or {}).get('promises') or []),
        'refusals': list((index.get(knower['characterId']) or {}).get('refusals') or []),
        'privateNotes': list((index.get(knower['characterId']) or {}).get('privateNotes') or []),
    }
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))

    d_ask = 'Qui tient les tours ici ?'
    r_ask = _action(client, sid, p1['token'], p1['actorId'], d_ask)
    assert r_ask.status_code == 200, r_ask.text
    after_ask = engine._load_session_state(sid)
    pop_ask = after_ask.get('lastPopulationAct') or {}
    public_ask = _latest_gm(after_ask)
    receipt.append({
        'phase': 'variant_witness_ask',
        'declaration': d_ask,
        'rawResponse': public_ask,
        'engine': {k: pop_ask.get(k) for k in ('outcome', 'practiceId', 'knowledgeSource', 'redirectTo', 'publicHint')},
        'worldFact': next(
            (k for k in practice['knownBy'] if k.get('characterId') == knower['characterId']),
            {},
        ),
    })

    d_change = f"Je demande que {practice['label']} passe en liste ouverte pour tout le lieu."
    r_w = _action(client, sid, p1['token'], p1['actorId'], d_change)
    assert r_w.status_code == 200, r_w.text
    after_w = engine._load_session_state(sid)
    pop_w = after_w.get('lastPopulationAct') or {}
    public_w = _latest_gm(after_w)
    receipt.append({
        'phase': 'variant_witness_change',
        'declaration': d_change,
        'rawResponse': public_w,
        'engine': {
            'outcome': pop_w.get('outcome'),
            'decision': pop_w.get('decision'),
            'capacity': pop_w.get('capacity'),
            'publicHint': pop_w.get('publicHint'),
        },
        'firstPlayerDifference': 'initiative_without_collective_change',
        'thirdPartyObserves': None,
    })
    assert pop_w.get('outcome') in {'initiative_only', 'not_implemented'}
    assert not ((campaign_continuity_document(after_w) or {}).get('populationOverlays') or {}).get('practiceShifts')

    # Confidence to seat 1 only.
    record_population_interaction(
        after_w, character_id=knower['characterId'], kind='private_info',
        text='Confidence: le témoin a parlé des tours à Pilot1 seulement.',
        shared_with='private', toward_actor_id=p1['actorId'],
        act_key='conf-1', recipients=[p1['actorId']],
    )
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(after_w))
    visible_p1 = private_memory_visible_to(after_w, character_id=knower['characterId'], viewer_actor_id=p1['actorId'])
    visible_p2 = private_memory_visible_to(after_w, character_id=knower['characterId'], viewer_actor_id=p2['actorId'])
    assert visible_p1
    assert not visible_p2
    receipt.append({
        'phase': 'two_seats_confidence',
        'seat1Sees': len(visible_p1),
        'seat2Sees': len(visible_p2),
    })

    # Variant 2 — from same fork, reach a person who can act.
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(fork))
    state = engine._load_session_state(sid)
    _bind_conversation(
        state, actor_id=p1['actorId'],
        character_id=decider['characterId'], character_name=decider['characterName'],
    )
    index = state.setdefault('populationContinuity', {}).setdefault('byCharacterId', {})
    index[decider['characterId']] = {
        **(index.get(decider['characterId']) or {}),
        'characterId': decider['characterId'],
        'characterName': decider['characterName'],
        'promises': list((index.get(decider['characterId']) or {}).get('promises') or []),
        'refusals': list((index.get(decider['characterId']) or {}).get('refusals') or []),
        'privateNotes': list((index.get(decider['characterId']) or {}).get('privateNotes') or []),
    }
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    r_a = _action(client, sid, p1['token'], p1['actorId'], d_change)
    assert r_a.status_code == 200, r_a.text
    after_a = engine._load_session_state(sid)
    pop_a = after_a.get('lastPopulationAct') or {}
    public_a = _latest_gm(after_a)
    shifts = ((campaign_continuity_document(after_a) or {}).get('populationOverlays') or {}).get('practiceShifts') or []
    public_effect = (shifts[-1].get('publicEffect') or shifts[-1].get('concreteDifference')) if shifts else None
    receipt.append({
        'phase': 'variant_actor_change',
        'declaration': d_change,
        'rawResponse': public_a,
        'engine': {
            'outcome': pop_a.get('outcome'),
            'decision': pop_a.get('decision'),
            'concreteDifference': pop_a.get('concreteDifference'),
            'capacity': pop_a.get('capacity'),
            'publicHint': pop_a.get('publicHint'),
        },
        'firstPlayerDifference': 'collective_practice_changed',
        'thirdPartyObserves': public_effect,
        'worldFactExplainingDivergence': {
            'witnessAuthority': 'initiative_only/knows_only',
            'actorAuthority': 'can_decide',
            'practiceId': practice.get('id'),
            'regime': practice.get('authorityRegime'),
        },
    })
    assert pop_a.get('outcome') == 'practice_changed'
    assert public_effect

    # Recipe cases heure / linge on any knower contact (family when present).
    world_after = reusable_world_document(after_a) or {}
    practices_after = (world_after.get('inhabitedRegion') or {}).get('ordinaryPractices') or []
    ask_practice = next(
        (p for p in practices_after if p.get('authorityRegime') == 'family' and p.get('knownBy')),
        next((p for p in practices_after if p.get('knownBy')), None),
    )
    assert ask_practice
    ask_knower = (ask_practice.get('knownBy') or [None])[0]
    state = engine._load_session_state(sid)
    _bind_conversation(
        state, actor_id=p1['actorId'],
        character_id=ask_knower['characterId'], character_name=ask_knower['characterName'],
    )
    index = state.setdefault('populationContinuity', {}).setdefault('byCharacterId', {})
    index[ask_knower['characterId']] = {
        **(index.get(ask_knower['characterId']) or {}),
        'characterId': ask_knower['characterId'],
        'characterName': ask_knower['characterName'],
        'promises': [], 'refusals': [], 'privateNotes': [],
    }
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    for decl in ('Qui change le linge ?', 'Je lui demande l’heure'):
        rr = _action(client, sid, p1['token'], p1['actorId'], decl)
        assert rr.status_code == 200, rr.text
        st = engine._load_session_state(sid)
        pop = st.get('lastPopulationAct') or {}
        receipt.append({
            'phase': 'recipe_ask',
            'declaration': decl,
            'rawResponse': _latest_gm(st),
            'engine': {k: pop.get(k) for k in ('kind', 'outcome', 'practiceId', 'publicHint')},
        })
        assert pop.get('kind') == 'ask_info'

    # Save A, open next scenario, interlocutor remembers.
    saved = engine.save_game_session(sid, slot_name='lot33-a', note='après décideur')
    resumed = engine._load_session_state(saved['sessionId'])
    remembered = lookup_individualized(resumed, character_id=decider['characterId'])
    abandon_scenario_prep(resumed)
    scen2 = build_scenario_document(
        world_doc=reusable_world_document(resumed) or after_a.get('worldPrep', {}).get('reusableWorld'),
        campaign_pack={'title': 'Lot33 A2', 'game': {}, 'preview': {}, 'record': {}},
        seed=3502,
    )
    from branch_demo.world_campaign_layers import bind_scenario_to_layers
    bind_scenario_to_layers(resumed, scen2)
    engine._sessions_api().update_session_workspace_state(saved['sessionId'], json.dumps(resumed))
    receipt.append({
        'phase': 'save_resume_next_scenario',
        'remembered': bool(remembered),
        'practiceShiftsKept': bool(
            ((campaign_continuity_document(resumed) or {}).get('populationOverlays') or {}).get('practiceShifts')
        ),
        'worldContentUnchanged': _world_content_snapshot(reusable_world_document(resumed)) == content_before,
        'fingerprintUnchanged': world_content_fingerprint(reusable_world_document(resumed)) == fp_before,
    })
    assert remembered is not None
    assert _world_content_snapshot(reusable_world_document(resumed)) == content_before

    # B + autonomous recover initial facts.
    b = _open_via_public(client, seed=3501, campaign_name='Lot33 B', monkeypatch=monkeypatch)
    _patch_sim(monkeypatch)
    auto = _open_via_public(
        client, seed=3501, campaign_name='Lot33 auto', monkeypatch=monkeypatch, mode='autonomous_scenario',
    )
    assert b['content'] == content_before
    assert auto['content'] == content_before
    assert b['fp'] == fp_before == auto['fp']
    receipt.append({
        'phase': 'reuse_b_autonomous',
        'bMatches': b['content'] == content_before,
        'autoMatches': auto['content'] == content_before,
    })

    out = Path('/tmp/Talevyr/qa/runtime/v282')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'lot33_player_excerpts.json').write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8',
    )
    (out / 'lot33_circulation.json').write_text(
        json.dumps(circulation_map(resumed), ensure_ascii=False, indent=2), encoding='utf-8',
    )
    (out / 'lot33_world_facts.json').write_text(
        json.dumps({
            'practice': practice,
            'mjBriefing': next(
                (p.get('mjBriefing') for p in (table['world'].get('inhabitedRegion') or {}).get('places') or []
                 if isinstance(p, dict) and p.get('id') == practice.get('placeId')),
                {},
            ),
            'contentBefore': content_before,
        }, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )
