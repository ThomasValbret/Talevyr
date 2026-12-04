"""Cross-cutting audit invariants, no paid calls."""
import json
from copy import deepcopy
from branch_demo.launch_workflow import launch_workflow
from branch_demo.milieu_sketch import build_milieu_sketch
from branch_demo.world_campaign_layers import (
    seal_reusable_world, effective_world_document, reusable_world_document,
    record_campaign_character_overlays, record_campaign_inhabitant_overlay,
    record_campaign_practice_shift, record_campaign_offscreen_affairs,
)
from branch_demo.world_prep_contract import enrich_world_from_session_actors, _match_cast_update_target


def test_campaign_storage_not_prompt_window():
    world = {'worldId': 'world', 'title': 'World', 'characters': [],
             'places': [{'id': 'p', 'name': 'Place'}], 'categories': {},
             'inhabitedRegion': {'ready': True, 'places': [{'id': 'p'}], 'inhabitants': []}}
    state = {'seed': 17}
    seal_reusable_world(state, world)
    baseline = reusable_world_document(state)
    for i in range(110):
        record_campaign_character_overlays(state, [{'id': f'c{i}', 'name': 'Same name',
                                                      'knownInfo': [f'fact{i}']}])
        record_campaign_inhabitant_overlay(state, {'id': f'i{i}', 'name': 'Resident', 'placeId': 'p'})
        record_campaign_practice_shift(state, {'id': f's{i}', 'practiceId': f'p{i}'})
        record_campaign_offscreen_affairs(state, [{'id': f'e{i}'}])
    for i in range(15):
        record_campaign_character_overlays(state, [{'id': 'c0', 'knownInfo': [f'new{i}']}])
    state = json.loads(json.dumps(state))
    effective = effective_world_document(state)
    chars = {c['id']: c for c in effective['characters']}
    assert len(chars) == 220
    assert len(chars['c0']['knownInfo']) == 16
    region = effective['inhabitedRegion']
    assert len(region['inhabitants']) == 110
    assert len(region['places'][0]['inhabitantIds']) == 110
    assert region['practiceShifts'][0]['id'] == 's0'
    assert region['offscreenAffairs'][0]['id'] == 'e0'
    assert reusable_world_document(state) == baseline
    other = {}
    seal_reusable_world(other, baseline)
    assert not effective_world_document(other)['characters']


def test_explicit_actor_ids_not_merged_by_name():
    world = {'worldId': 'w', 'places': [{'id': 'p', 'name': 'P'}],
             'characters': [{'id': 'one', 'name': 'Alex', 'placeId': 'p', 'secrets': ['first']}],
             'categories': {}}
    state = {'actors': {'npcs': [{'id': 'two', 'name': 'Alex', 'placeId': 'p', 'secret': 'second'}]}}
    doc = enrich_world_from_session_actors(world, state)
    rows = {r['id']: r for r in doc['characters']}
    assert set(rows) == {'one', 'two'}
    assert rows['one']['secrets'] == ['first']
    assert rows['two']['secrets'] == ['second']
    assert _match_cast_update_target(doc['characters'], {'name': 'Alex'})[0] is None
    assert _match_cast_update_target(world['characters'], {'id': 'missing', 'name': 'Alex'})[0] is None
    assert _match_cast_update_target(doc['characters'], {'id': 'two'})[0]['id'] == 'two'


def test_mixed_milieu_provenance_preserves_accepted_dimensions():
    world = {'worldId': 'w', 'places': [{'id': 'p', 'name': 'Atelier',
             'physicalEnvironment': 'terrestrial_breathable', 'authorProvided': True}],
             'milieuFacts': {'source': 'world_studio', 'physicalEnvironment': 'orbital_habitat',
                 'livelihood': 'fabrication de céramiques', 'exchange': 'vente de pièces uniques',
                 'pastEvent': 'découverte d’argile bleue', 'fieldProvenance': {
                 'physicalEnvironment': {'tier': 'provisional_studio'},
                 'livelihood': {'tier': 'author'}, 'exchange': {'tier': 'accepted_foundry'},
                 'pastEvent': {'tier': 'author'}}}}
    before = deepcopy(world)
    sketch = build_milieu_sketch(world, seed=7)
    for fact in ('fabrication de céramiques', 'vente de pièces uniques', 'découverte d’argile bleue'):
        assert fact in json.dumps(sketch, ensure_ascii=False)
    assert world == before


def test_opening_diagnostic_fails_closed(monkeypatch):
    import branch_demo.world_prep_contract as prep
    def fail(_):
        raise RuntimeError('private internal exception')
    monkeypatch.setattr(prep, 'world_prep_opening_blockers', fail)
    state = {'config': {'launchPreparationMode': 'complete', 'waitForPlayers': False},
             'lobby': {'phase': 'ready_check'}, 'asyncPreparation': {'enabled': True,
                 'tasks': {k: {'status': 'done'} for k in ('world_context', 'rules_context',
                     'scenario_plan', 'npc_and_cast', 'memory_seed', 'opening_frame')}}}
    result = launch_workflow(state)
    assert not result['canOpen']
    assert 'Validation des artefacts du monde indisponible' in result['blockers']
    assert 'private internal exception' not in str(result)
