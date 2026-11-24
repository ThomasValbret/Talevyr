from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from branch_demo.cockpit_writeback_truth import build_cockpit_writeback_truth
from main import app
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_writeback_truth_produces_staged_only_repairs() -> None:
    snapshot = {
        'operatorSummary': {'routingMode': 'manual_per_role'},
        'roleRows': [
            {'role': 'gm_presenter', 'label': 'GM Presenter', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': True, 'fallbackCoverage': 'none'},
            {'role': 'narrator', 'label': 'Narrator', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': True, 'fallbackCoverage': 'none'},
            {'role': 'npc_director', 'label': 'NPC Director', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': False, 'fallbackCoverage': 'none'},
            {'role': 'rules_arbiter', 'label': 'Rules Arbiter', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': False, 'fallbackCoverage': 'none'},
        ],
        'slotCards': [
            {
                'slotId': 'slot_story', 'slotLabel': 'Story slot', 'continuityRoleCount': 4, 'tableFacingRoleCount': 2,
                'readinessBand': 'ready', 'runtimeReachabilityBand': 'ready', 'launchReachabilityBand': 'watch', 'modelTruthBand': 'watch',
            },
            {
                'slotId': 'slot_backup', 'slotLabel': 'Backup slot', 'continuityRoleCount': 0, 'tableFacingRoleCount': 0,
                'readinessBand': 'ready', 'runtimeReachabilityBand': 'ready', 'launchReachabilityBand': 'watch', 'modelTruthBand': 'ready',
            },
        ],
        'warnings': [{'code': 'continuity_role_concentration', 'severity': 'watch', 'text': 'Story slot carries 4 continuity-critical roles.'}],
    }
    writeback = build_cockpit_writeback_truth(snapshot)
    assert writeback['writebackDiscipline']['mode'] == 'staged_only'
    assert writeback['writebackDiscipline']['explicitSaveRequired'] is True
    assert writeback['writebackDiscipline']['autoApplyBlocked'] is True
    assert writeback['repairActions']
    action = writeback['repairActions'][0]
    assert action['stageOnly'] is True
    assert action['providerPoolMutationBlocked'] is True
    assert action['activateRoleChangeBlocked'] is True
    assert action['perRoleSlotPatch']


def test_play_shell_exposes_cockpit_writeback_surfaces_without_table_leak(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-cockpit-actions"' in html
    assert 'id="director-cockpit-writeback-note"' in html
    assert 'id="regie-cockpit-actions"' in html
    assert 'id="regie-cockpit-writeback-note"' in html

    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'director-cockpit-actions' not in table.text
    assert 'regie-cockpit-actions' not in table.text


def test_regie_bundle_exposes_bounded_repair_actions_not_live_auto_apply(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit writeback',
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
        'seed': 72,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']
    regie = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={'activateRole': 'gm_presenter'})
    assert regie.status_code == 200, regie.text
    cockpit = regie.json()['regie']['operatorCockpit']
    assert cockpit['writebackDiscipline']['mode'] == 'staged_only'
    assert cockpit['writebackDiscipline']['autoApplyBlocked'] is True
    assert cockpit['operatorSummary']['repairActionCount'] >= 1
    assert cockpit['operatorSummary']['hasBoundedRepairPath'] is True
    assert cockpit['repairActions']
    assert any(action['routingMode'] == 'manual_per_role' for action in cockpit['repairActions'])
