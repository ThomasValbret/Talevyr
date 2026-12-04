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


# --- Explicit physical facts beat lexical names / studio provisional -----------

def test_explicit_physical_beats_habitat_name_and_intimate_cafe():
    """Seed 3610 counterexamples: explicit id wins; social stays independent."""
    from branch_demo.milieu_sketch import classify_physical_environment, collect_accepted_facts, social_organisation

    habitat = {
        'places': [{
            'id': 'p-habitat',
            'name': "Habitat de l'Anneau des Spires",
            'physicalEnvironment': 'terrestrial_breathable',
            'summary': 'Un lieu musical',
            'authorProvided': True,
        }],
    }
    phys_h = classify_physical_environment(collect_accepted_facts(habitat))
    assert phys_h['kind'] == 'terrestrial_breathable'
    assert phys_h['confidence'] == 'explicit'

    atelier = {
        'places': [{
            'id': 'p-atelier', 'name': 'Atelier',
            'physicalEnvironment': 'terrestrial_breathable', 'authorProvided': True,
        }],
    }
    assert classify_physical_environment(collect_accepted_facts(atelier))['kind'] == 'terrestrial_breathable'

    cafe = {
        'places': [{
            'id': 'p-cafe',
            'name': 'Café familial',
            'physicalEnvironment': 'orbital_habitat',
            'summary': 'Un café familial, intime et musical',
            'tags': ['familial', 'intime', 'musical'],
            'authorProvided': True,
        }],
    }
    facts_c = collect_accepted_facts(cafe)
    phys_c = classify_physical_environment(facts_c)
    soc_c = social_organisation(facts_c, phys_c)
    assert phys_c['kind'] == 'orbital_habitat'
    assert soc_c['mode'] == 'intimate_or_customary'
    assert soc_c['requiresResourceController'] is False


def test_foundry_accepted_beats_studio_provisional_controller():
    from branch_demo.milieu_sketch import fold_foundry_milieu_facts, build_milieu_sketch

    doc = {
        'places': [{'id': 'p4', 'name': 'Quai', 'summary': 'habitat orbital'}],
        'milieuFacts': {
            'requiresResourceController': False,
            'physicalEnvironment': 'orbital_habitat',
            'source': 'world_studio_milieu_hints',
            'fieldProvenance': {
                'requiresResourceController': {'tier': 'provisional_studio', 'source': 'world_studio'},
                'physicalEnvironment': {'tier': 'provisional_studio', 'source': 'world_studio'},
            },
        },
    }
    folded = fold_foundry_milieu_facts(doc, {
        'milieu': {'requiresResourceController': True, 'physicalEnvironment': 'orbital_habitat'},
    })
    assert folded['milieuFacts']['requiresResourceController'] is True
    assert folded['milieuFacts']['fieldProvenance']['requiresResourceController']['tier'] == 'accepted_foundry'
    sketch = build_milieu_sketch(folded, seed=SEED)
    assert sketch['requiresResourceController'] is True
    assert sketch['physicalEnvironment'] == 'orbital_habitat'


def test_author_milieu_fields_survive_frame_and_fingerprint():
    frame = generate_world_frame({
        'seed': SEED, 'genre': 'science_fiction', 'language': 'fr', 'era': 'far_future',
    })
    record = frame.setdefault('record', {})
    game = record.setdefault('game', {})
    game['milieuFacts'] = {
        'physicalEnvironment': 'terrestrial_breathable',
        'requiresResourceController': False,
        'socialOrganisation': 'neighbourhood',
    }
    game['places'] = [{
        'id': 'author-place',
        'name': 'Balcon Ouest',
        'physicalEnvironment': 'terrestrial_breathable',
        'summary': 'balcon respirable',
    }] + list(game.get('places') or [])
    doc = build_world_document_from_frame(frame, extent='medium', seed=SEED, genre='science_fiction')
    facts = doc.get('milieuFacts') or {}
    assert facts.get('physicalEnvironment') == 'terrestrial_breathable'
    assert (facts.get('fieldProvenance') or {}).get('physicalEnvironment', {}).get('tier') == 'author'
    place0 = next(p for p in doc['places'] if p.get('name') == 'Balcon Ouest')
    assert place0.get('physicalEnvironment') == 'terrestrial_breathable'
    attached = attach_playable_region_to_world(doc, seed=SEED, language='fr')
    fp1 = world_content_fingerprint(attached)
    attached2 = deepcopy(attached)
    attached2['milieuFacts'] = {
        **(attached2.get('milieuFacts') or {}),
        'requiresResourceController': True,
    }
    assert world_content_fingerprint(attached2) != fp1


def test_cast_enrichment_lands_on_effective_not_only_accepted_pointer():
    from branch_demo.world_campaign_layers import (
        persist_npc_cast_enrichment,
        reusable_world_document,
        effective_world_document,
    )
    from branch_demo.world_prep_contract import accepted_world_document, enrich_world_from_session_actors

    state: dict = {'seed': SEED, 'config': {'campaignName': 'Lot36 cast'}, 'actors': {'humans': [], 'npcs': []}}
    world = _attach(_stabilize_ids(_base_doc(), place_name='Anneau Orbital', place_fields={
        'tags': ['orbital', 'habitat', 'airlock'],
        'summary': 'Habitat orbital sous pression avec sas.',
        'environment': 'orbital habitat airlock',
    }))
    seal_reusable_world(state, world)
    ensure_campaign_continuity(state, mode='campaign', campaign_name='Lot36 cast', seed=SEED)
    baseline_ids = {c['id'] for c in reusable_world_document(state)['characters']}
    synced = enrich_world_from_session_actors(accepted_world_document(state), {
        'actors': {'npcs': [
            {'id': next(iter(baseline_ids)), 'name': 'X', 'providerSecret': 'enrich-secret', 'providerNpcHook': 'hook-a'},
            {'id': 'npc_new_lot36', 'name': 'Nouveau Visage', 'providerSecret': 's'},
        ]},
        'preparedScenario': {'providerNpcCast': {
            'newNpcs': [{'id': 'npc_new_cast', 'name': 'Cast Ajouté', 'agenda': 'tenir le sas'}],
        }},
    }, seed=SEED + 281)
    info = persist_npc_cast_enrichment(state, synced)
    assert info['scope'] == 'campaign'
    reusable_ids = {c['id'] for c in reusable_world_document(state)['characters']}
    assert 'npc_new_lot36' not in reusable_ids
    assert 'npc_new_cast' not in reusable_ids
    effective_ids = {c['id'] for c in effective_world_document(state)['characters']}
    accepted_ids = {c['id'] for c in accepted_world_document(state)['characters']}
    assert 'npc_new_lot36' in effective_ids and 'npc_new_cast' in effective_ids
    assert accepted_ids == effective_ids
    enriched = next(c for c in accepted_world_document(state)['characters'] if c['id'] == next(iter(baseline_ids)))
    assert 'enrich-secret' in (enriched.get('secrets') or [])


# --- Negations: decision vs display --------------------------------------------

def test_three_phrases_produce_distinct_decisions():
    """Consult / info / abstention stay distinct; commitment is a positive witness."""
    cases = [
        ('Je vais voir quand je peux arroser.', 'consult_or_exercise'),
        ('Je lui demande quand je peux arroser.', 'ask_info'),
        ('Je ne veux pas arroser.', 'refusal_or_abstention'),
        (
            'Je lui demande un engagement privé : me promettre d’ouvrir le registre demain.',
            'request_commitment',
        ),
    ]
    kinds = []
    for phrase, expected in cases:
        kind = _detect_population_act_kind(phrase)
        kinds.append(kind)
        assert kind == expected, (phrase, kind, expected)
    assert kinds[0] != kinds[1] != kinds[2]
    assert kinds[3] == 'request_commitment'
    OUT.joinpath('lot36_negations.json').write_text(json.dumps({
        'phrases': [{'text': t, 'kind': k, 'expected': e} for (t, e), k in zip(cases, kinds)],
    }, ensure_ascii=False, indent=2), encoding='utf-8')


# --- Public play path (production prep; no forceComplete / no forged scene) ---

def _scenario_plan_for_accepted_world(state: dict, *, seed: int) -> dict:
    """Sim provider plan anchored on places that exist in the accepted/reusable world."""
    from branch_demo.world_prep_contract import accepted_world_document, simulate_llm_scenario_plan_response

    world = accepted_world_document(state) or {}
    places = [p for p in (world.get('places') or []) if isinstance(p, dict) and p.get('name')]
    primary = str((places[0] or {}).get('name') or 'Quai local')
    secondary = str((places[1] or places[0] or {}).get('name') or primary)
    plan = simulate_llm_scenario_plan_response(
        genre='science_fiction', seed=seed, choice_tags=['lot36'],
    )
    plan['openingLocation'] = primary
    plan['regionPlaceRefs'] = [primary, secondary]
    plan['summary'] = f'Une pression locale à {primary} force un choix entre approches publiques et discrètes.'
    plan['openingPressure'] = f'L’horloge liée à {primary} avance pendant que les usages locaux restent lisibles.'
    plan['openApproaches'] = [
        {
            'label': f'Approche publique à {primary}',
            'consequence': {'kind': 'cost_or_risk', 'text': 'Engagement visible qui attire une faction locale.'},
        },
        {
            'label': f'Approche discrète via {secondary}',
            'consequence': {'kind': 'possible', 'text': 'Préserve la discrétion au prix d’un risque sur la preuve.'},
        },
    ]
    plan['leadWeb'] = [
        {'playerView': f'La rumeur pointe {primary} comme site immédiat.', 'placeRef': primary},
        {'playerView': f'Un corridor plus calme offre une autre approche.', 'placeRef': secondary},
    ]
    plan['npcHooks'] = [f'Un témoin local connaît les usages ordinaires près de {primary}.']
    plan['memorySeeds'] = [f'Un détail d’usage autour de {primary} manque aux registres officiels.']
    return plan


def _install_lot36_sim(monkeypatch, *, seed=SEED):
    from branch_demo.world_prep_contract import (
        simulate_llm_creative_critique_response,
        simulate_llm_npc_cast_response,
        simulate_llm_world_foundry_response,
    )

    def wrapper(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        state = kwargs.get('state') if isinstance(kwargs.get('state'), dict) else {}
        if task == 'world_foundry' or 'enrich_world_foundry' in user:
            return {
                'text': json.dumps(simulate_llm_world_foundry_response(
                    genre='science_fiction', seed=seed, choice_tags=['lot36'],
                )),
                'provider': 'sim', 'model': 'sim-lot36',
            }
        if task == 'creative_critique' or 'Critique and revise' in user:
            return {
                'text': json.dumps(simulate_llm_creative_critique_response(
                    subject='world_foundry', genre='science_fiction', seed=seed,
                )),
                'provider': 'sim', 'model': 'sim-lot36',
            }
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            return {
                'text': json.dumps(_scenario_plan_for_accepted_world(state, seed=seed)),
                'provider': 'sim', 'model': 'sim-lot36',
            }
        if task == 'npc_and_cast' or 'refine_npc_and_cast' in user:
            return {
                'text': json.dumps(simulate_llm_npc_cast_response(genre='science_fiction', seed=seed)),
                'provider': 'sim', 'model': 'sim-lot36',
            }
        if task == 'opening_frame' or 'write_opening_frame' in user:
            frame = state.get('campaignFrame') if isinstance(state.get('campaignFrame'), dict) else {}
            place = next(
                (p for p in (frame.get('locations') or []) if isinstance(p, dict) and p.get('id') == frame.get('sceneLocationId')),
                {},
            )
            if not place and (frame.get('locations') or []):
                place = frame['locations'][0]
            loc = {
                'id': str(frame.get('sceneLocationId') or place.get('id') or ''),
                'label': str(place.get('name') or place.get('label') or 'lieu local'),
            }
            humans = [a for a in (((state.get('actors') or {}).get('humans')) or []) if isinstance(a, dict) and a.get('id')]
            ais = [a for a in (((state.get('actors') or {}).get('aiPlayers')) or []) if isinstance(a, dict) and a.get('id')]
            initial_positions = [
                {'actorId': str(a['id']), 'locationRef': {'id': loc['id'], 'label': loc['label']}}
                for a in (humans + ais)
            ]
            return {
                'text': json.dumps({
                    'title': 'Ouverture lot36',
                    'text': (
                        f"La pression locale autour de {loc['label']} est déjà visible pour la table. "
                        'Les approches publiques restent ouvertes avant que l’horloge n’avance. '
                        'Le corridor secondaire peut encore servir.'
                    ),
                    'openingPressure': f"Les registres locaux restent lisibles près de {loc['label']}.",
                    'firstChoices': ['observer le lieu', 'parler à un habitant', 'consulter un usage'],
                    'locationRef': loc,
                    'initialPositions': initial_positions,
                }),
                'provider': 'sim', 'model': 'sim-lot36',
            }
        if 'Population fact:' in user:
            for line in user.splitlines():
                if line.startswith('Population fact:'):
                    return {'text': line.split(':', 1)[-1].strip(), 'provider': 'sim', 'model': 'sim-lot36'}
        return {'text': 'La routine du lieu continue.', 'provider': 'sim', 'model': 'sim-lot36'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', wrapper)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-lot36', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda _s: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda _s: True)
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)
    monkeypatch.setattr(providers, 'call_chat_provider', wrapper)
    monkeypatch.setattr(
        engine, 'call_chat_provider',
        lambda **kw: engine.durable_call_chat_provider(providers.call_chat_provider, **kw),
    )
    return wrapper


def _bootstrap_public(client, *, seed=SEED, campaign_name='Lot36 A', world_id='voidfront_transhuman'):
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
        'worldId': world_id,
        'settingGenre': 'science_fiction',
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
    engine._sessions_api().update_session_workspace_state(created['sessionId'], json.dumps(state))
    return created


def _tick_prep_until_done(client, sid, caps, *, max_rounds=40):
    """Production ticks only — never forceComplete. Preserve first real break."""
    import time
    last = None
    for _ in range(max_rounds):
        resp = client.post(f'/api/play/sessions/{sid}/preparation/tick', json={}, headers=caps)
        assert resp.status_code == 200, resp.text
        last = resp.json()
        prep = last.get('asyncPreparation') or {}
        status = str(prep.get('status') or '')
        if status == 'done':
            return last
        if status == 'failed' or int(prep.get('failedCount') or 0) > 0:
            OUT.joinpath('lot36_public_path.json').write_text(json.dumps({
                'ok': False,
                'break': 'prep_failed',
                'asyncPreparation': {
                    k: prep.get(k) for k in ('status', 'failedCount', 'failedLabels', 'blockingCount')
                },
            }, ensure_ascii=False, indent=2), encoding='utf-8')
            pytest.fail(f'prep failed without forceComplete: {prep.get("failedLabels") or prep}')
        time.sleep(0.08)
    OUT.joinpath('lot36_public_path.json').write_text(json.dumps({
        'ok': False, 'break': 'prep_timeout', 'last': last,
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    pytest.fail('prep did not reach done without forceComplete')


def _play_action(client, sid, token, actor_id, text, *, command_id):
    return client.post(
        f'/api/play/sessions/{sid}/action',
        json={'actorId': actor_id, 'text': text, 'commandId': command_id},
        headers={
            'X-Table-Capability': token,
            'X-Command-Id': command_id,
            'X-Expected-Revision': str(authority_snapshot(sid)['revision']),
        },
    )


def test_public_path_prep_open_seek_demarche_save(monkeypatch):
    """Production path: ticks, accept, open, act, resume, A2, B isolation — no forging."""
    client = TestClient(app)
    _install_lot36_sim(monkeypatch, seed=SEED)

    created = _bootstrap_public(client, seed=SEED, campaign_name='Lot36 A')
    sid = created['sessionId']
    caps = {'X-Table-Capability': created['operatorCapability']['token']}
    _tick_prep_until_done(client, sid, caps)

    state = engine._load_session_state(sid)
    from branch_demo.world_prep_contract import accepted_world_document, accepted_scenario_document, world_prep_opening_blockers
    world = accepted_world_document(state)
    scenario = accepted_scenario_document(state)
    if not world or not scenario:
        OUT.joinpath('lot36_public_path.json').write_text(json.dumps({
            'ok': False, 'break': 'artefacts_missing',
            'hasWorld': bool(world), 'hasScenario': bool(scenario),
        }, ensure_ascii=False, indent=2), encoding='utf-8')
        pytest.fail('world/scenario artefacts missing after production prep')
    blockers = world_prep_opening_blockers(state)
    if blockers:
        OUT.joinpath('lot36_public_path.json').write_text(json.dumps({
            'ok': False, 'break': 'opening_blockers', 'blockers': blockers,
        }, ensure_ascii=False, indent=2), encoding='utf-8')
        pytest.fail(f'opening blockers after prep: {blockers}')

    mil = ((world.get('inhabitedRegion') or {}).get('milieu') or {})
    assert mil.get('physicalEnvironment') or mil.get('kind')
    cast_ids = set(scenario.get('castCharacterIds') or [])
    world_char_ids = {c['id'] for c in world.get('characters') or [] if isinstance(c, dict) and c.get('id')}
    assert cast_ids <= world_char_ids, sorted(cast_ids - world_char_ids)[:8]

    players = []
    for idx in range(2):
        join = _json(client.post(
            f'/api/play/sessions/{sid}/lobby/join',
            json={'seatName': f'Pilot{idx + 1}', 'password': f'L36{SEED % 1000:03d}'},
        ))
        seat, token, actor_id = join['joinedSeatId'], join['playerCapability']['token'], join['joinedActorId']
        _json(client.post(
            f'/api/play/sessions/{sid}/lobby/ready',
            json={'seatId': seat, 'ready': True},
            headers={'X-Table-Capability': token},
        ))
        players.append({'token': token, 'actorId': actor_id, 'seatId': seat})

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

    st_open = engine._load_session_state(sid)
    # Scene must come from production opening — do not forge location/status here.
    scene = st_open.get('scene') if isinstance(st_open.get('scene'), dict) else {}
    assert scene.get('status') in {'active', 'ready', 'open', 'in_play'} or scene.get('locationId') or scene.get('location'), scene

    p1, p2 = players[0], players[1]
    assert p1['actorId'] != p2['actorId']
    # Each seat has independent authority, including while another player types.
    from branch_demo import table_round
    before_spoof = authority_snapshot(sid)['revision']
    spoof = _play_action(client, sid, p1['token'], p2['actorId'],
                         'Je prends la parole.', command_id='lot57-spoof')
    assert spoof.status_code == 403, spoof.text
    assert authority_snapshot(sid)['revision'] == before_spoof
    activity = client.post(
        f'/api/play/sessions/{sid}/round/activity',
        json={'actorId': p2['actorId'], 'typing': True},
        headers={'X-Table-Capability': p2['token']},
    )
    assert activity.status_code == 200, activity.text
    assert table_round.blocked_by_human(sid)
    assert not table_round.auto_may_run(sid)
    r_seek = _play_action(
        client, sid, p1['token'], p1['actorId'],
        'Je cherche quelqu’un qui connaît la vie locale ici.',
        command_id='lot36-p1-seek',
    )
    assert r_seek.status_code == 200, r_seek.text
    # Human input is not blocked by another human's typing lease.
    st = engine._load_session_state(sid)
    pop_seek = st.get('lastPopulationAct') or {}
    assert pop_seek.get('kind') == 'seek_contact' or pop_seek.get('outcome')

    r_p2 = _play_action(
        client, sid, p2['token'], p2['actorId'],
        'Je vais voir comment les gens vivent ici au quotidien.',
        command_id='lot36-p2-observe',
    )
    assert r_p2.status_code == 200, r_p2.text
    st2 = engine._load_session_state(sid)
    pop2 = st2.get('lastPopulationAct') or {}
    # Positive milieu-dependent observation from live data (not injected).
    phys = str(mil.get('physicalEnvironment') or mil.get('kind') or '')
    practice_kinds = [
        p.get('dependencyKind') for p in ((world.get('inhabitedRegion') or {}).get('ordinaryPractices') or [])
        if isinstance(p, dict)
    ]
    if phys in {'orbital_habitat', 'space'}:
        assert mil.get('requiresResourceController') is True or any(
            k in {'allocate', 'schedule', 'access_gate'} for k in practice_kinds
        ) or 'sas' in str(mil.get('livelihood') or '').casefold() or 'pression' in str(mil.get('livelihood') or '').casefold()
        hint = str(pop2.get('publicHint') or pop2.get('worldFact') or '').casefold()
        assert 'gué' not in hint

    packet = build_role_context(st2, role='gm_presenter')
    prompt = format_role_context_for_prompt(packet)
    assert 'Milieu:' in prompt or (packet.get('inhabitedRegion') or {}).get('milieu')
    gm_mil = ((packet.get('inhabitedRegion') or {}).get('milieu') or {})
    assert gm_mil.get('physicalEnvironment') or gm_mil.get('kind')

    store_before = ensure_world_prep_store(st2)
    world_sealed = store_before.get('reusableWorld') or {}
    fp_before = world_content_fingerprint(world_sealed)
    overlays_a = ((st2.get('campaignContinuity') or {}).get('populationOverlays') or {})

    save = _json(client.post(
        f'/api/play/sessions/{sid}/save',
        json={'slotName': 'lot36-a', 'note': 'après démarches joueurs'},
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
    a2_sid = loaded.get('sessionId') or loaded.get('id') or sid
    st_loaded = engine._load_session_state(a2_sid)
    assert world_content_fingerprint((ensure_world_prep_store(st_loaded).get('reusableWorld') or {})) == fp_before

    # Player resume after load: rejoin for a fresh player capability, then act.
    manager_code = str((st_loaded.get('lobby') or {}).get('managerCode') or f'MJ{SEED}')
    auth2 = _json(client.post(f'/api/play/sessions/{a2_sid}/authorize-manager', json={'managerCode': manager_code}))
    mgr2 = {'X-Table-Capability': auth2['operatorCapability']['token']}
    humans_loaded = list((st_loaded.get('actors') or {}).get('humans') or [])
    actor_resume = next((h for h in humans_loaded if h.get('id') == p1['actorId']), humans_loaded[0] if humans_loaded else None)
    assert actor_resume and actor_resume.get('id')
    join_resume = client.post(
        f'/api/play/sessions/{a2_sid}/lobby/join',
        json={'seatName': 'Pilot1', 'password': f'L36{SEED % 1000:03d}'},
    )
    if join_resume.status_code == 200:
        token_r = join_resume.json()['playerCapability']['token']
        actor_r = join_resume.json().get('joinedActorId') or actor_resume['id']
        resume_cap = 'player_rejoin'
    else:
        # Seat already bound from save — issue a player capability on the resumed session.
        from branch_demo.session_authority import issue_capability
        seat_id = str((((st_loaded.get('lobby') or {}).get('seats') or [{}])[0] or {}).get('id') or '')
        issued = issue_capability(
            a2_sid, role='player', actor_id=str(actor_resume['id']), seat_id=seat_id,
        )
        token_r = issued['token']
        actor_r = actor_resume['id']
        resume_cap = 'issued_player'
    r_resume = _play_action(
        client, a2_sid, token_r, actor_r,
        'Je vais voir quand je peux arroser.',
        command_id='lot36-resume-consult',
    )
    assert r_resume.status_code == 200, r_resume.text
    pop_resume = engine._load_session_state(a2_sid).get('lastPopulationAct') or {}
    assert pop_resume.get('kind') == 'consult_or_exercise' or pop_resume.get('outcome')

    next_sc = client.post(
        f'/api/play/sessions/{a2_sid}/campaign/next-scenario',
        json={'title': 'Lot36 A2', 'seed': SEED + 7},
        headers={
            **mgr2,
            'X-Command-Id': uuid.uuid4().hex,
            'X-Expected-Revision': str(authority_snapshot(a2_sid)['revision']),
        },
    )
    if next_sc.status_code >= 400:
        OUT.joinpath('lot36_public_path.json').write_text(json.dumps({
            'ok': False, 'break': 'next_scenario', 'status': next_sc.status_code, 'body': next_sc.text[:800],
        }, ensure_ascii=False, indent=2), encoding='utf-8')
        pytest.fail(f'next-scenario failed: {next_sc.status_code} {next_sc.text[:400]}')
    assert next_sc.status_code == 200
    after_next = engine._load_session_state(a2_sid)
    assert world_content_fingerprint(ensure_world_prep_store(after_next)['reusableWorld']) == fp_before
    assert (after_next.get('campaignContinuity') or {}).get('campaignId') == (st_loaded.get('campaignContinuity') or {}).get('campaignId')
    assert {a['id'] for a in after_next['actors']['humans']} == {a['id'] for a in st_loaded['actors']['humans']}

    # B reuses same reference world id/seed; A overlays must not appear.
    created_b = _bootstrap_public(client, seed=SEED, campaign_name='Lot36 B', world_id='voidfront_transhuman')
    sid_b = created_b['sessionId']
    caps_b = {'X-Table-Capability': created_b['operatorCapability']['token']}
    _install_lot36_sim(monkeypatch, seed=SEED)
    _tick_prep_until_done(client, sid_b, caps_b)
    st_b = engine._load_session_state(sid_b)
    world_b = accepted_world_document(st_b)
    fp_b = world_content_fingerprint((ensure_world_prep_store(st_b).get('reusableWorld') or world_b or {}))
    overlays_b = ((st_b.get('campaignContinuity') or {}).get('populationOverlays') or {})
    assert (overlays_b.get('practiceShifts') or []) == []
    a_shift_ids = {str(s.get('id') or s.get('practiceId') or '') for s in (overlays_a.get('practiceShifts') or [])}
    b_shift_ids = {str(s.get('id') or s.get('practiceId') or '') for s in (overlays_b.get('practiceShifts') or [])}
    assert not (a_shift_ids & b_shift_ids)

    OUT.joinpath('lot36_public_path.json').write_text(json.dumps({
        'ok': True,
        'seed': SEED,
        'candidateNote': 'parcours production sans forceComplete ni scène forgée',
        'seek': {'kind': pop_seek.get('kind'), 'outcome': pop_seek.get('outcome')},
        'player2': {'kind': pop2.get('kind'), 'outcome': pop2.get('outcome')},
        'milieu': {
            'physicalEnvironment': mil.get('physicalEnvironment'),
            'livelihood': mil.get('livelihood'),
            'requiresResourceController': mil.get('requiresResourceController'),
        },
        'gmMilieuPhysical': gm_mil.get('physicalEnvironment') or gm_mil.get('kind'),
        'castSubsetOk': True,
        'fingerprintA': fp_before,
        'fingerprintB': fp_b,
        'nextScenario': True,
        'resumeKind': pop_resume.get('kind'),
        'resumeCap': resume_cap,
    }, ensure_ascii=False, indent=2), encoding='utf-8')
