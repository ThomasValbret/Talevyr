"""Long memory must survive prompt caps and preserve knowledge boundaries."""
import json

from branch_demo.temporal_memory import (
    append_canonical_event, actor_temporal_projection, actor_temporal_prompt_frame,
    canonical_temporal_prompt_frame, _select_prompt_facts,
)
from branch_demo.role_context import _select_actor_memories, format_role_context_for_prompt


def _state():
    return {'actors': {'humans': [{'id': 'alice'}, {'id': 'bob'}], 'npcs': [{'id': 'iona'}]},
            'scene': {'id': 'room'}, 'canonicalTimeline': {'events': [], 'nextSeq': 1}}


def _event(state, text, actor='iona', facts=None):
    return append_canonical_event(state, kind='observation', summary=text, actor_id=actor,
                                  visibility='actors', visible_actor_ids=[actor], facts=facts or [])


def test_old_event_survives_both_durable_caps_and_reloads():
    state = _state()
    old = _event(state, 'Le médaillon turquoise repose dans le coffre scellé.')
    for n in range(1205):
        _event(state, f'Observation banale {n}.')
    state = json.loads(json.dumps(state))
    assert len(state['canonicalTimeline']['events']) == 1206
    assert len(state['actorBeliefRuntime']['actors']['iona']['eventIds']) == 1206
    projection = actor_temporal_projection(state, 'iona', query='médaillon turquoise', max_events=2)
    assert projection['events'][0]['id'] == old['id']
    assert len(projection['events']) == 2
    assert 'médaillon turquoise' in actor_temporal_prompt_frame(state, 'iona', query='médaillon turquoise')
    assert 'médaillon turquoise' not in actor_temporal_prompt_frame(state, 'bob', query='médaillon turquoise')
    assert 'médaillon turquoise' in canonical_temporal_prompt_frame(state, actor_id='iona', query='médaillon turquoise')
    assert 'médaillon turquoise' not in canonical_temporal_prompt_frame(state, actor_id='bob', query='médaillon turquoise')


def test_actor_prompt_uses_known_version_and_final_format_keeps_evidence(monkeypatch):
    state = _state()
    key = 'archive.medallion'
    _event(state, 'Iona lit le billet du médaillon turquoise.', facts=[
        {'key': key, 'label': 'Billet du médaillon turquoise', 'category': 'clue',
         'visibility': 'actors', 'visibleActorIds': ['iona'],
         'value': {'informationKind': 'document', 'text': 'Le médaillon turquoise appartient à Maëlle.'}}])
    for n in range(8):
        _event(state, f'Observation banale {n}.', facts=[{'key': f'detail.{n}', 'value': n}])
    _event(state, 'Correction confidentielle.', actor='bob', facts=[
        {'key': key, 'label': 'Billet du médaillon turquoise', 'visibility': 'actors',
         'visibleActorIds': ['bob'], 'value': {'text': 'SECRET_NOUVEAU_PROPRIETAIRE'}}])
    # Isolate the existing lexical/embedding cluster and other optional memory sources.
    import branch_demo.memory_cluster as cluster
    monkeypatch.setattr(cluster, 'search_memory', lambda **kw: {'items': []})
    state = json.loads(json.dumps(state, ensure_ascii=False))
    query = 'Que disait le billet du médaillon turquoise ?'
    actor = state['actors']['npcs'][0]
    memory = _select_actor_memories(state, actor=actor, query=query, role='npc_director')
    prompt = format_role_context_for_prompt({'role': 'npc_director', 'memory': memory})
    assert 'Le médaillon turquoise appartient à Maëlle.' in prompt
    assert 'archive.medallion' in prompt
    assert 'SECRET_NOUVEAU_PROPRIETAIRE' not in prompt
    assert 'version=' in prompt


def test_fact_selection_diagnostics_respect_cap():
    rows = [{'key': 'a', 'label': 'médaillon turquoise', 'value': 'a'},
            {'key': 'b', 'label': 'irrelevant', 'value': 'b'}]
    chosen, diagnostics = _select_prompt_facts(rows, query='médaillon turquoise', limit=1)
    assert [r['key'] for r in chosen] == ['a']
    assert [r['reference'] for r in diagnostics] == ['a']
