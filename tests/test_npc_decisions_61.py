"""NPC decisions: accepted duties, authority, actual effects and replay."""
from copy import deepcopy
import json

from branch_demo.causal_societies import (
    build_wf4_bench, causal_societies_document, resolve_member_autonomous_decision,
)
from branch_demo.world_campaign_layers import (
    seal_reusable_world, ensure_campaign_continuity, reusable_world_document,
    world_content_fingerprint,
)
from branch_demo.world_continuity import _advance_npcs


def _fixture():
    world = build_wf4_bench(profile='A', seed=94001)
    community = causal_societies_document(world)['communities'][0]
    steward = next(m for m in community['members'] if m['position'] != 'peripheral_member')
    observer = next(m for m in community['members'] if m['position'] == 'peripheral_member')
    state = {'seed': 94001, 'config': {'campaignName': '61', 'language': 'fr'},
             'actors': {'humans': [], 'aiPlayers': [], 'npcs': [
                 {'id': m['id'], 'name': m['name'], 'type': 'npc',
                  'currentLocationId': community['placeId']} for m in (steward, observer)
             ]}}
    seal_reusable_world(state, deepcopy(world))
    ensure_campaign_continuity(state, campaign_name='61', seed=94001)
    return state, world, community, steward, observer


def _overlay(state):
    return state['campaignContinuity']['populationOverlays']['causalSocieties']


def test_authorized_duty_applies_once_and_persists_without_world_rewrite():
    state, world, community, steward, observer = _fixture()
    baseline = world_content_fingerprint(reusable_world_document(state))
    kwargs = {'actor_id': steward['id'], 'place_id': community['placeId'], 'seed': 94001}
    first = resolve_member_autonomous_decision(state, world, at_minute=480, **kwargs)
    assert first['status'] == 'applied' and first['effectApplied']
    assert first['motive'] == steward['personalObjective']
    shift = _overlay(state)['practiceShifts'][0]
    assert shift['id'] == first['practiceShiftId']
    assert shift['after']['accessModifier'] == community['initiativeEffect']['accessModifier']
    assert resolve_member_autonomous_decision(state, world, at_minute=480, **kwargs) == first
    restored = json.loads(json.dumps(state))
    later = resolve_member_autonomous_decision(restored, world, at_minute=960, **kwargs)
    assert later['status'] == 'maintained' and not later['effectApplied']
    assert len(_overlay(restored)['practiceShifts']) == 1
    assert len(_overlay(restored)['npcDecisions']) == 2
    assert world_content_fingerprint(reusable_world_document(restored)) == baseline


def test_observer_and_remote_actor_cannot_rewrite_institution():
    state, world, community, steward, observer = _fixture()
    decision = resolve_member_autonomous_decision(
        state, world, actor_id=observer['id'], place_id=community['placeId'], at_minute=480,
    )
    assert decision['status'] == 'deferred' and not decision['effectApplied']
    assert _overlay(state)['practiceShifts'] == []
    assert resolve_member_autonomous_decision(
        state, world, actor_id=steward['id'], place_id='remote', at_minute=480,
    ) is None
    assert resolve_member_autonomous_decision(
        state, world, actor_id='same-name-but-other-id', place_id=community['placeId'], at_minute=480,
    ) is None
    assert _overlay(state)['practiceShifts'] == []


def test_world_clock_executes_real_institutional_decision():
    state, world, community, steward, observer = _fixture()
    runtime = {'clock': {'elapsedMinutes': 480}, 'stats': {}, 'locations': {}, 'influences': {},
               'npcs': {m['id']: {'actorName': m['name'], 'lifeStatus': 'alive',
                                  'currentLocationId': community['placeId'],
                                  'nextActionAtMinute': 480}
                        for m in (steward, observer)}}
    events = _advance_npcs(state, runtime, current_minute=480)
    by_actor = {row['actorId']: row for row in events}
    assert by_actor[steward['id']]['decision']['effectApplied']
    assert not by_actor[observer['id']]['decision']['effectApplied']
    assert len(_overlay(state)['practiceShifts']) == 1
    assert _advance_npcs(state, runtime, current_minute=480) == []
