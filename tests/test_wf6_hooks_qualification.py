"""WorldForge WF6 — play hooks, facets, masked benches."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ['DB_PATH'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf6-')) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf6-r-')) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.causal_societies import causal_societies_document
from branch_demo.world_hooks import (
    PLAY_FACETS,
    attach_play_hooks,
    build_wf6_bench,
    collect_accepted_facts,
    compare_masked_benches,
    discard_hook,
    facet_hook_for_fact,
    generate_play_hooks_from_facts,
)


def test_hooks_derive_from_facts_and_are_ignorable():
    world = build_wf6_bench(profile='A', seed=96001)
    hooks = world['playHooks']
    assert hooks['ready'] and hooks['hookCount'] >= 2
    assert hooks['factsUnchanged'] is True
    facts = collect_accepted_facts(world)
    fact_ids = {f['id'] for f in facts}
    for h in hooks['hooks']:
        assert h['ignorable'] is True
        assert h['discardDoesNotEraseFact'] is True
        assert h['factId'] in fact_ids
        assert len(h['facets']) == len(PLAY_FACETS)

    victim = hooks['hooks'][0]['id']
    fact_id = hooks['hooks'][0]['factId']
    discarded = discard_hook(hooks, hook_id=victim)
    assert victim in discarded['discardedHookIds']
    # Fact still present after discard.
    assert fact_id in {f['id'] for f in collect_accepted_facts(world)}


def test_same_fact_multiple_facets_without_canon_change():
    world = build_wf6_bench(profile='C', seed=96011)
    fact = collect_accepted_facts(world)[0]
    frames = [facet_hook_for_fact(fact, facet=f) for f in PLAY_FACETS]
    assert len({f['playerFacing'] for f in frames}) == len(PLAY_FACETS)
    assert all(f['canonUnchanged'] and f['factId'] == fact['id'] for f in frames)
    # Fact summary unchanged across facets.
    assert len({f['factSummary'] for f in frames}) == 1


def test_masked_benches_a_to_e_are_structurally_diverse():
    benches = {
        p: build_wf6_bench(profile=p, seed=96020 + i)
        for i, p in enumerate('ABCDE')
    }
    cmp = compare_masked_benches(benches)
    assert cmp['benchCount'] == 5
    assert cmp['structurallyDiverse'] is True
    # Masked exports should not keep raw French given names from benches.
    blob = str(cmp['exports'])
    assert 'Léna' not in blob and 'Nara' not in blob


def test_attach_hooks_does_not_mutate_society_document_ids():
    from branch_demo.causal_societies import build_wf4_bench
    base = build_wf4_bench(profile='E', seed=96031)
    before = causal_societies_document(base)
    before_ids = [c['id'] for c in before['communities']]
    before_events = [e['id'] for e in before.get('historicalEvents') or []]
    attached = attach_play_hooks(base, seed=96031)
    after = causal_societies_document(attached)
    assert [c['id'] for c in after['communities']] == before_ids
    assert [e['id'] for e in after.get('historicalEvents') or []] == before_events
    assert attached['playHooks']['factsUnchanged'] is True


def test_generate_hooks_deterministic():
    world = build_wf6_bench(profile='B', seed=96041)
    a = generate_play_hooks_from_facts(world, seed=96041)
    b = generate_play_hooks_from_facts(world, seed=96041)
    assert [h['id'] for h in a['hooks']] == [h['id'] for h in b['hooks']]
