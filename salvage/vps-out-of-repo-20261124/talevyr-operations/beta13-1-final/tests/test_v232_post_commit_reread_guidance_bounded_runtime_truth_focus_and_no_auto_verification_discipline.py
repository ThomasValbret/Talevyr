from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.cockpit_post_commit_reread_truth import build_cockpit_post_commit_reread_truth
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_post_commit_reread_guidance_points_back_to_current_runtime_truth_without_auto_verification() -> None:
    truth = build_cockpit_post_commit_reread_truth(
        {
            'explicitCommitRecorded': True,
            'changedRoleIds': ['narrator'],
            'activateRoleRequested': True,
            'requestedActiveRole': 'gm_presenter',
        },
        {
            'roleRows': [
                {'role': 'narrator', 'label': 'Narrator', 'slotId': 'slot_b', 'tableFacing': True},
                {'role': 'gm_presenter', 'label': 'GM presenter', 'slotId': 'slot_a', 'tableFacing': True},
            ],
            'slotCards': [
                {'slotId': 'slot_a', 'slotLabel': 'Slot A', 'runtimeReachabilityBand': 'ready', 'modelTruthBand': 'ready', 'roleBearingConfidenceBand': 'ready'},
                {'slotId': 'slot_b', 'slotLabel': 'Slot B', 'runtimeReachabilityBand': 'watch', 'modelTruthBand': 'watch', 'roleBearingConfidenceBand': 'watch'},
            ],
        },
    )
    assert truth['postCommitRereadDiscipline']['mode'] == 'manual_reread_only'
    assert truth['postCommitRereadDiscipline']['noAutoVerification'] is True
    assert truth['postCommitRereadRows']
    assert truth['postCommitRereadRows'][0]['focusKind'] == 'operator_snapshot'
    assert any(row['focusKind'] == 'runtime_reachability' for row in truth['postCommitRereadRows'])


def test_play_shell_exposes_post_commit_reread_cockpit_surface_without_touching_table_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-cockpit-reread"' in html
    assert 'id="regie-cockpit-reread"' in html

    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'director-cockpit-reread' not in table.text
    assert 'regie-cockpit-reread' not in table.text


def test_regie_bundle_exposes_post_commit_reread_guidance_only_in_operator_cockpit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit reread guidance',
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
        'seed': 77,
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
    assert cockpit['postCommitRereadDiscipline']['mode'] == 'manual_reread_only'
    assert cockpit['operatorSummary']['postCommitRereadCount'] >= 1
    assert cockpit['operatorSummary']['hasPostCommitRereadGuidance'] is True
    assert cockpit['postCommitRereadRows'][0]['focusKind'] == 'operator_snapshot'
    assert 'postCommitRereadRows' not in regie.json()['regie'].get('tableOutput', {})
