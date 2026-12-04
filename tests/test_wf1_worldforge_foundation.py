"""WorldForge WF1 — producers, anti-fantasy defaults, prep wiring."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ['DB_PATH'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf1-')) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf1-r-')) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.generation_params import UNSPECIFIED, params_from_payload
from branch_demo.launch_game_generation import normalize_launch_intent
from branch_demo.world_prep_contract import attach_playable_region_to_world, empty_artifact_plan
from branch_demo.world_producers import apply_world_producers, select_producer_ids
from branch_demo.world_studio import generate_world_frame, _genre_data


def test_empty_plan_genre_unspecified_not_fantasy():
    plan = empty_artifact_plan(extent='medium')
    assert plan['genre'] == 'unspecified'
    assert plan['genre'] != 'fantasy'


def test_params_omit_genre_stays_unspecified():
    params = params_from_payload({'complexityLevel': 'medium', 'language': 'fr'})
    assert params['genre']['value'] == UNSPECIFIED
    assert params['genre']['provenance'] == 'default_unspecified'
    assert params['era']['value'] == UNSPECIFIED
    assert params['techLevel']['value'] == UNSPECIFIED


def test_explicit_fantasy_still_allowed():
    params = params_from_payload({'genre': 'fantasy', 'era': 'medieval', 'techLevel': 'iron'})
    assert params['genre']['value'] == 'fantasy'
    assert params['genre']['provenance'] == 'explicit'


def test_genre_data_unspecified_has_no_tavern_or_feudal_cast():
    data = _genre_data('unspecified')
    blob = ' '.join(str(x) for x in (
        data.get('locations') or []
    ) + (data.get('archetypes') or []) + (data.get('institutions') or [])).casefold()
    assert 'tavern' not in blob
    assert 'shrine' not in blob
    assert 'wizard' not in blob
    assert 'cleric' not in blob
    assert 'palace' not in blob


def test_generate_world_frame_without_genre_is_neutral():
    frame = generate_world_frame({'seed': 91001, 'complexityLevel': 'medium', 'language': 'fr'})
    assert frame['preview']['generationParams']['genre']['value'] == UNSPECIFIED
    assert frame['generationParams']['era']['value'] == UNSPECIFIED
    # Neutral archetypes, not fantasy class list.
    archetypes = (frame['record']['game']['characterOptions']['archetypes'])
    assert 'Wizard' not in archetypes
    assert 'Cleric' not in archetypes


def test_normalize_launch_schema_fantasy_becomes_unspecified():
    # Public bootstrap injects fantasy without _explicitFields.
    intent = normalize_launch_intent({'settingGenre': 'fantasy', 'gameTypes': ['adventure']})
    # Without _explicitFields, non-empty settingGenre is treated as explicit today —
    # WF1: when only schema default fantasy is present via explicit-field detection,
    # callers must pass _explicitFields empty AND we treat fantasy-as-default specially.
    # Direct call with settingGenre set marks it explicit — simulate schema default path:
    intent2 = normalize_launch_intent({
        'settingGenre': 'fantasy',
        'gameTypes': ['adventure'],
        '_explicitFields': [],  # empty list: not an explicit table choice
    })
    assert intent2['settingGenre'] == 'unspecified'
    assert intent2['settingGenreSource'] == 'default_unspecified'


def test_producer_selection_by_physical_facts_not_genre():
    hydro = {
        'worldId': 'w.hydro',
        'places': [
            {'id': 'a', 'name': 'N', 'physicalEnvironment': 'terrestrial_breathable',
             'waterLevel': 'high', 'hydrology': {'present': True}},
            {'id': 'b', 'name': 'S', 'physicalEnvironment': 'terrestrial_breathable'},
        ],
        'playableRegion': {'ready': True, 'link': {'fromPlaceId': 'a', 'toPlaceId': 'b'}},
    }
    press = {
        'worldId': 'w.press',
        'places': [
            {'id': 'a', 'name': 'Hab', 'physicalEnvironment': 'pressurized_habitat',
             'pressureStatus': 'differential',
             'crossingInfrastructure': {'kind': 'airlock', 'existence': 'existing'}},
            {'id': 'b', 'name': 'Dock', 'physicalEnvironment': 'vacuum_exposed_dock'},
        ],
        'playableRegion': {'ready': True, 'link': {'fromPlaceId': 'a', 'toPlaceId': 'b'}},
    }
    assert 'causal_geography' in select_producer_ids(hydro)
    assert 'causal_geography' in select_producer_ids(press)
    # No physical barrier facts → no causal geography even with fantasy labels.
    decoy = {
        'worldId': 'w.decoy',
        'genre': 'fantasy',
        'places': [
            {'id': 'a', 'name': 'Gué des Anciens', 'summary': 'Autrefois une rivière et un sas.',
             'physicalEnvironment': 'terrestrial_breathable'},
            {'id': 'b', 'name': 'Bac', 'summary': 'Ferry mythique.',
             'physicalEnvironment': 'terrestrial_breathable'},
        ],
        'playableRegion': {'ready': True, 'link': {'fromPlaceId': 'a', 'toPlaceId': 'b'}},
    }
    assert 'causal_geography' not in select_producer_ids(decoy)


def test_apply_producers_wires_geo_and_societies():
    world = {
        'worldId': 'w.wf1',
        'title': 'WF1 hydro',
        'places': [
            {
                'id': 'place.a', 'name': 'Rive A', 'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'high', 'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': 'existing'},
            },
            {
                'id': 'place.b', 'name': 'Rive B', 'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
            },
        ],
        'institutions': [], 'characters': [], 'constraints': {}, 'categories': {},
        'milieuFacts': {'physicalEnvironment': 'terrestrial_breathable'},
        'playableRegion': {
            'ready': True,
            'link': {'fromPlaceId': 'place.a', 'toPlaceId': 'place.b'},
        },
    }
    out = apply_world_producers(world, seed=91002, language='fr', force=True)
    assert out['worldProducers']['genreUsed'] is False
    geo = out.get('causalGeography') or {}
    assert geo.get('ready') is True
    assert geo.get('mechanism') == 'hydrological_crossing'
    soc = out.get('causalSocieties') or {}
    assert soc.get('ready') is True
    assert len(soc.get('communities') or []) == 2


def test_attach_playable_region_runs_producers_on_structured_world():
    world = {
        'worldId': 'w.attach',
        'title': 'Attach',
        'places': [
            {
                'id': 'place.a', 'name': 'Volume A', 'kind': 'volume',
                'physicalEnvironment': 'pressurized_habitat',
                'pressureStatus': 'differential',
                'crossingInfrastructure': {'kind': 'airlock_or_dock', 'existence': 'existing'},
                'summary': 'Habitat pressurisé.',
            },
            {
                'id': 'place.b', 'name': 'Dock B', 'kind': 'volume',
                'physicalEnvironment': 'vacuum_exposed_dock',
                'summary': 'Dock exposé.',
            },
        ],
        'institutions': [],
        'characters': [
            {'id': 'c1', 'name': 'Ada', 'role': 'tech', 'placeId': 'place.a'},
            {'id': 'c2', 'name': 'Ben', 'role': 'tech', 'placeId': 'place.b'},
        ],
        'constraints': {'genre': 'hard_science'},
        'categories': {},
        'milieuFacts': {'physicalEnvironment': 'orbital_habitat'},
    }
    out = attach_playable_region_to_world(world, seed=91003, language='fr')
    assert (out.get('worldProducers') or {}).get('version') == 'world_producers_v1'
    # Geography may or may not be ready depending on playable pair + facts; societies follow.
    applied_ids = {row.get('id') for row in (out.get('worldProducers') or {}).get('applied') or []}
    assert 'world_hierarchy' in applied_ids
