"""Long campaigns retain their world, causal records and distinct scenario identities."""
from copy import deepcopy
import json

import pytest

from branch_demo.causal_societies import build_wf4_bench
from branch_demo.world_campaign_layers import (
    seal_reusable_world, ensure_campaign_continuity, bind_scenario_to_layers,
    open_next_campaign_scenario, reusable_world_document, world_content_fingerprint,
)
from branch_demo.world_continuity import (
    ensure_world_continuity_runtime, archive_current_scene, advance_world_time,
    _ingest_world_memory_entries,
)


def test_ingestion_replay_does_not_restart_expired_influence():
    state = {'scene': {'location': 'Harbor'}, 'worldMemory': {'entries': [
        {'id': f'entry-{n}', 'kind': 'world_initiative', 'summary': f'Influence {n}',
         'locationName': 'Harbor', 'persistence': 'persistent'} for n in range(260)
    ]}}
    runtime = {'clock': {'elapsedMinutes': 0}}
    _ingest_world_memory_entries(state, runtime)
    assert len(runtime['ingestedWorldMemoryIds']) == 260
    assert len(runtime['locations']['harbor']['persistentChangeIds']) == 260
    assert len(runtime['locations']['harbor']['influenceIds']) == 260
    first = next(row for row in runtime['influences'].values() if row['sourceRef'] == 'entry-0')
    first['status'] = 'resolved'
    snapshot = deepcopy(runtime['influences'])
    restored = json.loads(json.dumps(runtime))
    # Emulate an older save with truncated ingestion markers.
    restored['ingestedWorldMemoryIds'] = restored['ingestedWorldMemoryIds'][-5:]
    restored['clock']['elapsedMinutes'] = 9999
    _ingest_world_memory_entries(state, restored)
    assert restored['influences'] == snapshot
    assert len(restored['ingestedWorldMemoryIds']) == 260


def test_scene_archive_and_background_journal_survive_long_campaign():
    state = {'scene': {'id': 'scene', 'location': 'Harbor'}, 'actors': {'humans': [], 'npcs': []}}
    ensure_world_continuity_runtime(state)
    for n in range(85):
        runtime = state['worldContinuityRuntime']
        runtime['currentScene']['sceneId'] = f'scene-{n}'
        archive_current_scene(state, reason='test')
        advance_world_time(state, minutes=1, reason='test')
    restored = json.loads(json.dumps(state))
    runtime = ensure_world_continuity_runtime(restored)
    assert len(runtime['sceneLedger']) == 85
    assert runtime['sceneLedger'][0]['sceneId'] == 'scene-0'
    assert len(runtime['backgroundEvents']) == 85
    assert runtime['clock']['elapsedMinutes'] == 85
    assert runtime['backgroundEvents'][0]['fromMinute'] == 0


def test_successors_have_distinct_ids_and_preserve_campaign_on_rejection(monkeypatch):
    from branch_demo import world_prep_contract as contract
    world = build_wf4_bench(profile='A', seed=94021)
    state = {'seed': 94021, 'config': {'campaignName': 'A'}, 'actors': {'humans': [], 'npcs': []}}
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, campaign_name='A', seed=94021)
    bind_scenario_to_layers(state, {'scenarioId': 'initial', 'title': 'Initial'})
    fingerprint = world_content_fingerprint(reusable_world_document(state))
    state['populationContinuity']['byCharacterId']['npc1'] = {'promises': [{'text': 'Rendre le registre'}]}
    # Exercise successor transaction/receipt with the real binding path;
    # the existing public integration suites cover scenario materialization.
    def materialize(candidate, *, seed, title_override=''):
        doc = {'scenarioId': f'successor-{seed}', 'title': title_override}
        bind_scenario_to_layers(candidate, doc)
        return {'scenarioReady': True, 'scenario': doc}
    monkeypatch.setattr(contract, 'materialize_scenario_artifact_for_session', materialize)
    first = open_next_campaign_scenario(state, title='Second')
    assert first['scenarioId'] == state['worldPrep']['acceptedScenario']['scenarioId']
    assert state['worldPrep']['acceptedScenario']['title'] == 'Second'
    state = json.loads(json.dumps(state))
    second = open_next_campaign_scenario(state, title='Third')
    assert first['scenarioId'] != second['scenarioId']
    assert second['scenarioSeed'] > first['scenarioSeed']
    assert state['populationContinuity']['byCharacterId']['npc1']['promises'][0]['text'] == 'Rendre le registre'
    assert world_content_fingerprint(reusable_world_document(state)) == fingerprint
    assert second['eventsFired'] is False
    before = deepcopy(state)
    with pytest.raises(ValueError, match='new accepted scenario identity'):
        open_next_campaign_scenario(state, seed=second['scenarioSeed'])
    assert state == before
