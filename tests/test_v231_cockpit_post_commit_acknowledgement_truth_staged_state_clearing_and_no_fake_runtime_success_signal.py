from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.cockpit_post_commit_truth import build_cockpit_post_commit_truth
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_post_commit_truth_acknowledges_explicit_commit_without_claiming_runtime_success() -> None:
    truth = build_cockpit_post_commit_truth({
        'ackId': 'ack-1',
        'ackKind': 'director_runtime_commit',
        'explicitCommitRecorded': True,
        'changedRoleIds': ['narrator'],
        'changedRoleCount': 1,
        'routingModeChanged': False,
        'allocationModeChanged': False,
        'runtimePolicyChanged': False,
        'warmRolesChanged': False,
        'activateRoleRequested': True,
        'requestedActiveRole': 'gm_presenter',
    })
    assert truth['postCommitDiscipline']['mode'] == 'explicit_ack_only'
    assert truth['postCommitDiscipline']['clearStagedStateAfterCommit'] is True
    assert truth['postCommitDiscipline']['runtimeSuccessNotImplied'] is True
    assert truth['postCommitRows']
    row = truth['postCommitRows'][0]
    assert row['stagedStateCleared'] is True
    assert row['runtimeSuccessNotImplied'] is True
    assert 'explicit commit recorded' in row['summary'].lower()


def test_play_shell_exposes_post_commit_cockpit_surfaces_without_touching_table_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-cockpit-post-commit"' in html
    assert 'id="regie-cockpit-post-commit"' in html

    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'director-cockpit-post-commit' not in table.text
    assert 'regie-cockpit-post-commit' not in table.text


def test_regie_bundle_exposes_post_commit_ack_only_after_explicit_runtime_commit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit post commit',
        'saveSlotName': 'autosave',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'npcEnabled': True,
        'npcDensity': 'normal',
        'worldId': 'black_lodge_mythos',
        'rulesetId': 'investigator_d100',
        'castId': 'noir_crew',
        'scenarioId': 'debt_ledger',
        'gmMode': 'ai_gm',
        'interactionMode': 'shared_text',
        'directorStack': {
            'runtimePolicy': {
                'allocationMode': 'manual_pinned',
                'allowAutoUnload': True,
                'warmRoles': ['gm_presenter'],
            },
            'providerPool': [
                {'id': 'slot_story', 'label': 'Story slot', 'provider': 'ollama', 'model': 'qwen2.5:7b', 'ownerScope': 'server', 'supportsHotSwap': True},
                {'id': 'slot_backup', 'label': 'Backup slot', 'provider': 'ollama', 'model': 'qwen2.5:3b', 'ownerScope': 'server', 'supportsHotSwap': True},
            ],
            'routing': {
                'mode': 'manual_per_role',
                'perRoleSlot': {
                    'gm_presenter': 'slot_story',
                    'narrator': 'slot_story',
                    'npc_director': 'slot_story',
                    'companion_director': 'slot_story',
                    'rules_arbiter': 'slot_story',
                },
            },
        },
        'provider': 'ollama',
        'model': 'qwen2.5:7b',
        'seed': 76,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={
        'routingMode': 'manual_per_role',
        'roles': {
            'narrator': {'slotId': 'slot_backup'},
        },
        'activateRole': 'gm_presenter',
    })
    assert regie.status_code == 200, regie.text
    cockpit = regie.json()['regie']['operatorCockpit']
    assert cockpit['postCommitDiscipline']['mode'] == 'explicit_ack_only'
    assert cockpit['operatorSummary']['postCommitCount'] >= 1
    assert cockpit['operatorSummary']['hasRecentExplicitCommit'] is True
    row = cockpit['postCommitRows'][0]
    assert row['stagedStateCleared'] is True
    assert row['runtimeSuccessNotImplied'] is True
    assert 'explicit commit recorded' in row['summary'].lower()
    assert 'postCommitRows' not in regie.json()['regie'].get('tableOutput', {})
