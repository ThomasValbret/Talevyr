"""Lot22 — world/scenario prep wiring + first deterministic chain (no paid calls)."""
from __future__ import annotations

import os
import tempfile
from copy import deepcopy
from pathlib import Path

# Isolated DB before application imports that bind paths.
_TMP = tempfile.mkdtemp(prefix='talevyr-lot22-world-prep-')
os.environ['DB_PATH'] = str(Path(_TMP) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(_TMP) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo import engine
from branch_demo.role_context import _select_actor_memories
from branch_demo.world_prep_contract import (
    apply_recorded_world_event,
    actor_knowledge_slice,
    run_deterministic_prep_chain,
    scenario_readiness,
    select_call_context,
    world_readiness,
)


def test_rich_policy_keeps_world_foundry_and_creative_critique_on_renormalize():
    rich = normalize_generation_cost_policy({'profile': 'rich'})
    assert 'world_foundry' in rich['preGame']['providerTasks']
    assert 'creative_critique' in rich['preGame']['providerTasks']
    # Echo providerTasks through normalize (the historical truncation path).
    again = normalize_generation_cost_policy({
        'profile': 'rich',
        'preGame': {'providerTasks': list(rich['preGame']['providerTasks'])},
    })
    assert again['preGame']['providerTasks'] == [
        'world_foundry', 'scenario_plan', 'npc_and_cast', 'opening_frame', 'creative_critique',
    ]


def test_world_context_failed_enrichment_is_not_marked_applied(monkeypatch):
    state = {
        'content': {'world': {'id': 'w1', 'title': 'Test', 'summary': 's'}},
        'config': {'generationCostPolicy': normalize_generation_cost_policy({'profile': 'rich'})},
        'preparedScenario': {},
        'preparationArtifacts': {'tasks': {}, 'events': []},
        'asyncPreparation': {'tasks': {'world_context': {'label': 'Monde', 'status': 'running'}}},
    }
    monkeypatch.setattr(engine, '_apply_provider_world_foundry_branch', lambda *_: {
        'status': 'failed_recoverable', 'reason': 'simulated_foundry_down',
    })
    task = state['asyncPreparation']['tasks']['world_context']
    engine._apply_async_preparation_task_effect(state, 'world_context', task)
    artifact = state['preparationArtifacts']['tasks']['world_context']
    assert artifact.get('effectApplied') is False
    assert artifact.get('facts', {}).get('status') == 'failed_recoverable'
    assert task.get('status') == 'failed'
    assert task.get('recoverable') is True


def test_npc_bootstrap_keeps_population_above_legacy_eight():
    from branch_demo.content import build_inline_pack

    npcs = [{'name': f'Figure {i}', 'role': 'witness' if i % 2 else 'rival'} for i in range(14)]
    world = build_inline_pack(
        'world',
        {'id': 'fat-world', 'title': 'Fat World', 'game': {'npcs': npcs, 'summary': 'Wide cast'}},
        fallback_id='fat-world', fallback_title='Fat World',
    )
    scenario = build_inline_pack(
        'scenario',
        {'id': 'fat-scenario', 'title': 'Fat Scenario', 'game': {'npcs': npcs[:6], 'objective': 'Test'}},
        fallback_id='fat-scenario', fallback_title='Fat Scenario',
    )
    ruleset = build_inline_pack(
        'ruleset',
        {'id': 'graphwrite_edge', 'title': 'Rules', 'game': {}},
        fallback_id='graphwrite_edge', fallback_title='Rules',
    )
    built = engine._build_npcs(world, scenario, True, 'high', ruleset, [], seed=11)
    assert len(built) > 8
    # Requested roster path must also keep the full list (no [:8]).
    many = [{'name': f'NPC {i}', 'role': 'witness'} for i in range(15)]
    rows = engine._normalize_generated_actor_rows(many, actor_kind='npc', ruleset_pack=ruleset, shared_inventory=[])
    assert len(rows) == 15


def test_role_context_reads_consequence_records_and_memory_items():
    from branch_demo.canonical_consequences import apply_canonical_consequence, consequence_summary
    from branch_demo.memory_cluster import search_memory, ingest_memory_text, ensure_default_memory_collections

    state = {
        'projectId': 'lot22-mem',
        'sessionId': 'lot22-sess',
        'canonicalConsequenceLedger': {'records': {}},
        'canonicalTimeline': {'events': []},
        'actorBeliefRuntime': {'actors': {}},
        'actors': {'humans': [{'id': 'h1', 'name': 'Ada', 'type': 'human'}], 'npcs': [], 'aiPlayers': []},
        'scene': {'location': 'Place'},
        'config': {'language': 'fr'},
    }
    apply_canonical_consequence(
        state,
        family='clue',
        consequence_id='blue-seal',
        actor_id='h1',
        visibility='shared',
        data={'label': 'Sceau bleu', 'text': 'Un sceau bleu est observé.', 'informationKind': 'observation'},
        summary='Un sceau bleu est observé.',
    )
    summary = consequence_summary(state, actor_id='')
    assert any(r.get('consequenceId') == 'blue-seal' for r in summary['records'])
    # Wrong kwargs used to TypeError inside _probe → retrieval_failed.
    ensure_default_memory_collections(project_id='lot22-mem')
    ingest_memory_text(
        project_id='lot22-mem',
        collection_key='world_lore',
        title='Sceau',
        text='Un sceau bleu marque le document du relais.',
        metadata={'visibility': 'shared'},
    )
    hits = search_memory(project_id='lot22-mem', query='sceau bleu', viewer_actor_id='h1', actor_context=True, top_k=3)
    assert isinstance(hits, dict) and isinstance(hits.get('items'), list)
    actor = {'id': 'h1', 'name': 'Ada', 'type': 'human'}
    # GM role uses role_plane audience; actor id comes from actor dict.
    selected = _select_actor_memories(state, actor=actor, query='sceau', role='gm_presenter')
    can_diag = [
        d for d in selected.get('diagnostics') or []
        if 'canonical' in str(d.get('source') or '')
    ]
    assert can_diag and can_diag[0].get('status') == 'selected'
    assert any(
        'sceau' in str(x.get('text') or '').casefold() or 'bleu' in str(x.get('text') or '').casefold()
        for x in selected.get('selected') or []
        if x.get('plane') == 'canonical'
    )
    cluster_diag = [
        d for d in selected.get('diagnostics') or []
        if 'memory_cluster' in str(d.get('source') or '')
    ]
    assert cluster_diag
    assert cluster_diag[0].get('status') != 'retrieval_failed'

def test_deterministic_world_scenario_chain_end_to_end():
    result = run_deterministic_prep_chain(extent='medium', genre='fantasy', seed=4222)
    assert result['published'] is True
    assert result['worldReady'] is True
    assert result['scenarioReady'] is True
    world = result['world']
    scenario = result['scenario']
    assert len(world['characters']) > 8
    assert world_readiness(world, extent='medium')['ready'] is True
    assert scenario_readiness(scenario, world)['ready'] is True
    # Scenario references world ids only.
    place_ids = {p['id'] for p in world['places']}
    char_ids = {c['id'] for c in world['characters']}
    assert set(scenario['regionPlaceIds']) <= place_ids
    assert set(scenario['castCharacterIds']) <= char_ids
    # Genre constraints present.
    assert world['constraints']['genre'] == 'fantasy'
    assert world['constraints']['pillars']
    # Call context may truncate projection but not storage.
    ctx = select_call_context(world_doc=world, scenario_doc=scenario, max_entities=3)
    assert ctx['storedCharacterCount'] == len(world['characters'])
    assert len(ctx['characters']) <= 3
    assert ctx['truncatedForPromptOnly'] is True
    # Resume after interruption.
    partial = run_deterministic_prep_chain(extent='medium', genre='fantasy', seed=4222, stop_after='choices_constraints')
    resumed = run_deterministic_prep_chain(extent='medium', genre='fantasy', seed=4222, resume_plan=partial['plan'])
    assert resumed['world']['worldId'] == world['worldId']
    assert resumed['published'] is True
    # Return to same place after recorded event.
    pid = world['places'][0]['id']
    evolved = apply_recorded_world_event(world, event_id='evt-levy', place_id=pid, summary='A levy is raised.', changes={'condition': 'under_levy'})
    place = next(p for p in evolved['places'] if p['id'] == pid)
    assert place['condition'] == 'under_levy'
    assert place['lastEventId'] == 'evt-levy'
    same = next(p for p in evolved['places'] if p['id'] == pid)
    assert same['id'] == pid
    # Knowledge / secrets scoped by authorization (character_id alone is not enough).
    secret_bearer = next(c for c in world['characters'] if c.get('secrets'))
    denied = actor_knowledge_slice(world, secret_bearer['id'])
    assert denied['secrets'] == [] and denied['authorized'] is False
    slice_own = actor_knowledge_slice(world, secret_bearer['id'], viewer_actor_id=secret_bearer['id'])
    assert slice_own['secrets'] and slice_own['authorized'] is True
    other = next(c for c in world['characters'] if c['id'] != secret_bearer['id'])
    slice_other = actor_knowledge_slice(world, secret_bearer['id'], viewer_actor_id=other['id'])
    assert slice_other['secrets'] == []
    gm_slice = actor_knowledge_slice(world, secret_bearer['id'], viewer_role='gm_presenter')
    assert gm_slice['secrets']
    # Incomplete never ready.
    broken = deepcopy(world)
    broken['categories'] = {}
    assert world_readiness(broken, extent='medium')['ready'] is False
    broken_scenario = deepcopy(scenario)
    broken_scenario['castCharacterIds'] = ['missing-character']
    assert scenario_readiness(broken_scenario, world)['ready'] is False
