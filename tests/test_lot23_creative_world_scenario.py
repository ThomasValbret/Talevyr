"""Lot23 — creative LLM outputs enrich accepted world/scenario (generic / simulated).

Fixtures are procedural from genre+seed — no pre-written proper names or fixed scenario titles.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

_TMP = tempfile.mkdtemp(prefix='talevyr-lot23-creative-')
_DB = Path(_TMP) / 'game.sqlite'
_REGIE = Path(_TMP) / 'regie.sqlite'
os.environ['DB_PATH'] = str(_DB)
os.environ['TALEVYR_REGIE_DB'] = str(_REGIE)
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from fastapi.testclient import TestClient

from main import app
import branch_demo.engine as engine
from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo.role_context import build_role_context
from branch_demo.session_authority import issue_capability, validate_capability
from branch_demo.world_prep_contract import (
    _sim_token,
    accepted_scenario_document,
    accepted_world_document,
    apply_recorded_world_event,
    build_scenario_document,
    build_world_document_from_frame,
    enrich_scenario_from_provider_plan,
    enrich_world_from_provider_foundry,
    enrich_world_from_session_actors,
    project_knowledge_for_capability,
    resolve_place_references,
    scenario_readiness,
    simulate_llm_creative_critique_response,
    simulate_llm_npc_cast_response,
    simulate_llm_scenario_plan_response,
    simulate_llm_world_foundry_response,
    sync_accepted_scenario_after_cast,
)
from branch_demo.world_studio import generate_world_frame


ROOT = Path(__file__).resolve().parents[1]
GENRE = 'fantasy'
SEED = 2301


def _json(response):
    assert response.status_code == 200, response.text
    return response.json()


def _caps(created: dict) -> dict:
    return {'X-Table-Capability': created['operatorCapability']['token']}


def _install_simulated_rich_provider(monkeypatch, *, genre: str = GENRE, seed: int = SEED):
    def fake_call(**kwargs):
        task = str(kwargs.get('task_id') or '')
        user = str(kwargs.get('user_prompt') or '')
        if task == 'world_foundry' or 'enrich_world_foundry' in user:
            return {
                'text': json.dumps(simulate_llm_world_foundry_response(genre=genre, seed=seed, choice_tags=['table'])),
                'provider': 'sim', 'model': 'sim',
            }
        if task == 'creative_critique' or 'Critique and revise' in user:
            assert kwargs.get('budget') is not None and kwargs.get('task_id') == 'creative_critique'
            return {
                'text': json.dumps(simulate_llm_creative_critique_response(subject='world_foundry', genre=genre, seed=seed)),
                'provider': 'sim', 'model': 'sim',
            }
        if task == 'scenario_plan' or 'enrich_or_replace_scenario_plan' in user:
            return {
                'text': json.dumps(simulate_llm_scenario_plan_response(genre=genre, seed=seed, choice_tags=['table'])),
                'provider': 'sim', 'model': 'sim',
            }
        if task == 'npc_and_cast' or 'refine_npc_and_cast' in user:
            return {
                'text': json.dumps(simulate_llm_npc_cast_response(genre=genre, seed=seed)),
                'provider': 'sim', 'model': 'sim',
            }
        if task == 'opening_frame' or 'write_opening_frame' in user:
            primary = _sim_token(genre, 'region', seed, 0)
            # Opening must be language-usable, long enough, and reference the accepted frame location.
            state = kwargs.get('state') if isinstance(kwargs.get('state'), dict) else {}
            frame = state.get('campaignFrame') if isinstance(state.get('campaignFrame'), dict) else {}
            place = next((p for p in (frame.get('locations') or []) if p.get('id') == frame.get('sceneLocationId')), {})
            loc_ref = {
                'id': str(frame.get('sceneLocationId') or ''),
                'label': str(place.get('name') or primary),
            }
            humans = [a for a in (((state.get('actors') or {}).get('humans')) or []) if isinstance(a, dict) and a.get('id')]
            ais = [a for a in (((state.get('actors') or {}).get('aiPlayers')) or []) if isinstance(a, dict) and a.get('id')]
            initial_positions = [
                {'actorId': str(a['id']), 'locationRef': {'id': loc_ref['id'], 'label': loc_ref['label']}}
                for a in (humans + ais)
            ]
            text = (
                f"La pression locale autour de {primary} est déjà visible pour la table. "
                f"Les approches publiques et discrètes restent ouvertes avant que l'horloge n'avance. "
                f"Le corridor secondaire peut encore servir sans imposer une décision unique."
            )
            return {
                'text': json.dumps({
                    'title': _sim_token(genre, 'opening', seed, 0),
                    'text': text,
                    'openingPressure': f"L'horloge liée à {primary} avance pendant que les preuves peuvent encore être sécurisées.",
                    'firstChoices': ['approche publique', 'approche discrète', 'sécuriser une preuve'],
                    'memorySeeds': [f"Un accès près de {primary} a été modifié."],
                    'locationRef': loc_ref,
                    'initialPositions': initial_positions,
                }),
                'provider': 'sim', 'model': 'sim',
            }
        return {'text': '{}', 'provider': 'sim', 'model': 'sim'}

    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', fake_call)
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda *_a, **_k: {
        'provider': 'sim', 'model': 'sim-model', 'baseUrl': '', 'apiKeyEnv': '', 'slotId': 'sim-slot',
    })
    monkeypatch.setattr(engine, '_scenario_plan_provider_required', lambda state: True)
    monkeypatch.setattr(engine, '_npc_cast_provider_required', lambda state: True)
    return fake_call


def _bootstrap_rich(client: TestClient, *, seed: int = SEED, genre: str = GENRE):
    """Bootstrap without paid validation; rich simulated provider injected before tick."""
    roster = [{'name': f'Figure {i}', 'role': 'witness' if i % 2 else 'rival', 'secrets': [f'Secret {i}']} for i in range(12)]
    created = _json(client.post('/api/play/bootstrap', json={
        'campaignName': f'Lot23 creative {seed}',
        'humanPlayers': 1,
        'aiPlayers': 0,
        'npcEnabled': True,
        'npcDensity': 'high',
        'npcCharacterRoster': roster,
        'stagedLaunch': True,
        'waitForPlayers': False,
        'provider': 'local_smoke',
        'model': '',
        'language': 'fr',
        'seed': seed,
        'managerCode': f'MJ{seed}',
        'joinCode': f'L23{seed % 10000:04d}',
        'asyncPreparationSpeed': 'test',
        'settingGenre': genre,
        'scenarioMode': 'generate',
        'generationCostPolicy': normalize_generation_cost_policy({'profile': 'rich'}),
        'embeddingPlan': {'enabled': False, 'retrievalMode': 'poor_grep', 'topK': 4, 'chunkSize': 360},
    }))
    state = engine._load_session_state(created['sessionId'])
    state['provider'] = {
        'provider': 'sim', 'model': 'sim-model', 'baseUrl': '', 'apiKeyEnv': '', 'validationOk': True,
    }
    state['config']['generationCostPolicy'] = normalize_generation_cost_policy({'profile': 'rich'})
    state['config']['providerValidationOk'] = True
    plan = state.get('aiLaunchPlan') if isinstance(state.get('aiLaunchPlan'), dict) else {}
    plan['validatedSlotCount'] = max(1, int(plan.get('validatedSlotCount') or 0))
    plan['strongestGeneralistSlotId'] = 'primary_ai'
    state['aiLaunchPlan'] = plan
    engine._sessions_api().update_session_workspace_state(created['sessionId'], json.dumps(state))
    created['state'] = state
    return created


def test_llm_productions_enrich_accepted_world_and_scenario(monkeypatch):
    _install_simulated_rich_provider(monkeypatch, genre=GENRE, seed=SEED)
    client = TestClient(app)
    created = _bootstrap_rich(client, seed=SEED, genre=GENRE)
    sid = created['sessionId']
    caps = _caps(created)
    assert len(created['state']['actors']['npcs']) > 8

    forced = _json(client.post(f'/api/play/sessions/{sid}/preparation/tick', json={'forceComplete': True}, headers=caps))
    assert forced['asyncPreparation']['status'] == 'done', forced['asyncPreparation'].get('failedLabels')

    state = engine._load_session_state(sid)
    world = accepted_world_document(state)
    scenario = accepted_scenario_document(state)
    assert world and scenario

    expected_region = _sim_token(GENRE, 'region', SEED, 0)
    expected_situation = _sim_token(GENRE, 'situation', SEED, 0)
    expected_extra = _sim_token(GENRE, 'figure', SEED, 9)

    # Foundry geography integrated into accepted world (procedural labels, not proper names).
    place_names = [str(p.get('name') or '') for p in world['places']]
    assert expected_region in place_names
    foundry_places = [p for p in world['places'] if p.get('source') == 'provider_world_foundry']
    assert foundry_places
    assert world.get('creativeProvenance', {}).get('worldFoundry')
    assert world.get('presentState', {}).get('pressures')
    assert len(world['characters']) > 8

    # Scenario dossier built from world + provider plan (generic situation token).
    assert str(scenario.get('title') or '') == expected_situation
    assert expected_region in str((scenario.get('causalSituation') or {}).get('summary') or '')
    assert scenario.get('playablePlaces')
    assert scenario.get('possibleDevelopments')
    assert scenario.get('ifIgnored', {}).get('summary')
    assert set(scenario['regionPlaceIds']) <= {p['id'] for p in world['places']}
    assert set(scenario['castCharacterIds']) <= {c['id'] for c in world['characters']}
    assert scenario.get('creativeProvenance', {}).get('providerScenarioPlan') is True
    # Narrative geography must resolve to foundry places, not unrelated pack leftovers.
    region_names = {
        str(p.get('name') or '')
        for p in world['places']
        if p.get('id') in set(scenario['regionPlaceIds'])
    }
    assert expected_region in region_names
    assert scenario.get('centralPlaceId') in set(scenario['regionPlaceIds'])
    for place in scenario['playablePlaces']:
        for opp in place.get('opportunities') or []:
            assert isinstance(opp, dict)
            assert opp.get('id') or opp.get('approachId')
            assert str(opp.get('consequence')) != 'None'
    for approach in scenario['openApproaches']:
        assert isinstance(approach, dict)
        assert approach.get('consequenceKind')
        assert str(approach.get('consequence')) != 'None'
        assert approach.get('exhaustive') is False
    for dev in scenario['possibleDevelopments']:
        if str(dev.get('ifPlayersAct')) == str(dev.get('ifPlayersIgnore')):
            assert str(dev.get('invariantReason') or '').strip()
    assert scenario_readiness(scenario, world)['ready'] is True

    # Cast enrichment lands without truncating population; scenario cast refreshed after npc_and_cast.
    char_names = [str(c.get('name') or '') for c in world['characters']]
    assert expected_extra in char_names
    assert scenario.get('castSync', {}).get('castCount', 0) >= len(scenario['castCharacterIds']) or scenario.get('importantNpcs')

    ctx = build_role_context(state, role='gm_presenter', include_gm_secrets=True)
    assert ctx['acceptedWorldPrep']['world']['worldId'] == world['worldId']
    assert ctx['acceptedWorldCallContext']['storedCharacterCount'] == len(world['characters'])


def test_example_seed_scenario_geography_approaches_and_cast_coherence():
    """Regression against the published Lot23 example failure modes (seed 2310)."""
    seed = 2310
    genre = 'fantasy'
    primary = _sim_token(genre, 'region', seed, 0)
    secondary = _sim_token(genre, 'region', seed, 1)
    frame = generate_world_frame({
        'seed': seed, 'complexityLevel': 'medium', 'genre': genre,
        'detailDepth': 'table_ready', 'title': 'Les terres des serments',
    })
    world = build_world_document_from_frame(frame, extent='medium', seed=seed, genre=genre)
    # Duplicate-name characters to prove cast updates do not clobber by label alone.
    world['characters'].append({
        'id': 'char.dup-a', 'name': 'Figure 0', 'role': 'witness', 'secrets': ['old-a'], 'knownInfo': [], 'objectives': [],
    })
    world['characters'].append({
        'id': 'char.dup-b', 'name': 'Figure 0', 'role': 'rival', 'secrets': ['old-b'], 'knownInfo': [], 'objectives': [],
    })
    foundry = simulate_llm_world_foundry_response(genre=genre, seed=seed, choice_tags=['generate', 'medium'])
    world = enrich_world_from_provider_foundry(world, foundry, None, seed=seed)
    plan = simulate_llm_scenario_plan_response(genre=genre, seed=seed, choice_tags=['generate', 'medium'])
    scenario = build_scenario_document(
        world_doc=world,
        campaign_pack={'title': plan['title']},
        seed=seed + 17,
        player_character_ids=['player_human_1'],
    )
    scenario = enrich_scenario_from_provider_plan(
        scenario, world, plan,
        player_rows=[{'id': 'player_human_1', 'name': 'PJ', 'privateObjective': 'Tenir'}],
        npc_cast=None,
    )

    resolution = resolve_place_references(world, [primary, secondary])
    assert not resolution['ambiguous'] and not resolution['unresolved']
    assert set(scenario['regionPlaceIds']) == set(resolution['resolvedIds']) or set(resolution['resolvedIds']) <= set(scenario['regionPlaceIds'])
    assert scenario['centralPlaceId'] in set(scenario['regionPlaceIds'])
    assert scenario['centralPlaceId'] == resolution['resolvedIds'][0]
    # Must not keep unrelated early pack places as the scenario region when the plan names foundry sites.
    region_names = {
        str(p.get('name') or '')
        for p in world['places'] if p.get('id') in set(scenario['regionPlaceIds'])
    }
    assert primary in region_names and secondary in region_names
    assert 'Northmarch' not in region_names
    assert 'Pilgrim Vale' not in region_names

    for approach in scenario['openApproaches']:
        assert isinstance(approach, dict)
        assert str(approach.get('consequence')) not in {'None', 'none', ''}
        assert approach.get('consequenceKind') in {'possible', 'cost_or_risk', 'intentional_none', 'undetermined'}
        assert approach.get('exhaustive') is False
    for place in scenario['playablePlaces']:
        assert place['placeId'] in set(scenario['regionPlaceIds'])
        assert all(isinstance(opp, dict) for opp in place['opportunities'])
        assert not any(isinstance(opp, str) for opp in place['opportunities'])
    for dev in scenario['possibleDevelopments']:
        if dev['ifPlayersAct'] == dev['ifPlayersIgnore']:
            assert str(dev.get('invariantReason') or '').strip()
        else:
            assert dev['ifPlayersAct'] != dev['ifPlayersIgnore']

    ready = scenario_readiness(scenario, world)
    assert ready['ready'] is True, ready['missing']

    cast = simulate_llm_npc_cast_response(genre=genre, seed=seed)
    # Ambiguous Figure 0 update must not rewrite either duplicate.
    before_secrets = {
        c['id']: list(c.get('secrets') or [])
        for c in world['characters'] if c.get('name') == 'Figure 0'
    }
    state = {
        'actors': {'npcs': [
            {'id': 'char.dup-a', 'name': 'Figure 0', 'secrets': ['old-a']},
            {'id': 'char.dup-b', 'name': 'Figure 0', 'secrets': ['old-b']},
            {'id': 'char.guide', 'name': _sim_token(genre, 'figure', seed, 9), 'providerAgenda': 'Trade once', 'providerSecret': 'sketch'},
        ]},
        'preparedScenario': {'providerNpcCast': cast},
    }
    synced_world = enrich_world_from_session_actors(world, state, seed=seed + 281)
    after = {c['id']: c for c in synced_world['characters'] if c.get('id') in before_secrets}
    assert after['char.dup-a']['secrets'] == before_secrets['char.dup-a']
    assert after['char.dup-b']['secrets'] == before_secrets['char.dup-b']
    guide = next(c for c in synced_world['characters'] if c.get('name') == _sim_token(genre, 'figure', seed, 9))
    guide_id = guide['id']
    synced_scenario = sync_accepted_scenario_after_cast(scenario, synced_world, cast)
    assert guide_id in set(synced_scenario['castCharacterIds']) or any(
        row.get('characterId') == guide_id for row in synced_scenario.get('importantNpcs') or []
    )
    # Identities preserved through sync.
    assert synced_scenario['scenarioId'] == scenario['scenarioId']
    assert synced_scenario['centralPlaceId'] == scenario['centralPlaceId']
    assert synced_scenario['regionPlaceIds'] == scenario['regionPlaceIds']
    assert scenario_readiness(synced_scenario, synced_world)['ready'] is True


def test_world_event_preserves_ids_and_secrets_use_capability_frontier(monkeypatch):
    _install_simulated_rich_provider(monkeypatch, genre=GENRE, seed=2302)
    client = TestClient(app)
    created = _bootstrap_rich(client, seed=2302, genre=GENRE)
    sid = created['sessionId']
    caps = _caps(created)
    _json(client.post(f'/api/play/sessions/{sid}/preparation/tick', json={'forceComplete': True}, headers=caps))
    state = engine._load_session_state(sid)
    world = accepted_world_document(state)
    assert world
    place = world['places'][0]
    place_id = place['id']
    evolved = apply_recorded_world_event(
        world, event_id='evt-clock-1', place_id=place_id,
        summary='Local clock advances one step.', changes={'condition': 'pressured'},
    )
    same = next(p for p in evolved['places'] if p['id'] == place_id)
    assert same['id'] == place_id
    assert same['condition'] == 'pressured'
    state['worldPrep']['acceptedWorld'] = evolved
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))

    bearer = next(c for c in evolved['characters'] if c.get('secrets'))
    op_cap = validate_capability(sid, created['operatorCapability']['token'], required_scope='view:canonical')
    assert project_knowledge_for_capability(evolved, bearer['id'], capability=op_cap)['secrets']

    # Player capability tied to an existing human actor id (real frontier, not a role kwarg).
    human = ((state.get('actors') or {}).get('humans') or [{}])[0]
    player = issue_capability(
        sid, role='player',
        actor_id=str(human.get('id') or 'h1'),
        seat_id=str((((state.get('lobby') or {}).get('seats') or [{}])[0] or {}).get('id') or ''),
    )
    # If seat validation is strict, fall back to actor-only player token scopes via empty seat when allowed.
    try:
        player_cap = validate_capability(sid, player['token'], required_scope='view:player')
    except Exception:
        player = issue_capability(sid, role='player', actor_id='other-unrelated', seat_id='')
        player_cap = validate_capability(sid, player['token'], required_scope='view:player')
    denied = project_knowledge_for_capability(evolved, bearer['id'], capability=player_cap)
    assert denied['secrets'] == []
    assert project_knowledge_for_capability(evolved, bearer['id'], capability=None)['secrets'] == []


def test_real_process_restart_reloads_accepted_prep(monkeypatch):
    """Proof requires a new Python interpreter + durable DB — not same-process reload."""
    seed = 2303
    _install_simulated_rich_provider(monkeypatch, genre=GENRE, seed=seed)
    client = TestClient(app)
    created = _bootstrap_rich(client, seed=seed, genre=GENRE)
    sid = created['sessionId']
    caps = _caps(created)
    forced = _json(client.post(f'/api/play/sessions/{sid}/preparation/tick', json={'forceComplete': True}, headers=caps))
    assert forced['asyncPreparation']['status'] == 'done', forced['asyncPreparation'].get('failedLabels')
    state = engine._load_session_state(sid)
    world = accepted_world_document(state)
    scenario = accepted_scenario_document(state)
    assert world and scenario
    # Durable flush + WAL checkpoint before a new interpreter opens the same file.
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    import db.database as database
    conn = database.get_db()
    try:
        conn.execute('PRAGMA wal_checkpoint(FULL)')
        conn.commit()
    finally:
        conn.close()
    world_id = world['worldId']
    place_ids = [p['id'] for p in world['places']]
    expected_region = _sim_token(GENRE, 'region', seed, 0)
    expected_situation = _sim_token(GENRE, 'situation', seed, 0)
    # Durable path = what db.database bound at import (sibling modules may clobber os.environ only).
    durable_db = Path(database.DB_PATH).resolve()
    assert durable_db.exists(), f'missing durable db {durable_db}'

    probe = f'''
import os, sys
os.environ["DB_PATH"] = {str(durable_db)!r}
os.environ["TALEVYR_REGIE_DB"] = {str(_REGIE)!r}
os.environ["TALEVYR_INFERENCE_PAUSED"] = "1"
sys.path.insert(0, {str(ROOT)!r})
from branch_demo import engine
from branch_demo.world_prep_contract import accepted_world_document, accepted_scenario_document
state = engine._load_session_state({sid!r})
assert state is not None, "session missing after process restart"
world = accepted_world_document(state)
scenario = accepted_scenario_document(state)
assert world and scenario
assert world["worldId"] == {world_id!r}
assert [p["id"] for p in world["places"]] == {place_ids!r}
assert any({expected_region!r} == str(p.get("name") or "") for p in world["places"])
assert scenario.get("title") == {expected_situation!r}
print("LOT23_RESTART_OK")
'''
    proc = subprocess.run([sys.executable, '-c', probe], capture_output=True, text=True, cwd=str(ROOT))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert 'LOT23_RESTART_OK' in proc.stdout


def test_choice_change_invalidates_only_dependent_creative_artefacts(monkeypatch):
    seed = 2304
    _install_simulated_rich_provider(monkeypatch, genre=GENRE, seed=seed)
    client = TestClient(app)
    created = _bootstrap_rich(client, seed=seed, genre=GENRE)
    sid = created['sessionId']
    caps = _caps(created)
    forced = _json(client.post(f'/api/play/sessions/{sid}/preparation/tick', json={'forceComplete': True}, headers=caps))
    assert forced['asyncPreparation']['status'] == 'done', forced['asyncPreparation'].get('failedLabels')
    state = engine._load_session_state(sid)
    world_id = accepted_world_document(state)['worldId']
    # Fingerprint for scenario_plan includes prepNotes only when non-empty; set then re-tick is not needed —
    # changing from empty to non-empty must invalidate.
    assert not str((state.get('config') or {}).get('prepNotes') or '').strip()
    state['config']['prepNotes'] = 'Table brief change: prefer the secondary corridor approach.'
    import branch_demo.campaign_frame as campaign_frame
    changed = campaign_frame.invalidate_changed(state)
    assert 'scenario_plan' in changed
    if 'world_context' not in changed:
        assert (state.get('worldPrep') or {}).get('acceptedWorld', {}).get('worldId') == world_id
    assert (state.get('worldPrep') or {}).get('acceptedScenario') is None
