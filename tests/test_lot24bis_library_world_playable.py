"""Lot24 bis — library worlds become structurally playable without paid foundry."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

_TMP = tempfile.mkdtemp(prefix='talevyr-lot24bis-library-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
from branch_demo.content import get_pack, list_catalog
from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo.world_prep_contract import (
    accepted_world_document,
    enrich_world_from_session_actors,
    materialize_world_artifacts_for_session,
    world_prep_opening_blockers,
)

WORLD_DIR = Path(__file__).resolve().parents[1] / 'branch_demo_content' / 'worlds'
LIBRARY_WORLD_IDS = sorted(p.stem for p in WORLD_DIR.glob('*.json'))


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _caps(created: dict) -> dict:
    return {'X-Table-Capability': created['operatorCapability']['token']}


def _setting_from_pack(pack) -> str:
    """Map pack tags/hints to a launch setting without per-id special cases."""
    tags = {str(t).lower().replace('-', '_') for t in (pack.game.get('sceneTags') or [])}
    hints = {str(t).lower().replace('-', '_') for t in (getattr(pack.module, 'themeHints', None) or [])}
    joined = tags | hints
    if joined & {'transhuman', 'scifi', 'science_fiction', 'hard_science', 'mesh'}:
        return 'science_fiction'
    if 'cyberpunk' in joined or 'cyber' in joined:
        return 'cyberpunk'
    if joined & {'noir', 'urban', 'contemporary', 'realistic'}:
        return 'realistic'
    if 'steampunk' in joined:
        return 'steampunk'
    return 'fantasy'


def _state_for_pack(pack, *, seed: int = 2310):
    snap = engine._pack_snapshot(pack)
    setting = _setting_from_pack(pack)
    return {
        'seed': seed,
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


@pytest.mark.parametrize('world_id', LIBRARY_WORLD_IDS)
def test_catalog_world_structural_prep_keeps_starting_locations(world_id):
    assert world_id in {row['id'] for row in list_catalog()['worlds']}
    pack = get_pack('worlds', world_id)
    starts = [str(x) for x in (pack.game.get('startingLocations') or []) if str(x).strip()]
    assert starts, f'{world_id} fixture must expose startingLocations'
    wp = materialize_world_artifacts_for_session(_state_for_pack(pack), seed=2310)
    assert wp.get('worldReady') is True, (world_id, wp.get('readiness'))
    world = wp.get('world') or {}
    place_names = {str(p.get('name') or '') for p in (world.get('places') or [])}
    for start in starts:
        assert start in place_names, (world_id, start, sorted(place_names))
    # No provider foundry was required for structural acceptance.
    assert not ((wp.get('world') or {}).get('categories') or {}).get('geography', {}).get('creativeSource')


def test_voidfront_library_bootstrap_prep_save_reload_without_simulated_foundry():
    client = TestClient(app)
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': 'Lot24bis voidfront',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'stagedLaunch': True,
        'waitForPlayers': False,
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': 2310,
        'managerCode': 'MJVF24',
        'joinCode': 'VF24',
        'asyncPreparationSpeed': 'test',
        'worldId': 'voidfront_transhuman',
        'scenarioMode': 'generate',
        'settingGenre': 'science_fiction',
        'era': 'far_future',
        'gameTypes': ['adventure'],
        'generationCostPolicy': normalize_generation_cost_policy({'profile': 'balanced'}),
        'embeddingPlan': {
            'enabled': True, 'provider': 'none', 'model': 'poor',
            'retrievalMode': 'poor_grep', 'topK': 4, 'chunkSize': 360,
        },
    }))
    sid = created['sessionId']
    caps = _caps(created)
    pack_starts = list((((created['state'].get('content') or {}).get('world') or {}).get('gameSnapshot') or {}).get('startingLocations') or [])
    assert 'Ganymede Dock Nine' in pack_starts

    forced = _json(client.post(
        f'/api/play/sessions/{sid}/preparation/tick',
        json={'forceComplete': True},
        headers=caps,
    ))
    assert forced['asyncPreparation']['blockingCount'] == 0 or forced['asyncPreparation']['status'] in {'done', 'running'}

    state = engine._load_session_state(sid)
    world_art = ((state.get('preparationArtifacts') or {}).get('tasks') or {}).get('world_context') or {}
    assert world_art.get('effectApplied') is True, world_art.get('facts')
    world = accepted_world_document(state)
    assert world
    assert world['constraints']['genre'] == 'science_fiction'
    assert world['constraints']['techLevel'] == 'posthuman'
    assert world['constraints']['magicLevel'] == 'none'
    place_names = {p.get('name') for p in world['places']}
    for start in pack_starts:
        assert start in place_names
    completion = world.get('packCompletion') or {}
    assert 'geography' in (completion.get('generatedSections') or [])
    assert 'institutions' in (completion.get('generatedSections') or [])
    assert set(completion.get('preservedStartingLocations') or []) >= set(pack_starts)

    # Save / reload from durable store.
    reloaded = engine._load_session_state(sid)
    world2 = accepted_world_document(reloaded)
    assert world2 and world2['worldId'] == world['worldId']
    assert {p.get('name') for p in world2['places']} >= set(pack_starts)
    assert world2['constraints']['techLevel'] == 'posthuman'
    # world_context no longer blocks the chain after acceptance.
    blockers = world_prep_opening_blockers(reloaded)
    assert 'Monde préparé non accepté' not in blockers


def test_author_npc_keeps_fourth_place_id_through_enrich_and_resume():
    places = [
        {'id': 'place.a', 'name': 'Alpha Gate'},
        {'id': 'place.b', 'name': 'Beta Ring'},
        {'id': 'place.c', 'name': 'Gamma Yard'},
        {'id': 'place.d', 'name': 'Delta Quay'},
    ]
    custom_game = {
        'summary': 'Complete authored station with four distinct decks.',
        'frame': {
            'genre': 'hard_science',
            'era': 'far_future',
            'techLevel': 'hard_science',
            'magicLevel': 'none',
            'tone': 'heroic',
            'secrecy': 'open',
            'complexityLevel': 'medium',
        },
        'places': places,
        'startingLocations': ['Alpha Gate', 'Beta Ring'],
        'npcs': [
            {
                'id': 'char.witness.four',
                'name': 'Witness Four',
                'role': 'witness',
                'summary': 'Assigned to the fourth deck by the author.',
                'placeId': 'place.d',
            },
        ],
        'worldFoundry': {
            'premise': 'Complete authored station with four distinct decks.',
            'regions': [
                {'name': row['name'], 'function': 'hub', 'pressure': 'scarcity', 'landmark': row['name']}
                for row in places
            ],
            'factions': [
                {'name': 'Deck Authority', 'agenda': 'keep air', 'method': 'schedules', 'weakness': 'debt', 'signature': 'gauges'},
            ],
            'invariants': ['Life support remains a physical law.'],
        },
    }
    state = {
        'seed': 2499,
        'content': {
            'world': {
                'id': 'custom_four_decks',
                'title': 'Four Deck Station',
                'summary': custom_game['summary'],
                'gameSnapshot': custom_game,
            },
        },
        'config': {
            'launchIntent': {
                'settingGenre': 'hard_science',
                'era': 'far_future',
                'gameTypes': ['investigation'],
            },
        },
        'actors': {
            'npcs': [
                {
                    'id': 'char.witness.four',
                    'name': 'Witness Four',
                    'placeId': 'place.d',
                    'summary': 'Still on Delta Quay.',
                },
            ],
            'humans': [],
            'aiPlayers': [],
        },
        'preparedScenario': {},
        'meta': {},
    }
    wp = materialize_world_artifacts_for_session(state, seed=2499)
    assert wp.get('worldReady') is True, wp.get('readiness')
    world = wp['world']
    witness = next(c for c in world['characters'] if c.get('id') == 'char.witness.four')
    assert witness['placeId'] == 'place.d'

    enriched = enrich_world_from_session_actors(world, state, seed=2499)
    witness2 = next(c for c in enriched['characters'] if c.get('id') == 'char.witness.four')
    assert witness2['placeId'] == 'place.d'

    # Persist accepted world then resume without regenerating.
    store = state.setdefault('worldPrep', {})
    store['acceptedWorld'] = enriched
    plan = store.setdefault('plan', {'extent': 'medium', 'genre': 'hard_science', 'steps': {}})
    steps = plan.setdefault('steps', {})
    steps['present_state'] = {'accepted': True, 'status': 'accepted'}
    resumed = materialize_world_artifacts_for_session(state, seed=2499)
    assert resumed.get('resumed') is True
    witness3 = next(c for c in resumed['world']['characters'] if c.get('id') == 'char.witness.four')
    assert witness3['placeId'] == 'place.d'
