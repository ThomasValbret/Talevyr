from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.cockpit_writeback_truth import build_cockpit_writeback_truth
from branch_demo.cockpit_repair_preview_truth import build_cockpit_repair_preview_truth
from branch_demo.cockpit_repair_priority_truth import build_cockpit_repair_priority_truth
from branch_demo.cockpit_commit_seam_truth import build_cockpit_commit_seam_truth
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def _sample_snapshot():
    return {
        'operatorSummary': {'routingMode': 'manual_per_role'},
        'roleRows': [
            {'role': 'gm_presenter', 'label': 'GM Presenter', 'groupLabel': 'Presentation', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': True, 'faultContainmentCoverage': 'bounded'},
            {'role': 'narrator', 'label': 'Narrator', 'groupLabel': 'Presentation', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': True, 'faultContainmentCoverage': 'bounded'},
            {'role': 'rules_arbiter', 'label': 'Rules Arbiter', 'groupLabel': 'Rules / arbitration', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': False, 'faultContainmentCoverage': 'bounded'},
        ],
        'slotCards': [
            {'slotId': 'slot_story', 'slotLabel': 'Story slot', 'continuityRoleCount': 3, 'tableFacingRoleCount': 2, 'readinessBand': 'ready', 'runtimeReachabilityBand': 'ready', 'launchReachabilityBand': 'watch', 'modelTruthBand': 'watch'},
            {'slotId': 'slot_backup', 'slotLabel': 'Backup slot', 'continuityRoleCount': 0, 'tableFacingRoleCount': 0, 'readinessBand': 'ready', 'runtimeReachabilityBand': 'ready', 'launchReachabilityBand': 'watch', 'modelTruthBand': 'ready'},
        ],
        'warnings': [
            {'code': 'continuity_role_concentration', 'severity': 'watch', 'text': 'Story slot carries 3 continuity-critical roles.'},
            {'code': 'table_facing_role_fragility', 'severity': 'watch', 'text': 'Story slot carries multiple table-facing roles while model-truth confidence stays limited.'},
        ],
    }


def test_commit_seam_truth_exposes_explicit_next_step_without_implicit_apply() -> None:
    snapshot = _sample_snapshot()
    writeback = build_cockpit_writeback_truth(snapshot)
    preview = build_cockpit_repair_preview_truth(snapshot, writeback['repairActions'])
    priority = build_cockpit_repair_priority_truth(writeback['repairActions'], preview['repairPreviews'])
    seam = build_cockpit_commit_seam_truth(writeback['repairActions'], preview['repairPreviews'], priority['priorityRows'])
    assert seam['commitSeamDiscipline']['mode'] == 'explicit_next_step_only'
    assert seam['commitSeamDiscipline']['implicitLiveApplyBlocked'] is True
    assert seam['commitSeamRows']
    first = seam['commitSeamRows'][0]
    assert first['stageState'] == 'staged_not_committed'
    assert first['saveOrApplyStillRequired'] is True
    assert first['nothingLiveChangedYet'] is True
    assert 'explicitly' in first['workshopNextStepLabel'].lower()
    assert 'apply ai runtime changes explicitly' in first['liveNextStepLabel'].lower()


def test_play_shell_exposes_commit_seam_surfaces_without_table_leak(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-cockpit-commit"' in html
    assert 'id="regie-cockpit-commit"' in html

    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'director-cockpit-commit' not in table.text
    assert 'regie-cockpit-commit' not in table.text


def test_regie_bundle_exposes_commit_seam_only_in_operator_cockpit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit commit seam',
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
        'seed': 75,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']
    regie = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={'activateRole': 'gm_presenter'})
    assert regie.status_code == 200, regie.text
    cockpit = regie.json()['regie']['operatorCockpit']
    assert cockpit['commitSeamDiscipline']['mode'] == 'explicit_next_step_only'
    assert cockpit['commitSeamRows']
    assert cockpit['operatorSummary']['commitSeamCount'] >= 1
    assert cockpit['operatorSummary']['hasExplicitNextStepContract'] is True
    assert 'commitSeamRows' not in regie.json()['regie'].get('tableOutput', {})
