"""Lot 69: curated evidence, chronology, authority and actual preparation."""
import json
from copy import deepcopy
from pathlib import Path
import pytest
from branch_demo.historical_dossier import (
    validate_dossier, build_documented_world, attach_documented_region, historical_context,
    historical_facts, historical_readiness, validate_applications, validate_cast_names,
    ordinal, date_label, guard_clock,
)
from branch_demo.world_prep_contract import materialize_world_artifacts_for_session, world_readiness
from branch_demo.world_studio import generate_world_frame
from branch_demo.world_campaign_layers import world_content_fingerprint

def dossier():
    return json.loads((Path(__file__).parent / 'fixtures' / 'historical_london_1851.json').read_text(encoding='utf-8'))

def world():
    return attach_documented_region(build_documented_world(dossier()), seed=69)

def state_for(d):
    return {'seed': 69, 'config': {'language': 'fr', 'campaignMode': 'campaign', 'campaignName': 'history'},
            'content': {'world': {'id': 'test', 'title': 'London', 'gameSnapshot': {'historicalMode': 'documented', 'historicalDossier': d}}},
            'scene': {'location': 'Hyde Park'}, 'actors': {'humans': [], 'npcs': [], 'aiPlayers': []},
            'preparedScenario': {'providerWorldFoundry': {'geography': [{'name': 'Invented metro'}]}}}

def test_documented_world_does_not_invent_missing_geography_population_or_past():
    w = world()
    assert world_readiness(w)['ready']
    assert {p['id'] for p in w['places']} == {'hyde-park', 'crystal-palace'}
    assert all(not p.get('routes') for p in w['places'])
    assert all(p['populationMagnitude'] is None for p in w['inhabitedRegion']['places'])
    assert not (w.get('economicModel') or {}).get('accounts')
    assert all(c['historicalStatus'] == 'fiction' for c in w['characters'])
    assert [c['id'] for c in w['categories']['history']['entries']] == ['opening']
    assert not w['playableRegion']['ready']

def test_studio_and_actual_session_preparation_refuse_invention_and_resume():
    d = dossier()
    frame = generate_world_frame({'historicalMode': 'documented', 'historicalDossier': d})
    assert frame['record']['game']['historicalDossier'] == validate_dossier(d)
    s = state_for(d)
    first = materialize_world_artifacts_for_session(s, seed=69)
    assert first['worldReady'], first
    sealed = deepcopy(s['worldPrep']['reusableWorld'])
    s = json.loads(json.dumps(s))
    second = materialize_world_artifacts_for_session(s, seed=70)
    assert second['worldReady'], second
    assert s['worldPrep']['reusableWorld'] == sealed
    bad = state_for(None)
    assert not materialize_world_artifacts_for_session(bad)['worldReady']
    bad = state_for(d)
    bad['scene']['location'] = 'Invented metro'
    assert not materialize_world_artifacts_for_session(bad)['worldReady']

def test_bad_sources_conflicts_and_dates_fail_closed():
    d = dossier()
    d['claims'][0]['evidence'][0]['sourceId'] = 'missing'
    with pytest.raises(ValueError): validate_dossier(d)
    d = dossier()
    claim = deepcopy(d['claims'][3])
    claim.update(id='contradiction', value=True)
    d['claims'].append(claim)
    with pytest.raises(ValueError): validate_dossier(d)
    d = dossier()
    d['claims'][0]['validFrom'] = '1851-02-29'
    with pytest.raises(ValueError): validate_dossier(d)
    d = dossier()
    d['claims'][0]['status'] = 'estimate'
    with pytest.raises(ValueError): validate_dossier(d)

def test_no_future_claims_and_actor_boundary():
    w = world()
    ctx = historical_context(w)
    assert 'metro-unavailable' in {c['id'] for c in ctx['claims']}
    assert not {'metro-open', 'preservation-debate'} & {c['id'] for c in ctx['claims']}
    assert 'hansard' not in {s['id'] for s in ctx['sources']}
    assert 'history.opening' in {c['id'] for c in historical_facts(w)}
    assert 'history.metro-open' not in {c['id'] for c in historical_facts(w)}
    actor = historical_context(w, actor_safe=True)
    assert 'claims' not in actor and 'sources' not in actor
    assert 'london-underground-public-service' in actor['availabilityRestrictions']
    for payload in [
        {'historicalApplications': [{'claimId': 'metro-open', 'status': 'documented'}]},
        {'historicalApplications': [{'claimId': 'metro-unavailable', 'status': 'documented', 'value': True}]},
        {'historicalApplications': [{'claimId': 'metro-unavailable', 'status': 'documented', 'use': 'available'}]},
        {'historicalApplications': [{'claimId': 'metro-unavailable', 'status': 'estimate'}]},
    ]:
        with pytest.raises(ValueError): validate_applications(payload, ctx)
    assert validate_applications({'historicalApplications': [{'claimId': 'metro-unavailable', 'status': 'documented', 'value': False}]}, ctx)['status'] == 'references_validated_not_prose_verified'
    with pytest.raises(ValueError): validate_cast_names({'newNpcs': [{'name': 'Queen Victoria'}]}, w)

def test_calendar_scope_and_tamper():
    w = world()
    assert date_label(ordinal('1500-02-29', 'julian'), 'julian') == '1500-02-29'
    with pytest.raises(ValueError): ordinal('1500-02-29', 'proleptic_gregorian')
    assert date_label(ordinal('-0001-12-31', 'julian')+1, 'julian') == '0000-01-01'
    guard_clock(w, 2880)
    with pytest.raises(ValueError): guard_clock(w, 4320)
    modified = deepcopy(w)
    modified['places'][0]['name'] = 'Anachronistic station'
    assert not historical_readiness(modified)['ready']
    modified = deepcopy(w)
    modified['historicalDossier']['sources'][0]['reference'] += ' modified'
    assert not historical_readiness(modified)['ready']
    assert world_content_fingerprint(modified) != world_content_fingerprint(w)
