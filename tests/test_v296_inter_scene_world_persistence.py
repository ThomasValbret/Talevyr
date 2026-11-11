from __future__ import annotations

import importlib
import json
import os
import sys
import uuid
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.canonical_consequences import apply_canonical_consequence
from branch_demo.scene_affordances import ensure_scene_opportunity_runtime
from branch_demo.world_continuity import (
    build_world_continuity_prompt_frame,
    ensure_world_continuity_runtime,
    public_world_continuity_bundle,
    restore_scene_opportunities_from_continuity,
    transition_world_scene,
    world_continuity_summary,
)


def _base_state() -> dict:
    state = {
        'version': 'table_vivante_rpg_v6',
        'meta': {'language': 'fr', 'generationCostProfile': 'balanced'},
        'config': {'language': 'fr'},
        'turn': 0,
        'scene': {
            'id': 'scene_opening',
            'location': 'Archives du Pont',
            'objective': 'Comprendre qui efface les registres.',
            'danger': 'Le personnel commence à fermer les salles.',
            'status': 'active',
            'round': 1,
            'turnCursor': 0,
            'progress': 0,
            'threat': 0,
        },
        'actors': {
            'humans': [{'id': 'human_1', 'name': 'Maelin', 'type': 'human', 'role': 'player'}],
            'aiPlayers': [],
            'npcs': [
                {
                    'id': 'npc_clerk',
                    'name': 'Iven Dask',
                    'type': 'npc',
                    'role': 'clerk',
                    'conditions': [],
                    'liveControl': {'agenda': 'préserver les registres compromis'},
                    'npcFrame': {
                        'locationAnchors': ['Archives du Pont'],
                        'initiativeHooks': [
                            {'kind': 'hide_evidence', 'label': 'déplace un registre compromettant', 'trigger': 'si le temps passe'},
                        ],
                    },
                },
                {
                    'id': 'npc_runner',
                    'name': 'Sera Venn',
                    'type': 'npc',
                    'role': 'courier',
                    'conditions': [],
                    'liveControl': {'agenda': 'porter un message au quai'},
                    'npcFrame': {
                        'locationAnchors': ['Quai des Brumes'],
                        'initiativeHooks': [
                            {'kind': 'carry_message', 'label': 'porte un message à un contact', 'trigger': 'à la prochaine occasion'},
                        ],
                    },
                },
            ],
        },
        'preparedScenario': {
            'fronts': [
                {'id': 'clerks', 'name': 'Le bureau des scellés', 'drive': 'efface les preuves compromettantes'},
                {'id': 'watch', 'name': 'La garde du pont', 'drive': 'resserre les accès au quartier'},
            ],
        },
        'content': {'ruleset': {'id': 'graphwrite_investigation'}},
        'automaticGameGeneration': {
            'completeMinimum': True,
            'intent': {'settingGenre': 'realistic', 'gameTypes': ['investigation', 'horror']},
        },
        'openingSceneFrame': {'text': 'Les archives sentent le papier humide et la cire froide.'},
        'worldMemory': {
            'version': 'lightweight_world_memory_v1',
            'policy': 'session_ephemeral',
            'currentSceneNo': 1,
            'currentLocationId': 'archives_du_pont',
            'locations': {},
            'entries': [],
        },
        'ludicQualityRuntime': {'gmBeatCount': 3},
    }
    opportunity = ensure_scene_opportunity_runtime(state)
    key = opportunity['sceneKey']
    opportunity['details'] = {
        'detail_broken_latch': {
            'id': 'detail_broken_latch',
            'sceneKey': key,
            'source': 'player_consequence',
            'kind': 'access',
            'summary': 'Le loquet de la fenêtre a été forcé par Maelin.',
            'status': 'engaged',
            'disposition': 'deepen',
            'interestCount': 2,
            'presentedCount': 1,
            'threadId': 'thread_window',
            'createdBeat': 1,
            'lastPresentedBeat': 2,
            'lastEngagedBeat': 3,
        },
        'detail_wax_smell': {
            'id': 'detail_wax_smell',
            'sceneKey': key,
            'source': 'ambient',
            'kind': 'sensory',
            'summary': 'Une odeur de cire chaude persiste près du pupitre vide.',
            'status': 'observed',
            'disposition': 'texture',
            'interestCount': 0,
            'presentedCount': 1,
            'threadId': '',
            'createdBeat': 1,
            'lastPresentedBeat': 1,
            'lastEngagedBeat': -999,
        },
    }
    opportunity['threads'] = {
        'thread_window': {
            'id': 'thread_window',
            'detailId': 'detail_broken_latch',
            'title': 'La fenêtre forcée',
            'summary': 'Quelqu’un peut désormais entrer par la fenêtre des archives.',
            'status': 'active',
            'interestCount': 2,
            'linkedFront': 'Le bureau des scellés',
            'optional': True,
            'canonical': False,
        }
    }
    state['sceneOpportunityRuntime'] = opportunity
    state['worldMemory']['entries'] = [
        {
            'id': 'wm_forced_window',
            'kind': 'physical_consequence',
            'locationId': 'archives_du_pont',
            'locationName': 'Archives du Pont',
            'summary': 'La fenêtre latérale ne ferme plus correctement.',
            'causeSummary': 'Maelin a forcé le loquet.',
            'persistence': 'session',
            'tags': ['player_consequence', 'access'],
        }
    ]
    return state


def test_runtime_initializes_clock_locations_fronts_and_npcs() -> None:
    state = _base_state()
    runtime = ensure_world_continuity_runtime(state)
    assert runtime['clock']['label'].endswith('08:00')
    assert runtime['currentScene']['locationId'] == 'archives_du_pont'
    assert len(runtime['fronts']) == 2
    assert set(runtime['npcs']) == {'npc_clerk', 'npc_runner'}
    assert runtime['locations']['archives_du_pont']['visitCount'] == 1


def test_transition_archives_scene_advances_time_and_resets_scene() -> None:
    state = _base_state()
    ensure_world_continuity_runtime(state)
    frame = transition_world_scene(
        state,
        location='Quai des Brumes',
        objective='Retrouver le passeur.',
        danger='La marée monte.',
        reason='traversée du quartier',
        elapsed_minutes=180,
        npc_moves=[{'actorId': 'npc_runner', 'location': 'Quai des Brumes', 'reason': 'livraison'}],
    )
    summary = world_continuity_summary(state)
    assert frame['clock']['elapsedMinutes'] == 180
    assert state['scene']['location'] == 'Quai des Brumes'
    assert state['scene']['round'] == 1 and state['scene']['progress'] == 0
    assert summary['archivedSceneCount'] == 1
    assert summary['stats']['sceneTransitions'] == 1
    assert summary['stats']['minutesAdvanced'] == 180
    assert state['worldMemory']['currentSceneNo'] == 2
    assert any(row['kind'] == 'scene_transitioned' for row in state['canonicalTimeline']['events'])


def test_same_location_scene_shift_advances_time_without_fake_revisit() -> None:
    state = _base_state()
    runtime = ensure_world_continuity_runtime(state)
    initial_visits = runtime['locations']['archives_du_pont']['visitCount']
    frame = transition_world_scene(
        state,
        location='Archives du Pont',
        objective='Reprendre l’examen après une courte pause.',
        elapsed_minutes=45,
        reason='pause puis reprise dans la même salle',
    )
    summary = world_continuity_summary(state)
    assert frame['locationChanged'] is False
    assert frame['firstVisit'] is False
    assert 'La scène reprend' in frame['publicText']
    assert 'Vous revenez' not in frame['publicText']
    assert summary['locations']['archives_du_pont']['visitCount'] == initial_visits
    assert summary['stats']['locationRevisits'] == 0


def test_public_location_state_is_human_readable() -> None:
    state = _base_state()
    ensure_world_continuity_runtime(state)
    apply_canonical_consequence(
        state,
        family='location_state',
        consequence_id='archives_du_pont',
        data={'locationId': 'archives_du_pont', 'label': 'Archives du Pont', 'condition': 'searched_and_disturbed', 'accessible': True},
        summary='Les archives ont été fouillées et dérangées.',
        source='v296_test',
    )
    transition_world_scene(state, location='Quai des Brumes', elapsed_minutes=30)
    frame = transition_world_scene(state, location='Archives du Pont', elapsed_minutes=90)
    assert 'condition=' not in frame['publicText']
    assert 'accessible=' not in frame['publicText']
    assert 'fouillé et dérangé' in frame['publicText']
    assert 'l’accès reste possible' in frame['publicText']


def test_return_restores_persistent_elements_but_transient_texture_expires() -> None:
    state = _base_state()
    ensure_world_continuity_runtime(state)
    transition_world_scene(state, location='Quai des Brumes', elapsed_minutes=60, reason='aller au quai')
    ensure_scene_opportunity_runtime(state)
    restore_scene_opportunities_from_continuity(state)
    # More than the 720-minute transient lifetime passes before the return.
    transition_world_scene(state, location='Archives du Pont', elapsed_minutes=900, reason='retour le lendemain')
    ensure_scene_opportunity_runtime(state)
    restored = restore_scene_opportunities_from_continuity(state)
    runtime = state['worldContinuityRuntime']
    broken = runtime['elements']['detail_broken_latch']
    wax = runtime['elements']['detail_wax_smell']
    assert broken['status'] != 'expired'
    assert wax['status'] == 'expired'
    assert restored['restoredCount'] == 1
    restored_rows = [row for row in state['sceneOpportunityRuntime']['details'].values() if row.get('source') == 'world_continuity']
    assert any('loquet' in row['summary'] for row in restored_rows)
    assert all('cire chaude' not in row['summary'] for row in restored_rows)


def test_revisit_does_not_repair_canonical_location_state() -> None:
    state = _base_state()
    ensure_world_continuity_runtime(state)
    apply_canonical_consequence(
        state,
        family='location_state',
        consequence_id='archives_du_pont',
        data={'locationId': 'archives_du_pont', 'label': 'Archives du Pont', 'condition': 'burned', 'accessible': False},
        summary='Les archives ont brûlé et leur accès principal est condamné.',
        source='v296_test',
    )
    transition_world_scene(state, location='Quai des Brumes', elapsed_minutes=30)
    frame = transition_world_scene(state, location='Archives du Pont', elapsed_minutes=90, reason='retour par le canal')
    fact = state['canonicalFacts']['facts']['consequence.location_state.archives-du-pont']['value']
    assert fact['condition'] == 'burned'
    assert fact['accessible'] is False
    assert any(row['kind'] == 'canonical_location_state' for row in frame['persistentChanges'])


def test_elapsed_time_moves_fronts_and_npcs_offscreen_without_public_leak() -> None:
    state = _base_state()
    runtime = ensure_world_continuity_runtime(state)
    # Force one NPC and both fronts to become due during the transition.
    for row in runtime['npcs'].values():
        row['nextActionAtMinute'] = 120
    for row in runtime['fronts'].values():
        row['nextAdvanceAtMinute'] = 120
    state['worldContinuityRuntime'] = runtime
    transition_world_scene(state, location='Quai des Brumes', elapsed_minutes=480, reason='attendre la marée')
    summary = world_continuity_summary(state)
    assert summary['stats']['frontAdvances'] >= 2
    assert summary['stats']['npcOffscreenActions'] >= 2
    assert any(row['kind'] == 'front_offscreen_progress' for row in summary['backgroundEvents'])
    assert any(row['kind'] == 'npc_offscreen_action' for row in summary['backgroundEvents'])
    public = public_world_continuity_bundle(state)
    serialized = json.dumps(public, ensure_ascii=False)
    assert 'fronts' not in public and 'backgroundEvents' not in public
    assert 'efface les preuves' not in serialized
    prompt = build_world_continuity_prompt_frame(state)
    assert 'off-screen fronts=' in prompt
    assert 'NPCs known elsewhere=' in prompt or 'NPCs present=' in prompt


def test_explicit_npc_movement_controls_presence_and_canonical_status() -> None:
    state = _base_state()
    ensure_world_continuity_runtime(state)
    frame = transition_world_scene(
        state,
        location='Quai des Brumes',
        elapsed_minutes=45,
        npc_moves=[
            {'actorId': 'npc_runner', 'location': 'Quai des Brumes', 'reason': 'livraison'},
            {'actorId': 'npc_clerk', 'location': 'Archives du Pont', 'reason': 'reste à son poste'},
        ],
    )
    assert 'Sera Venn' in frame['presentNpcNames']
    assert 'Iven Dask' in frame['absentNpcNames']
    public = public_world_continuity_bundle(state)
    assert [row['actorName'] for row in public['presentNpcs']] == ['Sera Venn']
    npc_fact = state['canonicalFacts']['facts']['consequence.npc_status.npc-runner']['value']
    assert npc_fact['currentLocationId'] == 'quai_des_brumes'
    assert npc_fact['presence'] == 'present'


def test_player_caused_world_memory_influence_survives_return() -> None:
    state = _base_state()
    ensure_world_continuity_runtime(state)
    transition_world_scene(state, location='Quai des Brumes', elapsed_minutes=60)
    frame = transition_world_scene(state, location='Archives du Pont', elapsed_minutes=60)
    assert any('fenêtre latérale' in row['summary'] for row in frame['persistentChanges'])
    assert 'fenêtre latérale' in frame['publicText']


def test_json_roundtrip_preserves_clock_scene_ledger_locations_and_npcs() -> None:
    state = _base_state()
    ensure_world_continuity_runtime(state)
    transition_world_scene(state, location='Quai des Brumes', elapsed_minutes=360)
    roundtripped = json.loads(json.dumps(state, ensure_ascii=False))
    summary = world_continuity_summary(roundtripped)
    assert summary['clock']['elapsedMinutes'] == 360
    assert summary['archivedSceneCount'] == 1
    assert summary['currentScene']['locationName'] == 'Quai des Brumes'
    assert summary['locations']['archives_du_pont']['visitCount'] == 1
    assert summary['npcs']['npc_runner']['actorName'] == 'Sera Venn'


def _fresh_client(tmp_path: Path) -> TestClient:
    os.environ['DB_PATH'] = str(tmp_path / 'v296.sqlite3')
    os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)
    for name in list(sys.modules):
        if name == 'main' or name.startswith('db') or name.startswith('branch_demo'):
            sys.modules.pop(name, None)
    main = importlib.import_module('main')
    return TestClient(main.app)


def _bootstrap(client: TestClient) -> dict:
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'v296 inter-scene proof',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'low',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'graphwrite_adventure',
        'castId': 'frontier_company',
        'scenarioMode': 'generate',
        'gameTypes': ['adventure'],
        'settingGenre': 'fantasy',
        'language': 'fr',
        'provider': 'ollama',
        'model': '',
        'seed': 296,
    })
    assert response.status_code == 200, response.text
    return response.json()


def test_authoritative_transition_route_and_public_projection(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    session_id = bundle['sessionId']
    denied = client.post(f'/api/play/sessions/{session_id}/scene/transition', json={'location': 'Pont des Cendres'})
    assert denied.status_code == 428
    capability = bundle['operatorCapability']
    revision = int(bundle['authority']['revision'])
    command_id = str(uuid.uuid4())
    response = client.post(
        f'/api/play/sessions/{session_id}/scene/transition',
        headers={
            'X-Table-Capability': capability['token'],
            'X-Command-Id': command_id,
            'X-Expected-Revision': str(revision),
        },
        json={
            'location': 'Pont des Cendres',
            'objective': 'Traverser avant la crue.',
            'danger': 'Le pont cède progressivement.',
            'reason': 'trajet depuis le camp',
            'elapsedMinutes': 180,
        },
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload['transitionFrame']['clock']['elapsedMinutes'] == 180
    assert payload['state']['scene']['round'] == 1
    assert payload['authority']['revision'] == 1
    public = client.get(f'/api/play/sessions/{session_id}/world-continuity')
    assert public.status_code == 200
    public_payload = public.json()['worldContinuity']
    assert public_payload['currentScene']['locationName'] == 'Pont des Cendres'
    assert public_payload['hiddenRuntimeByDesign'] is True
    player_view = client.get(f'/api/play/sessions/{session_id}/view', headers={'X-Table-Capability': capability['token']})
    assert player_view.status_code == 200
    serialized = json.dumps(player_view.json(), ensure_ascii=False)
    assert 'worldContinuityRuntime' not in serialized
    assert 'gmText' not in serialized
    assert 'backgroundEvents' not in serialized


def test_transition_does_not_need_any_provider_call(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    bundle = _bootstrap(client)
    engine = importlib.import_module('branch_demo.engine')

    def _forbidden(**_: object) -> str:
        raise AssertionError('inter-scene continuity must not add a model call')

    monkeypatch.setattr(engine, 'call_chat_provider', _forbidden)
    result = engine.transition_scene(
        bundle['sessionId'],
        location='Chemin du moulin',
        elapsed_minutes=75,
        reason='transition locale',
    )
    assert result['transitionFrame']['elapsedMinutes'] == 75
    assert result['worldContinuity']['stats']['sceneTransitions'] == 1


def test_v296_delivery_contract_mentions_scripts_and_artifacts() -> None:
    module = (ROOT / 'branch_demo' / 'world_continuity.py').read_text(encoding='utf-8')
    router = (ROOT / 'branch_demo' / 'router.py').read_text(encoding='utf-8')
    gate = (ROOT / 'qa' / 'run_jdr_release_gate.sh').read_text(encoding='utf-8')
    assert 'world_continuity_runtime_v1' in module
    assert '/scene/transition' in router and '/world-continuity' in router
    assert 'test_v296_inter_scene_world_persistence.py' in gate
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    play_html = (ROOT / 'branch_demo_static' / 'play.html').read_text(encoding='utf-8')
    assert 'inter_scene_transition_frame' in table_js
    assert 'Dernier passage inter-scène' in table_js
    assert 'Éléments persistants' in table_js
    assert 'scene/transition' in play_js and 'transitionSceneAuthoritatively' in play_js
    assert 'transition-scene-authoritative' in play_html
    assert 'Monde, temps et changement de scène' in play_html
    for relative in (
        'qa/jdr_inter_scene_persistence_playtest.py',
        'qa/jdr_inter_scene_persistence_analyzer.py',
        'qa/render_v296_inter_scene_transcripts.py',
        'qa/run_v296_inter_scene_campaign.sh',
    ):
        assert (ROOT / relative).exists(), relative
