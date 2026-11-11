from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.cockpit_writeback_truth import build_cockpit_writeback_truth
from branch_demo.cockpit_repair_preview_truth import build_cockpit_repair_preview_truth
from branch_demo.cockpit_repair_priority_truth import build_cockpit_repair_priority_truth
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_priority_truth_ranks_staged_repairs_without_claiming_optimality() -> None:
    snapshot = {
        'operatorSummary': {'routingMode': 'manual_per_role'},
        'roleRows': [
            {'role': 'gm_presenter', 'label': 'GM Presenter', 'groupLabel': 'Presentation', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': True, 'faultContainmentCoverage': 'bounded'},
            {'role': 'narrator', 'label': 'Narrator', 'groupLabel': 'Presentation', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': True, 'faultContainmentCoverage': 'bounded'},
            {'role': 'rules_arbiter', 'label': 'Rules Arbiter', 'groupLabel': 'Rules / arbitration', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': False, 'faultContainmentCoverage': 'bounded'},
        ],
        'slotCards': [
            {
                'slotId': 'slot_story', 'slotLabel': 'Story slot', 'continuityRoleCount': 3, 'tableFacingRoleCount': 2,
                'readinessBand': 'ready', 'runtimeReachabilityBand': 'ready', 'launchReachabilityBand': 'watch', 'modelTruthBand': 'watch',
            },
            {
                'slotId': 'slot_backup', 'slotLabel': 'Backup slot', 'continuityRoleCount': 0, 'tableFacingRoleCount': 0,
                'readinessBand': 'ready', 'runtimeReachabilityBand': 'ready', 'launchReachabilityBand': 'watch', 'modelTruthBand': 'ready',
            },
        ],
        'warnings': [
            {'code': 'continuity_role_concentration', 'severity': 'watch', 'text': 'Story slot carries 3 continuity-critical roles.'},
            {'code': 'table_facing_role_fragility', 'severity': 'watch', 'text': 'Story slot carries multiple table-facing roles while model-truth confidence stays limited.'},
        ],
    }
    writeback = build_cockpit_writeback_truth(snapshot)
    preview = build_cockpit_repair_preview_truth(snapshot, writeback['repairActions'])
    priority = build_cockpit_repair_priority_truth(writeback['repairActions'], preview['repairPreviews'])
    assert priority['priorityDiscipline']['noOptimalRepairClaim'] is True
    assert priority['priorityDiscipline']['rankingBasis'] == 'warning_delta_plus_effort_hint'
    assert priority['priorityRows']
    first = priority['priorityRows'][0]
    assert first['priorityRank'] == 1
    assert first['priorityBand'] in {'strong_first_look', 'consider_next', 'situational_only'}
    assert first['valueBand'] in {'high', 'medium', 'low'}
    assert first['effortBand'] in {'low', 'medium'}
    assert 'repair' in first['label'].lower() or first['label']
    assert first['noOptimalRepairClaim'] is True
    assert first['runtimeOutcomeNotImplied'] is True


def test_regie_bundle_exposes_priority_rows_only_in_operator_cockpit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit priority',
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
        'seed': 74,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']
    regie = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={'activateRole': 'gm_presenter'})
    assert regie.status_code == 200, regie.text
    cockpit = regie.json()['regie']['operatorCockpit']
    assert cockpit['repairPriorityDiscipline']['noOptimalRepairClaim'] is True
    assert cockpit['repairPriorityRows']
    assert cockpit['operatorSummary']['repairPriorityCount'] >= 1
    assert 'repairPriorityRows' not in regie.json()['regie'].get('tableOutput', {})


def test_play_shell_can_render_priority_hints_without_table_leak() -> None:
    play_js = Path('branch_demo_static/play-assets/play.js').read_text(encoding='utf-8')
    assert 'computeCockpitRepairPrioritySnapshot' in play_js
    assert 'no implied best repair' in play_js
    table_html = Path('branch_demo_static/table.html').read_text(encoding='utf-8')
    assert 'repairPriorityRows' not in table_html
