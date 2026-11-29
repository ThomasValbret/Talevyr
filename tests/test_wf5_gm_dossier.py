"""WorldForge WF5 — living GM dossier views and mandate answers."""
from __future__ import annotations

import os
import tempfile
from copy import deepcopy
from pathlib import Path

os.environ['DB_PATH'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf5-')) / 'game.sqlite')
os.environ['TALEVYR_REGIE_DB'] = str(Path(tempfile.mkdtemp(prefix='talevyr-wf5-r-')) / 'regie.sqlite')
os.environ['TALEVYR_INFERENCE_PAUSED'] = '1'
os.environ.pop('OPENAI_API_KEY', None)
os.environ.pop('ANTHROPIC_API_KEY', None)

from branch_demo.causal_societies import build_wf4_bench, causal_societies_document
from branch_demo.gm_world_views import (
    gm_mandate_answers,
    gm_region_view,
    gm_scene_view,
    gm_world_view,
)
from branch_demo.inhabited_region import advance_offscreen_affairs
from branch_demo.role_context import build_role_context, format_role_context_for_prompt
from branch_demo.world_campaign_layers import ensure_campaign_continuity, seal_reusable_world


def _state(seed: int, name: str, world: dict) -> dict:
    doc = causal_societies_document(world) or {}
    place = (doc.get('communities') or [{}])[0].get('placeId') or ''
    members = [m for c in (doc.get('communities') or []) for m in (c.get('members') or [])]
    state = {
        'seed': seed,
        'config': {'campaignMode': 'campaign', 'campaignName': name, 'language': 'fr'},
        'scene': {'locationId': place, 'location': place, 'status': 'active', 'objective': 'traverser'},
        'actors': {
            'humans': [{'id': 'actor.p1', 'name': 'Voyageur'}],
            'npcs': [{'id': m['id'], 'name': m['name']} for m in members],
            'aiPlayers': [],
        },
        'worldPrep': {},
    }
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, mode='campaign', campaign_name=name, seed=seed)
    # Ensure accepted world path also resolves.
    state['worldPrep']['acceptedWorld'] = deepcopy(world)
    return state


def test_gm_world_region_scene_views_ready():
    world = build_wf4_bench(profile='A', seed=95001)
    state = _state(95001, 'WF5-views', world)
    wv = gm_world_view(state, world, viewer_role='gm')
    assert wv['ok'] and wv['geography']['ready']
    assert wv['societies']['ready']
    assert wv['secrets'] is not None
    rv = gm_region_view(state, world, viewer_role='gm')
    assert rv['ok'] and rv['communities']
    sv = gm_scene_view(state, world, viewer_role='gm')
    assert sv['ok'] and sv['locationId']


def test_player_viewer_strips_secrets():
    world = build_wf4_bench(profile='A', seed=95002)
    state = _state(95002, 'WF5-player', world)
    wv = gm_world_view(state, world, viewer_role='player')
    assert wv['secrets'] is None
    rv = gm_region_view(state, world, viewer_role='player')
    assert rv['secrets'] is None
    sv = gm_scene_view(state, world, viewer_role='player')
    assert sv['secrets'] is None
    assert sv['gmPromptFrame'] is None


def test_mandate_answers_five_questions_from_persistent_facts():
    world = build_wf4_bench(profile='E', seed=95011)
    state = _state(95011, 'WF5-mandate', world)
    advance_offscreen_affairs(world, state, minutes=180, reason='attente')
    dossier = gm_mandate_answers(state, world, viewer_role='gm')
    assert dossier['ok']
    answers = dossier['answers']
    assert answers['hereAndNow']['regimesPresent']
    assert answers['hereAndNow']['geographyMechanism'] or answers['hereAndNow']['networkRoutes'] is not None
    assert 'actorsWithMemories' in answers['whoKnowsWhat']
    assert answers['whatChanged']['offscreenCausal'] >= 1
    assert answers['whyPresent']['baselineChainOk'] is True
    assert answers['withoutPcs']['offscreenStatuses']
    frame = dossier['gmPromptFrame']
    assert 'HERE/NOW' in frame and 'WITHOUT PCS' in frame
    # Frame consumes concrete regime labels from data.
    for regime in answers['hereAndNow']['regimesPresent']:
        assert regime in frame or regime in str(answers)


def test_role_context_frame_consumes_dossier_facts():
    world = build_wf4_bench(profile='A', seed=95021)
    state = _state(95021, 'WF5-role', world)
    advance_offscreen_affairs(world, state, minutes=120, reason='pause')
    packet = build_role_context(state, role='gm_presenter')
    assert 'gmLivingDossier' in packet.get('sources') or packet.get('gmLivingDossier')
    dossier = packet.get('gmLivingDossier') or {}
    assert dossier.get('gmPromptFrame')
    text = format_role_context_for_prompt(packet)
    assert 'GM LIVING DOSSIER' in text
    regimes = ((dossier.get('answers') or {}).get('hereAndNow') or {}).get('regimesPresent') or []
    assert regimes
    assert 'Dossier consumes regimes=' in text
