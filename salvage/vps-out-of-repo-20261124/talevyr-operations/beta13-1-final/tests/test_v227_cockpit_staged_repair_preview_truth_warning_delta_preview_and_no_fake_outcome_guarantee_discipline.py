from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from branch_demo.cockpit_writeback_truth import build_cockpit_writeback_truth
from branch_demo.cockpit_repair_preview_truth import build_cockpit_repair_preview_truth
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_repair_preview_truth_exposes_warning_delta_without_guarantee() -> None:
    snapshot = {
        'operatorSummary': {'routingMode': 'manual_per_role'},
        'roleRows': [
            {'role': 'gm_presenter', 'label': 'GM Presenter', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': True, 'faultContainmentCoverage': 'bounded'},
            {'role': 'narrator', 'label': 'Narrator', 'slotId': 'slot_story', 'continuityCritical': True, 'tableFacing': True, 'faultContainmentCoverage': 'bounded'},
        ],
        'slotCards': [
            {
                'slotId': 'slot_story', 'slotLabel': 'Story slot', 'continuityRoleCount': 2, 'tableFacingRoleCount': 2,
                'readinessBand': 'ready', 'runtimeReachabilityBand': 'ready', 'launchReachabilityBand': 'watch', 'modelTruthBand': 'watch',
            },
            {
                'slotId': 'slot_backup', 'slotLabel': 'Backup slot', 'continuityRoleCount': 0, 'tableFacingRoleCount': 0,
                'readinessBand': 'ready', 'runtimeReachabilityBand': 'ready', 'launchReachabilityBand': 'watch', 'modelTruthBand': 'ready',
            },
        ],
        'warnings': [{'code': 'table_facing_role_fragility', 'severity': 'watch', 'text': 'Story slot carries multiple table-facing roles while model-truth confidence stays limited.'}],
    }
    writeback = build_cockpit_writeback_truth(snapshot)
    preview = build_cockpit_repair_preview_truth(snapshot, writeback['repairActions'])
    assert preview['previewDiscipline']['mode'] == 'warning_delta_only'
    assert preview['previewDiscipline']['noOutcomeGuarantee'] is True
    assert preview['previewDiscipline']['runtimeApplyNotImplied'] is True
    assert preview['repairPreviews']
    first = preview['repairPreviews'][0]
    assert first['noOutcomeGuarantee'] is True
    assert 'table_facing_role_fragility' in first['resolvedWarningCodes']
    assert first['warningCountAfter'] <= first['warningCountBefore']


def test_play_shell_exposes_preview_surfaces_without_table_leak(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-cockpit-preview"' in html
    assert 'id="regie-cockpit-preview"' in html

    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'director-cockpit-preview' not in table.text
    assert 'regie-cockpit-preview' not in table.text


def test_regie_bundle_exposes_preview_truth_only_in_cockpit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit preview',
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
        'seed': 73,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']
    regie = client.patch(f'/api/play/sessions/{session_id}/director-runtime', json={'activateRole': 'gm_presenter'})
    assert regie.status_code == 200, regie.text
    cockpit = regie.json()['regie']['operatorCockpit']
    assert cockpit['repairPreviewDiscipline']['mode'] == 'warning_delta_only'
    assert cockpit['repairPreviewDiscipline']['noOutcomeGuarantee'] is True
    assert cockpit['repairPreviews']
    assert cockpit['repairPreviews'][0]['runtimeApplyNotImplied'] is True
