from __future__ import annotations

import json
import os
import sys
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/talevyr-lot18-candidate/v281.sqlite')
TEST_DB.parent.mkdir(parents=True, exist_ok=True)
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)

import branch_demo.engine as engine
from branch_demo.temporal_memory import (
    actor_temporal_projection,
    append_canonical_event,
    ensure_temporal_memory,
    seed_initial_timeline,
)

BRAM_SECRET = 'BRAM_SECRET_V281'
SABLE_SECRET = 'SABLE_SECRET_V281'


def _session(seed: int = 28101):
    return engine.create_game_session({
        'campaignName': f'v281 temporal {seed}',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'aiCharacterRoster': [
            {
                'id': 'ai_bram',
                'name': 'Bram',
                'role': 'Garde',
                'temperament': 'protective and cautious',
                'privateObjective': 'Keep companions alive even when their plans are reckless.',
                'secret': BRAM_SECRET,
                'policy': 'shield_resist',
            },
            {
                'id': 'ai_sable',
                'name': 'Sable',
                'role': 'Éclaireur',
                'temperament': 'curious and opportunistic',
                'privateObjective': 'Reach the archive before the route is sealed.',
                'secret': SABLE_SECRET,
                'policy': 'scout_search',
            },
        ],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': seed,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    })


def _provider(calls: list[dict]):
    def fake(**kwargs):
        prompt = str(kwargs.get('user_prompt') or '')
        system = str(kwargs.get('system_prompt') or '')
        calls.append({'user': prompt, 'system': system})
        if 'Actor: Bram' in prompt or 'Actor: Sable' in prompt:
            actor = prompt.split('Actor:', 1)[1].splitlines()[0].strip()
            if actor == 'Bram':
                if 'Human 1 harm: 2' in prompt or 'Human 1 conditions:' in prompt and 'wounded' in prompt.lower():
                    text = 'Bram abandonne l’élan initial, se rapproche du blessé et transforme sa priorité en couverture de retrait.'
                else:
                    text = 'Bram tient la jonction et refuse une avance qui supprimerait la voie de retour.'
            else:
                if 'Archive route: sealed' in prompt:
                    text = 'Sable renonce à la galerie scellée et bascule vers le passage de service qu’elle seule sait encore viable.'
                else:
                    text = 'Sable gagne la galerie haute et cherche l’accès le plus court vers les archives.'
            return {'text': text, 'provider': 'qa', 'model': 'qa'}
        return {
            'text': 'Le MJ applique le résultat sans effacer la conséquence et rend la nouvelle situation jouable.',
            'provider': 'qa',
            'model': 'qa',
        }
    return fake


def _minimal_state() -> dict:
    return {
        'sessionId': 'temporal-unit',
        'turn': 0,
        'scene': {
            'id': 'scene_1',
            'location': 'Archive',
            'objective': 'Reach the vault',
            'danger': 'Closing shutters',
            'status': 'active',
            'progress': 0,
            'threat': 0,
            'clockTarget': 4,
        },
        'actors': {
            'humans': [{'id': 'human_1', 'name': 'Human 1', 'type': 'human', 'conditions': []}],
            'aiPlayers': [
                {'id': 'ai_bram', 'name': 'Bram', 'type': 'ai', 'conditions': []},
                {'id': 'ai_sable', 'name': 'Sable', 'type': 'ai', 'conditions': []},
            ],
            'npcs': [],
        },
    }


def test_v281_new_session_seeds_authoritative_timeline_and_current_facts() -> None:
    created = _session()
    state = created['state']
    assert state['canonicalTimeline']['version'] == 'canonical_timeline_v1'
    assert state['canonicalFacts']['version'] == 'canonical_facts_v1'
    assert state['actorBeliefRuntime']['version'] == 'actor_belief_runtime_v1'
    assert len(state['canonicalTimeline']['events']) == 1
    first = state['canonicalTimeline']['events'][0]
    assert first['kind'] == 'session_state_established'
    assert first['canonicality'] == 'state_checkpoint'
    assert state['canonicalFacts']['facts']['scene.status']['value'] == state['scene']['status']
    assert state['canonicalFacts']['facts']['scene.progress']['value'] == state['scene']['progress']
    for actor in state['actors']['humans'] + state['actors']['aiPlayers']:
        projection = actor_temporal_projection(state, actor['id'])
        assert first['id'] in {row['id'] for row in projection['events']}
        assert any(row['key'] == 'scene.status' for row in projection['facts'])


def test_v281_private_fact_supersession_updates_only_observers_beliefs() -> None:
    state = _minimal_state()
    seed_initial_timeline(state)
    shared = append_canonical_event(
        state,
        kind='route_state',
        summary='The archive route is open.',
        facts=[{'key': 'route.archive', 'value': 'open', 'label': 'Archive route'}],
    )
    private = append_canonical_event(
        state,
        kind='private_discovery',
        summary='Sable learns that the archive route has just been sealed.',
        actor_id='ai_sable',
        visibility='actors',
        visible_actor_ids=['ai_sable'],
        facts=[{
            'key': 'route.archive',
            'value': 'sealed',
            'label': 'Archive route',
            'visibility': 'actors',
            'visibleActorIds': ['ai_sable'],
        }],
    )
    assert state['canonicalFacts']['facts']['route.archive']['value'] == 'sealed'
    sable = actor_temporal_projection(state, 'ai_sable')
    bram = actor_temporal_projection(state, 'ai_bram')
    human = actor_temporal_projection(state, 'human_1')
    assert next(row for row in sable['facts'] if row['key'] == 'route.archive')['value'] == 'sealed'
    assert next(row for row in bram['facts'] if row['key'] == 'route.archive')['value'] == 'open'
    assert next(row for row in human['facts'] if row['key'] == 'route.archive')['value'] == 'open'
    assert private['id'] in {row['id'] for row in sable['events']}
    assert private['id'] not in {row['id'] for row in bram['events']}
    versions = [row for row in state['canonicalFacts']['versions'] if row.get('key') == 'route.archive']
    assert versions and versions[-1]['validFromEventId'] == shared['id']
    assert versions[-1]['validToEventId'] == private['id']


def test_v281_action_resolution_commits_event_and_versioned_scene_facts() -> None:
    created = _session(seed=28103)
    session_id = created['sessionId']
    human = created['state']['actors']['humans'][0]
    before_count = len(created['state']['canonicalTimeline']['events'])
    calls: list[dict] = []
    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        result = engine.submit_action(session_id, {
            'actorId': human['id'],
            'actionId': 'freeform',
            'expressionClass': 'declared_intent',
            'text': 'Je sécurise la jonction et avance prudemment vers l’objectif.',
        })
    state = result['state']
    assert len(state['canonicalTimeline']['events']) > before_count
    resolved = [row for row in state['canonicalTimeline']['events'] if row.get('kind') == 'action_resolved']
    assert resolved
    last = resolved[-1]
    assert last['actorId'] == human['id']
    assert last['canonicality'] == 'resolved_action'
    assert 'scene.progress' in last['factKeys'] or 'scene.threat' in last['factKeys'] or 'actor.' + human['id'] + '.lastOutcome' in last['factKeys']
    facts = state['canonicalFacts']['facts']
    assert facts['scene.progress']['value'] == state['scene']['progress']
    assert facts['scene.threat']['value'] == state['scene']['threat']
    assert facts[f"actor.{human['id']}.harm"]['value'] == int(human.get('harm') or 0)
    assert state['lastResolution']['canonicalEventId'] == last['id']
    assert state['lastResolution']['canonicalEventSeq'] == last['seq']


def test_v281_actor_prompt_uses_role_scoped_temporal_memory_without_peer_secret() -> None:
    created = _session(seed=28104)
    state = created['state']
    bram, sable = state['actors']['aiPlayers']
    append_canonical_event(
        state,
        kind='injury_observed',
        summary='The human is badly hurt and slows down.',
        facts=[{'key': f"actor.{state['actors']['humans'][0]['id']}.harm", 'value': 2, 'label': 'Human 1 harm'}],
    )
    append_canonical_event(
        state,
        kind='private_route_update',
        summary='Sable alone sees the archive shutters close.',
        actor_id=sable['id'],
        visibility='actors',
        visible_actor_ids=[sable['id']],
        facts=[{
            'key': 'route.archive',
            'value': 'sealed',
            'label': 'Archive route',
            'visibility': 'actors',
            'visibleActorIds': [sable['id']],
        }],
    )
    calls: list[dict] = []
    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        engine._auto_text_for_actor(state, bram)
        engine._auto_text_for_actor(state, sable)
    bram_prompt = next(row['user'] for row in calls if 'Actor: Bram' in row['user'])
    sable_prompt = next(row['user'] for row in calls if 'Actor: Sable' in row['user'])
    assert 'Campaign memory (only events/facts this character could know' in bram_prompt
    assert 'Human 1 harm: 2' in bram_prompt
    assert 'Archive route: sealed' not in bram_prompt
    assert 'Archive route: sealed' in sable_prompt
    assert SABLE_SECRET not in bram_prompt
    assert BRAM_SECRET not in sable_prompt
    assert len([row for row in calls if 'Actor: Bram' in row['user'] or 'Actor: Sable' in row['user']]) == 2


def test_v281_private_utterance_is_temporally_visible_only_to_sender_and_recipient() -> None:
    created = _session(seed=28105)
    state = created['state']
    human = state['actors']['humans'][0]
    bram, sable = state['actors']['aiPlayers']
    calls: list[dict] = []
    # Exercise the integration seam directly so the privacy contract is explicit
    # and not dependent on natural-language intent classification heuristics.
    with patch.object(engine, 'call_chat_provider', _provider(calls)):
        engine._capture_nonmechanical_expression(
            state,
            actor_id=human['id'],
            text='Bram, garde ceci pour toi : je vais feinter une retraite.',
            interpreted_text='Bram, garde ceci pour toi : je vais feinter une retraite.',
            player_intent={
                'text': 'Bram, garde ceci pour toi : je vais feinter une retraite.',
                'expressionClass': 'roleplay_utterance',
                'deliveryMode': 'seat_whisper',
                'addressedToActorId': bram['id'],
                'addressedToActorName': 'Bram',
                'targetActorId': bram['id'],
                'privacyMode': 'private',
                'audienceScope': 'direct',
            },
            arbitration_decision={'status': 'conversation', 'mechanicalIntent': False},
        )
    events = [row for row in state['canonicalTimeline']['events'] if row.get('kind') == 'utterance']
    assert events
    private_event = events[-1]
    assert private_event['visibility'] == 'actors'
    assert set(private_event['visibleActorIds']) == {human['id'], bram['id']}
    human_ids = {row['id'] for row in actor_temporal_projection(state, human['id'])['events']}
    bram_ids = {row['id'] for row in actor_temporal_projection(state, bram['id'])['events']}
    sable_ids = {row['id'] for row in actor_temporal_projection(state, sable['id'])['events']}
    assert private_event['id'] in human_ids
    assert private_event['id'] in bram_ids
    assert private_event['id'] not in sable_ids


def test_v281_player_view_exposes_only_own_temporal_projection() -> None:
    created = _session(seed=28106)
    state = created['state']
    human = state['actors']['humans'][0]
    sable = state['actors']['aiPlayers'][1]
    private_marker = 'ONLY_SABLE_KNOWS_ROUTE_V281'
    append_canonical_event(
        state,
        kind='private_marker',
        summary=private_marker,
        actor_id=sable['id'],
        visibility='actors',
        visible_actor_ids=[sable['id']],
        facts=[{
            'key': 'route.privateMarker',
            'value': private_marker,
            'label': 'Private route marker',
            'visibility': 'actors',
            'visibleActorIds': [sable['id']],
        }],
    )
    engine._sessions_api().update_session_workspace_state(created['sessionId'], json.dumps(state))
    view = engine.get_game_view(created['sessionId'], actor_id=human['id'])
    serialized = json.dumps(view, ensure_ascii=False)
    assert private_marker not in serialized
    assert 'canonicalTimeline' not in view['state']
    assert 'canonicalFacts' not in view['state']
    assert 'actorBeliefRuntime' not in view['state']
    assert view['view']['temporalMemory']['actorId'] == human['id']


def test_v281_legacy_snapshot_bootstrap_is_explicitly_non_reconstructive() -> None:
    state = _minimal_state()
    state['turn'] = 17
    state['scene']['progress'] = 3
    ensure_temporal_memory(state, bootstrap=True)
    events = state['canonicalTimeline']['events']
    assert len(events) == 1
    event = events[0]
    assert event['kind'] == 'legacy_snapshot_import'
    assert 'earlier chronology is unavailable' in event['summary']
    assert state['canonicalFacts']['facts']['scene.progress']['value'] == 3


def test_v281_temporal_projection_survives_session_reload_without_provider_work() -> None:
    created = _session(seed=28108)
    session_id = created['sessionId']
    state = created['state']
    append_canonical_event(
        state,
        kind='commitment',
        summary='Bram promises to keep the northern exit open.',
        actor_id='ai_bram',
        facts=[{'key': 'commitment.bram.north_exit', 'value': 'active', 'label': 'Bram north-exit commitment'}],
    )
    engine._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    reloaded = engine.get_game_session(session_id)['state']
    projection = actor_temporal_projection(reloaded, 'ai_bram')
    assert any(row['key'] == 'commitment.bram.north_exit' and row['value'] == 'active' for row in projection['facts'])
    assert any('northern exit' in row['summary'] for row in projection['events'])
