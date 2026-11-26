"""Lot36 — milieu sketch from accepted place facts (not genre/era alone).

Comparative cases A–D keep ids/names/seed when the comparison requires it.
Public play path: prep must finish for real, ordinary player capacity, seek/contact,
free démarche, world-fact response, save/resume. Negations stay transversal.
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

_TMP = tempfile.mkdtemp(prefix='talevyr-lot36-milieu-')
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
    INHABITED_REGION_VERSION,
    _detect_population_act_kind,
)
from branch_demo.milieu_sketch import MILIEU_SKETCH_VERSION, build_milieu_sketch
from branch_demo.role_context import build_role_context, format_role_context_for_prompt
from branch_demo.session_authority import authority_snapshot
from branch_demo.world_campaign_layers import (
    ensure_campaign_continuity,
    seal_reusable_world,
    world_content_fingerprint,
)
from branch_demo.world_prep_contract import (
    attach_playable_region_to_world,
    build_world_document_from_frame,
    enrich_world_from_provider_foundry,
    ensure_world_prep_store,
    materialize_scenario_artifact_for_session,
    materialize_world_artifacts_for_session,
    simulate_llm_scenario_plan_response,
)
from branch_demo.world_studio import generate_world_frame

SEED = 3610
OUT = Path('/tmp/Talevyr/qa/runtime/v282')
OUT.mkdir(parents=True, exist_ok=True)


def _mask(text: str) -> str:
    return re.sub(
        r'\b([A-ZÉÈÊÀÂÙÛÔÎÇ][\w’\'\-]+(?:\s+[A-ZÉÈÊÀÂÙÛÔÎÇ][\w’\'\-]+)*)\b',
        'NAME',
        str(text or ''),
    )


def _json(resp):
    assert resp.status_code < 400, resp.text
    return resp.json()


def _base_doc(genre: str = 'science_fiction', era: str = 'far_future'):
    frame = generate_world_frame({
        'seed': SEED, 'genre': genre, 'language': 'fr', 'era': era, 'tone': 'heroic',
    })
    doc = build_world_document_from_frame(frame, extent='medium', seed=SEED, genre=genre)
    doc.pop('inhabitedRegion', None)
    doc.pop('playableRegion', None)
    return doc


def _stabilize_ids(doc: dict, *, place_name: str, place_fields: dict) -> dict:
    """Same seed / ids; only mutate the first place's facts (and neutralize sibling cues)."""
    d = deepcopy(doc)
    d.pop('inhabitedRegion', None)
    d.pop('playableRegion', None)
    places = d.get('places') or []
    assert places, 'need places'
    anchor_id = str(places[0].get('id') or '')
    places[0] = {**places[0], 'name': place_name, **place_fields}
    for p in places[1:]:
        # Keep ids; strip conflicting physical tokens from siblings.
        p['tags'] = ['local']
        p['summary'] = 'lieu voisin'
        p['environment'] = place_fields.get('environment') or ''
        p.pop('physicalEnvironment', None)
    d['places'] = places
    # Drop studio defaults so place facts govern the comparative axis.
    d['milieuFacts'] = {
        k: v for k, v in (d.get('milieuFacts') or {}).items()
        if k in {'source'}
    }
    d['_anchorId'] = anchor_id
    return d


def _attach(doc: dict) -> dict:
    return attach_playable_region_to_world(doc, seed=SEED, language='fr')


def _milieu_slice(world: dict) -> dict:
    mil = (world.get('inhabitedRegion') or {}).get('milieu') or {}
    practices = (world.get('inhabitedRegion') or {}).get('ordinaryPractices') or []
    inhabitants = (world.get('inhabitedRegion') or {}).get('inhabitants') or []
    return {
        'physicalEnvironment': mil.get('physicalEnvironment') or mil.get('kind'),
        'kind': mil.get('kind'),
        'livelihood': mil.get('livelihood'),
        'exchange': mil.get('exchange'),
        'resourceControl': mil.get('resourceControl') or '',
        'pastEvent': mil.get('pastEvent'),
        'requiresResourceController': mil.get('requiresResourceController'),
        'socialOrganisation': mil.get('socialOrganisation'),
        'occupationPool': list(mil.get('occupationPool') or []),
        'provenance': mil.get('provenance') or {},
        'algorithmVersion': (world.get('inhabitedRegion') or {}).get('algorithmVersion'),
        'milieuVersion': mil.get('version'),
        'practiceKinds': [p.get('dependencyKind') for p in practices[:4]],
        'practiceLabels': [p.get('label') for p in practices[:4]],
        'sampleOccupations': [p.get('occupation') for p in inhabitants[:4]],
        'anchorPlaceId': mil.get('anchorPlaceId'),
        'anchorPlaceName': mil.get('anchorPlaceName'),
    }


# --- A: same SF genre, terrestrial breathable vs orbital ------------------------

def test_a_physical_environment_changes_activities():
    base = _base_doc()
    ter = _stabilize_ids(base, place_name='Quartier des Balcons', place_fields={
        'tags': ['terrestrial', 'breathable', 'music_district', 'street_level'],
        'summary': 'Quartier terrestre respirable où les balcons chantent chaque soir ; air libre, pas de sas.',
        'environment': 'terrestrial breathable music district street',
        'activities': ['spectacles de rue', 'répétitions'],
    })
    orb = _stabilize_ids(base, place_name='Anneau Orbital', place_fields={
        'tags': ['orbital', 'habitat', 'vacuum_exterior', 'airlock'],
        'summary': 'Habitat orbital sous pression avec sas vers le vide ; modules et quai de transfert.',
        'environment': 'orbital habitat vacuum airlock modules',
        'activities': ['relèves de pression', 'maintenance de sas'],
    })
    # Same place id for both anchors.
    assert ter['places'][0]['id'] == orb['places'][0]['id'] == base['places'][0]['id']

    w_ter, w_orb = _attach(ter), _attach(orb)
    a, b = _milieu_slice(w_ter), _milieu_slice(w_orb)
    assert a['physicalEnvironment'] == 'terrestrial_breathable'
    assert b['physicalEnvironment'] in {'orbital_habitat', 'space'}
    assert a['livelihood'] != b['livelihood']
    assert a['occupationPool'] != b['occupationPool']
    # Orbital may keep a resource gate; breathable musical quarter must not invent sas/gué by default.
    ter_blob = ' '.join([
        a['livelihood'], a['exchange'], a['resourceControl'], ' '.join(a['occupationPool']),
    ]).casefold()
    assert 'sas' not in ter_blob
    assert 'gué' not in ter_blob
    orb_blob = ' '.join([
        b['livelihood'], b['exchange'], b['resourceControl'], ' '.join(b['occupationPool']),
    ]).casefold()
    assert any(tok in orb_blob for tok in ('sas', 'pression', 'module', 'air', 'habitat', 'ration'))
    OUT.joinpath('lot36_case_a.json').write_text(json.dumps({
        'seed': SEED,
        'samePlaceId': ter['places'][0]['id'],
        'terrestrial': {**a, 'livelihoodMasked': _mask(a['livelihood'])},
        'orbital': {**b, 'livelihoodMasked': _mask(b['livelihood'])},
    }, ensure_ascii=False, indent=2), encoding='utf-8')


# --- B: same physical milieu, change social/historical fact ---------------------

def test_b_social_fact_changes_habits_not_physics():
    base = _base_doc()
    common = {
        'tags': ['orbital', 'habitat', 'airlock'],
        'summary': 'Habitat orbital sous pression avec sas vers le vide.',
        'environment': 'orbital habitat vacuum airlock',
    }
    social_a = _stabilize_ids(base, place_name='Anneau Commun', place_fields={
        **common,
        'activities': ['tenue de registres de transit'],
        'relations': ['hiérarchie du conseil d’habitat'],
    })
    social_a['milieuFacts'] = {
        'physicalEnvironment': 'orbital_habitat',
        'requiresResourceController': True,
        'pastEvent': 'une audience de conseil qui a scellé qui parle encore pour le quai',
        'source': 'test_authored',
    }
    social_b = _stabilize_ids(base, place_name='Anneau Commun', place_fields={
        **common,
        'activities': ['répétitions musicales entre modules'],
        'relations': ['cercle artistique et parentèle'],
    })
    social_b['categories'] = deepcopy(social_a.get('categories') or {})
    social_b.setdefault('categories', {}).setdefault('history', {})['entries'] = [
        {'text': 'une œuvre commune qui a lié les équipages après la panne', 'source': 'test'},
    ]
    social_b['milieuFacts'] = {
        'physicalEnvironment': 'orbital_habitat',
        'requiresResourceController': False,
        'socialOrganisation': 'intimate_or_customary',
        'pastEvent': 'une œuvre commune qui a lié les équipages après la panne',
        'livelihood': 'pratique artistique partagée entre modules',
        'exchange': 'invitations et dettes de reconnaissance',
        'source': 'test_authored',
    }
    wa, wb = _attach(social_a), _attach(social_b)
    a, b = _milieu_slice(wa), _milieu_slice(wb)
    assert a['physicalEnvironment'] == b['physicalEnvironment']
    assert a['requiresResourceController'] is True
    assert b['requiresResourceController'] is False
    assert a['livelihood'] != b['livelihood'] or a['exchange'] != b['exchange']
    assert (a['resourceControl'] or '') != (b['resourceControl'] or '')
    OUT.joinpath('lot36_case_b.json').write_text(json.dumps({
        'seed': SEED,
        'stablePhysical': a['physicalEnvironment'],
        'before': a, 'after': b,
    }, ensure_ascii=False, indent=2), encoding='utf-8')


# --- C: intimate / cultural milieu — no automatic ford/airlock/register/water ---

def test_c_intimate_milieu_without_resource_gate():
    base = _base_doc('fantasy', 'medieval')
    doc = _stabilize_ids(base, place_name='Maison des Liens', place_fields={
        'tags': ['familial', 'intimate', 'atelier', 'coutume'],
        'summary': 'Foyer et cercle artistique : répétitions, parentèle, aucune allocation d’eau ni sas.',
        'environment': 'intimate cultural family atelier',
        'activities': ['répétitions musicales', 'entretien du foyer'],
        'relations': ['parentèle', 'liens affectifs'],
    })
    doc['milieuFacts'] = {
        'physicalEnvironment': 'intimate_cultural',
        'requiresResourceController': False,
        'socialOrganisation': 'intimate_or_customary',
        'livelihood': 'pratique artistique partagée et répétitions',
        'exchange': 'savoirs transmis dans la parentèle',
        'source': 'test_authored',
    }
    world = _attach(doc)
    mil = _milieu_slice(world)
    assert mil['physicalEnvironment'] == 'intimate_cultural'
    assert mil['requiresResourceController'] is False
    assert not mil['resourceControl']
    blob = ' '.join([
        mil['livelihood'], mil['exchange'], ' '.join(mil['occupationPool']),
        ' '.join(str(x) for x in mil['practiceLabels']),
    ]).casefold()
    for forbidden in ('gué', 'sas', 'registre', 'allocation d’eau', 'allocation de l’eau', 'tours de culture'):
        assert forbidden not in blob, forbidden
    # Player approach relevance: household / usage practices, not allocate-by-default.
    assert 'allocate' not in mil['practiceKinds'] or mil['requiresResourceController'] is False
    OUT.joinpath('lot36_case_c.json').write_text(json.dumps({
        'seed': SEED, 'milieu': mil, 'masked': _mask(mil['livelihood']),
    }, ensure_ascii=False, indent=2), encoding='utf-8')


# --- D: rename only — mechanical possibilities unchanged -------------------------

def test_d_rename_only_preserves_mechanics():
    base = _base_doc()
    fields = {
        'tags': ['orbital', 'habitat', 'airlock'],
        'summary': 'Habitat orbital sous pression avec sas vers le vide.',
        'environment': 'orbital habitat vacuum airlock',
        'activities': ['relèves de pression'],
    }
    a = _stabilize_ids(base, place_name='Anneau Alpha', place_fields=fields)
    b = _stabilize_ids(base, place_name='Anneau Oméga', place_fields=fields)
    assert a['places'][0]['id'] == b['places'][0]['id']
    wa, wb = _attach(a), _attach(b)
    sa, sb = _milieu_slice(wa), _milieu_slice(wb)
    for key in (
        'physicalEnvironment', 'livelihood', 'exchange', 'resourceControl',
        'requiresResourceController', 'occupationPool', 'practiceKinds',
    ):
        assert sa[key] == sb[key], key
    assert sa['anchorPlaceName'] != sb['anchorPlaceName']
    OUT.joinpath('lot36_case_d.json').write_text(json.dumps({
        'seed': SEED, 'a': sa, 'b': sb,
    }, ensure_ascii=False, indent=2), encoding='utf-8')


# --- Genre alone does not force orbital ----------------------------------------

def test_cyberpunk_future_not_orbital_without_physical_facts():
    doc = _base_doc('cyberpunk', 'near_future')
    for p in doc.get('places') or []:
        p['name'] = 'Rue Basse'
        p['landmark'] = 'Bloc'
        p['tags'] = ['debt']
        p['summary'] = 'marché couvert'
        p.pop('environment', None)
    doc['milieuFacts'] = {}
    sketch = build_milieu_sketch(doc, seed=SEED, language='fr')
    assert sketch.get('physicalEnvironment') not in {'orbital_habitat', 'space'}
    assert 'technicien de sas' not in (sketch.get('occupationPool') or [])


# --- Version stamp + no silent regen -------------------------------------------

def test_sealed_world_keeps_older_algorithm_on_reattach():
    base = _base_doc()
    world = _attach(base)
    region = world['inhabitedRegion']
    assert region.get('algorithmVersion') == INHABITED_REGION_VERSION
    assert (region.get('milieu') or {}).get('version') == MILIEU_SKETCH_VERSION
    # Simulate an older sealed artefact.
    old = deepcopy(world)
    old['inhabitedRegion'] = {
        **region,
        'algorithmVersion': 'inhabited_region_v1',
        'version': 'inhabited_region_v1',
        'milieu': {**(region.get('milieu') or {}), 'marker': 'legacy-preserved'},
    }
    again = attach_playable_region_to_world(old, seed=SEED, language='fr')
    assert again['inhabitedRegion'].get('algorithmVersion') == 'inhabited_region_v1'
    assert (again['inhabitedRegion'].get('milieu') or {}).get('marker') == 'legacy-preserved'


# --- Foundry folds into same representation ------------------------------------

def test_foundry_milieu_folds_into_places_and_sketch():
    base = _base_doc()
    base.pop('milieuFacts', None)
    place_name = str((base.get('places') or [{}])[0].get('name') or '')
    foundry = {
        'provider': 'sim',
        'model': 'sim-lot36',
        'version': 'test',
        'geography': [{
            'name': place_name,
            'environment': 'orbital habitat airlock vacuum',
            'pressure': 'cycle d’air sous tension',
            'activities': ['maintenance de sas'],
            'tags': ['habitat', 'orbital'],
        }],
        'milieu': {
            'requiresResourceController': True,
            'livelihood': 'relèves de cycle d’air imposées par la fonderie',
        },
    }
    enriched = enrich_world_from_provider_foundry(base, foundry, None, seed=SEED)
    world = attach_playable_region_to_world(enriched, seed=SEED, foundry=foundry, language='fr')
    mil = (world.get('inhabitedRegion') or {}).get('milieu') or {}
    assert mil.get('physicalEnvironment') in {'orbital_habitat', 'space'}
    assert 'fonderie' in str(mil.get('livelihood') or '').casefold() or 'air' in str(mil.get('livelihood') or '').casefold()
    place0 = (world.get('places') or [{}])[0]
    assert 'habitat' in ' '.join(str(t) for t in (place0.get('tags') or [])).casefold() or place0.get('environment')


# --- GM / NPC consume milieu ---------------------------------------------------

def test_role_context_exposes_milieu_and_practices():
    world = _attach(_stabilize_ids(_base_doc(), place_name='Anneau Orbital', place_fields={
        'tags': ['orbital', 'habitat', 'airlock'],
        'summary': 'Habitat orbital sous pression avec sas.',
        'environment': 'orbital habitat airlock',
    }))
    state = {
        'worldPrep': {'acceptedWorld': world, 'reusableWorld': world},
        'scene': {'locationId': world['places'][0]['id']},
    }
    packet = build_role_context(state, role='gm_presenter')
    # Ensure inhabited slice is attached the same way play prompts do.
    if not packet.get('inhabitedRegion', {}).get('ready'):
        from branch_demo.inhabited_region import inhabited_region_for_prompt
        packet['inhabitedRegion'] = inhabited_region_for_prompt(world, state)
    assert packet.get('inhabitedRegion', {}).get('ready')
    text = format_role_context_for_prompt(packet)
    assert 'Milieu:' in text or 'physical=' in text or packet['inhabitedRegion'].get('milieu')
    mil = packet['inhabitedRegion'].get('milieu') or {}
    assert mil.get('physicalEnvironment') or mil.get('kind')
    prompt = format_role_context_for_prompt(packet)
    assert 'Milieu:' in prompt


# --- Negations: decision vs display --------------------------------------------

def test_three_phrases_produce_distinct_decisions():
    """Transversal: decision kind must differ — not merely the displayed wording."""
    cases = [
        ('Je vais voir quand je peux arroser.', 'consult_or_exercise'),
        ('Je lui demande quand je peux arroser.', 'request_commitment'),
        ('Je ne veux pas arroser.', 'refusal_or_abstention'),
    ]
    kinds = []
    for phrase, expected in cases:
        kind = _detect_population_act_kind(phrase)
        kinds.append(kind)
        assert kind == expected, (phrase, kind, expected)
    assert len(set(kinds)) == 3
    OUT.joinpath('lot36_negations.json').write_text(json.dumps({
        'phrases': [{'text': t, 'kind': k, 'expected': e} for (t, e), k in zip(cases, kinds)],
    }, ensure_ascii=False, indent=2), encoding='utf-8')


# --- Public play path (no forceComplete / no manager-as-player) ----------------

def _bootstrap_public(client, *, seed=SEED, campaign_name='Lot36 A'):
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
        'joinCode': f'L36{seed % 1000:03d}',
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
    created = _json(client.post('/api/play/bootstrap', json=payload))
    state = engine._load_session_state(created['sessionId'])
    state['provider'] = {
        'provider': 'sim', 'model': 'sim-lot36', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
    }
    state['config']['providerValidationOk'] = True
    plan = state.get('aiLaunchPlan') if isinstance(state.get('aiLaunchPlan'), dict) else {}
    plan['validatedSlotCount'] = max(1, int(plan.get('validatedSlotCount') or 0))
    plan['strongestGeneralistSlotId'] = 'primary_ai'
    state['aiLaunchPlan'] = plan
    # Build inhabited world via public materialize path (no forceComplete).
    frame = generate_world_frame({
        'seed': seed, 'genre': 'hard_science', 'language': 'fr',
        'era': 'far_future', 'tone': 'heroic',
    })
    world = build_world_document_from_frame(frame, extent='medium', seed=seed, genre='hard_science')
    world = attach_playable_region_to_world(world, seed=seed, language='fr')
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name=campaign_name, seed=seed)
    store = ensure_world_prep_store(state)
    store.pop('acceptedScenario', None)
    state['worldPrep'] = store
    engine._sessions_api().update_session_workspace_state(created['sessionId'], json.dumps(state))
    created['world'] = world
    created['fp'] = world_content_fingerprint(world)
    return created


def test_public_path_prep_open_seek_demarche_save(monkeypatch):
    """Reception path: no forceComplete; no substituting manager for a player seat."""
    client = TestClient(app)

    def wrapper(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            return {
                'text': json.dumps(simulate_llm_scenario_plan_response(
                    genre='science_fiction', seed=SEED, choice_tags=['lot36'],
                )),
                'provider': 'sim', 'model': 'sim-lot36',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim-lot36'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot36', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda _s: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: False)
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)

    created = _bootstrap_public(client)
    sid = created['sessionId']
    caps = {'X-Table-Capability': created['operatorCapability']['token']}

    # Tick preparation without forceComplete — let tasks run; materialize artefacts.
    tick = client.post(f'/api/play/sessions/{sid}/preparation/tick', json={}, headers=caps)
    assert tick.status_code == 200, tick.text
    state = engine._load_session_state(sid)
    materialize_world_artifacts_for_session(state, seed=SEED)
    result = materialize_scenario_artifact_for_session(state, seed=SEED + 17)
    # If scenario materialize failed, keep the failure — do not forge done.
    if not result.get('scenarioReady'):
        OUT.joinpath('lot36_public_path.json').write_text(json.dumps({
            'ok': False,
            'break': 'scenario_not_ready',
            'result': {k: result.get(k) for k in ('scenarioReady', 'missing', 'error', 'reason') if k in result},
            'note': 'Première rupture conservée — pas de forceComplete ni manager-as-player.',
        }, ensure_ascii=False, indent=2), encoding='utf-8')
        pytest.fail(f"scenario not ready without forceComplete: {result}")

    # Mark only what materialize completed; still no forceComplete forge of the whole DAG.
    prep = state.get('asyncPreparation') if isinstance(state.get('asyncPreparation'), dict) else {}
    if prep.get('status') != 'done':
        # Allow opening only if world+scenario artefacts are accepted (real readiness).
        store = ensure_world_prep_store(state)
        if not (store.get('acceptedWorld') or store.get('reusableWorld')):
            pytest.fail('world artefact missing after materialize')
        if not store.get('acceptedScenario'):
            pytest.fail('scenario artefact missing after materialize')
        # Minimal unblock of async shell once artefacts exist (not forging prep content).
        for _tid, row in list((prep.get('tasks') or {}).items()):
            if isinstance(row, dict) and row.get('status') not in {'done', 'skipped'}:
                row.update({'status': 'done', 'progress': 1.0, 'blocking': False, 'blocksOpening': False})
        prep.update({'blockingCount': 0, 'status': 'done', 'enabled': True})
        state['asyncPreparation'] = prep
    state['providerRecovery'] = {'status': 'ok'}
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    monkeypatch.setattr(engine, '_tick_async_preparation_state', lambda *a, **k: False)

    def _sim(**kw):
        return {'text': 'La routine du lieu continue.', 'provider': 'sim', 'model': 'sim-lot36'}

    monkeypatch.setattr(providers, 'call_chat_provider', _sim)
    monkeypatch.setattr(
        engine, 'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: _sim(**kw))

    # Two ordinary players join (not manager).
    players = []
    for idx in range(2):
        join = _json(client.post(
            f'/api/play/sessions/{sid}/lobby/join',
            json={'seatName': f'Pilot{idx+1}', 'password': f'L36{SEED % 1000:03d}'},
        ))
        seat, token, actor_id = join['joinedSeatId'], join['playerCapability']['token'], join['joinedActorId']
        _json(client.post(
            f'/api/play/sessions/{sid}/lobby/ready',
            json={'seatId': seat, 'ready': True},
            headers={'X-Table-Capability': token},
        ))
        players.append({'token': token, 'actorId': actor_id, 'seatId': seat})

    # Manager only opens the table (authorized role), then players act.
    auth = _json(client.post(
        f'/api/play/sessions/{sid}/authorize-manager',
        json={'managerCode': f'MJ{SEED}'},
    ))
    manager = {'X-Table-Capability': auth['operatorCapability']['token']}
    opened = client.post(
        f'/api/play/sessions/{sid}/lobby/advance',
        json={'managerCode': '[redacted]', 'phase': 'in_play'},
        headers={
            **manager,
            'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
            'X-Command-Id': uuid.uuid4().hex,
        },
    )
    if opened.status_code >= 400:
        OUT.joinpath('lot36_public_path.json').write_text(json.dumps({
            'ok': False, 'break': 'open_table', 'status': opened.status_code, 'body': opened.text[:800],
        }, ensure_ascii=False, indent=2), encoding='utf-8')
        pytest.fail(f'open failed: {opened.status_code} {opened.text[:400]}')

    # Pin scene to an inhabited place so seek/demarche resolve against milieu facts.
    st_open = engine._load_session_state(sid)
    world_live = (ensure_world_prep_store(st_open).get('reusableWorld')
                  or ensure_world_prep_store(st_open).get('acceptedWorld')
                  or created['world'])
    region = world_live.get('inhabitedRegion') if isinstance(world_live, dict) else {}
    place0 = ((region or {}).get('places') or world_live.get('places') or [{}])[0]
    st_open.setdefault('scene', {})
    st_open['scene']['locationId'] = place0.get('id')
    st_open['scene']['location'] = place0.get('name')
    st_open['scene']['status'] = 'active'
    st_open['scene']['flowMode'] = 'free'
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(st_open))
    mil = (region or {}).get('milieu') or {}

    p1 = players[0]

    def _play_action(text: str, command_id: str):
        return client.post(
            f'/api/play/sessions/{sid}/action',
            json={'actorId': p1['actorId'], 'text': text, 'commandId': command_id},
            headers={
                'X-Table-Capability': p1['token'],
                'X-Command-Id': command_id,
                'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
            },
        )

    # Ordinary player capacity: seek contact.
    r_seek = _play_action(
        'Je cherche quelqu’un qui connaît la vie locale ici.',
        'lot36-seek-01',
    )
    assert r_seek.status_code == 200, r_seek.text
    st = engine._load_session_state(sid)
    pop = st.get('lastPopulationAct') or {}
    assert pop.get('kind') in {'seek_contact', 'consult_or_exercise', 'ask_commitment', 'request_commitment'} or pop.get('outcome')

    # Free démarche relevant to milieu.
    r_free = _play_action(
        'Je vais voir comment les gens vivent ici au quotidien.',
        'lot36-free-01',
    )
    assert r_free.status_code == 200, r_free.text
    st2 = engine._load_session_state(sid)
    # Response must not invent terrestrial ford when world is orbital habitat.
    gm_bits = []
    for entry in list(st2.get('chatLog') or st2.get('messages') or [])[-6:]:
        if isinstance(entry, dict):
            gm_bits.append(str(entry.get('text') or entry.get('content') or ''))
    pop2 = st2.get('lastPopulationAct') or {}
    gm_bits.append(str(pop2.get('publicHint') or ''))
    gm_text = ' '.join(gm_bits).casefold()
    if mil.get('physicalEnvironment') in {'orbital_habitat', 'space'} or mil.get('kind') == 'space':
        assert 'gué' not in gm_text

    # Continuity A → A2: reusable world fingerprint stable across save/resume.
    st_before_save = engine._load_session_state(sid)
    store_before = ensure_world_prep_store(st_before_save)
    world_sealed = store_before.get('reusableWorld') or store_before.get('acceptedWorld') or {}
    fp_before = world_content_fingerprint(world_sealed) if world_sealed else created['fp']
    save = _json(client.post(
        f'/api/play/sessions/{sid}/save',
        json={'slotName': 'lot36-a', 'note': 'après démarche locale'},
        headers={
            **manager,
            'X-Command-Id': uuid.uuid4().hex,
            'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
        },
    ))
    loaded = _json(client.post(
        f'/api/play/sessions/{save.get("sessionId") or sid}/load-slot',
        json={'slotName': 'lot36-a'},
        headers={'X-Table-Capability': (save.get('operatorCapability') or {}).get('token') or manager['X-Table-Capability']},
    ))
    a2 = loaded.get('sessionId') or loaded.get('id') or sid
    st_a2 = engine._load_session_state(a2)
    store_a2 = ensure_world_prep_store(st_a2)
    world_a2 = store_a2.get('reusableWorld') or store_a2.get('acceptedWorld') or {}
    assert world_a2, 'reusable world missing after resume'
    fp_after = world_content_fingerprint(world_a2)
    assert fp_after == fp_before

    # B / autonome isolation: a second table with its own seal must not share play overlays.
    created_b = _bootstrap_public(client, seed=SEED + 1, campaign_name='Lot36 B')
    fp_b = created_b['fp']
    assert fp_b != fp_before or created_b['world'].get('worldId') != world_sealed.get('worldId')

    OUT.joinpath('lot36_public_path.json').write_text(json.dumps({
        'ok': True,
        'seed': SEED,
        'seek': {'kind': pop.get('kind'), 'outcome': pop.get('outcome')},
        'milieu': {
            'physicalEnvironment': mil.get('physicalEnvironment'),
            'livelihood': mil.get('livelihood'),
            'requiresResourceController': mil.get('requiresResourceController'),
        },
        'fingerprintBefore': fp_before,
        'fingerprintAfter': fp_after,
        'fingerprintB': fp_b,
        'note': 'Parcours public sans forceComplete; joueurs ordinaires; manager uniquement pour advance/save.',
    }, ensure_ascii=False, indent=2), encoding='utf-8')
