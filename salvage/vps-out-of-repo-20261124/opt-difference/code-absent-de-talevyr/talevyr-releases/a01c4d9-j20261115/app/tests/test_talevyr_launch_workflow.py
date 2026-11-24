from copy import deepcopy

import pytest

from branch_demo.launch_workflow import TASK_LABELS, launch_workflow


def prepared_state(**config):
    return {
        'config': {'launchPreparationMode': 'complete', 'humanPlayers': 1, 'waitForPlayers': True, **config},
        'lobby': {'phase': 'ready_check', 'ready': {'s1': True}},
        'actors': {'humans': [{'id': 'h1'}]},
        'tableSync': {'seatClaims': [{'actorId': 'h1', 'seatId': 's1'}]},
        'asyncPreparation': {'tasks': {key: {'status': 'done', 'blocksOpening': key != 'memory_seed'} for key in TASK_LABELS}},
    }


def test_completed_preparation_can_open_before_scene_handoff():
    result = launch_workflow(prepared_state())
    assert result['canOpen'] and result['enforced']
    assert result['completedTasks'] == result['totalTasks'] == 6


@pytest.mark.parametrize('status', ['queued', 'running', 'failed', ''])
def test_phase_never_substitutes_for_missing_scenario(status):
    state = prepared_state()
    state['asyncPreparation']['tasks']['scenario_plan']['status'] = status
    result = launch_workflow(state)
    assert not result['canOpen'] and 'Scénario' in result['blockers']


def test_complete_and_essential_use_real_blocking_tasks():
    state = prepared_state()
    state['asyncPreparation']['tasks']['optional'] = {'status': 'running', 'blocksOpening': False}
    assert not launch_workflow(state)['canOpen']
    state['config']['launchPreparationMode'] = 'essential'
    assert launch_workflow(state)['canOpen']
    state['asyncPreparation']['tasks']['optional']['blocksOpening'] = True
    assert not launch_workflow(state)['canOpen']


def test_ready_players_required_unless_host_chose_otherwise():
    state = prepared_state()
    state['lobby']['ready'] = {}
    assert not launch_workflow(state)['canOpen']
    state['config']['waitForPlayers'] = False
    assert launch_workflow(state)['canOpen']


def test_zero_humans_and_unknown_or_duplicate_seats():
    state = prepared_state(humanPlayers=0)
    state['tableSync']['seatClaims'] = []
    assert launch_workflow(state)['canOpen']
    state = prepared_state(humanPlayers=2)
    state['tableSync']['seatClaims'] *= 2
    state['tableSync']['seatClaims'].append({'actorId': 'unknown', 'seatId': 's1'})
    result = launch_workflow(state)
    assert result['joinedPlayers'] == 1 and not result['canOpen']


def test_projection_is_content_free_and_does_not_mutate_state():
    state = prepared_state()
    state['asyncPreparation']['tasks']['scenario_plan']['secret'] = 'hidden lore'
    original = deepcopy(state)
    assert 'hidden lore' not in str(launch_workflow(state))
    assert state == original


def test_legacy_session_is_not_opted_into_new_policy():
    state = prepared_state(launchPreparationMode='')
    assert not launch_workflow(state)['enforced']


def test_missing_task_and_early_phase_block_opening():
    state = prepared_state()
    del state['asyncPreparation']['tasks']['opening_frame']
    state['lobby']['phase'] = 'character_build'
    result = launch_workflow(state)
    assert 'Première scène' in result['blockers']
    assert 'Passer à la vérification des joueurs' in result['blockers']
