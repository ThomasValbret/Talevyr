from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.cockpit_seam_flow_truth import build_cockpit_seam_flow_truth
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_seam_flow_compresses_staged_commit_and_reread_into_bounded_single_glance_rows() -> None:
    truth = build_cockpit_seam_flow_truth(
        [
            {
                'actionId': 'reroute_presenter',
                'label': 'Reroute GM presenter',
                'priorityRank': 1,
                'nextStepSummary': 'Explicit commit still required before anything changes live.',
            },
            {
                'actionId': 'move_narrator',
                'label': 'Move narrator',
                'priorityRank': 2,
                'nextStepSummary': 'Inspect the bounded preview first, then commit explicitly if still worthwhile.',
            },
        ],
        [
            {
                'ackId': 'latest_explicit_commit',
                'label': 'Recent explicit cockpit commit',
                'summary': 'Explicit cockpit commit recorded. Runtime success is not implied.',
            }
        ],
        [
            {
                'label': 'Re-read current operator snapshot first',
                'summary': 'Start with the current operator snapshot for the touched routing state.',
            }
        ],
    )
    assert truth['seamFlowDiscipline']['mode'] == 'single_glance_only'
    assert truth['seamFlowDiscipline']['noCockpitBloat'] is True
    assert truth['seamFlowCount'] == 3
    assert truth['seamFlowRows'][0]['flowKind'] == 'post_commit_acknowledged'
    assert 're-read current operator snapshot first' in truth['seamFlowRows'][0]['singleGlanceSummary'].lower()
    assert truth['seamFlowRows'][1]['flowKind'] == 'staged_commit_reread'


def test_play_shell_exposes_single_glance_flow_only_in_cockpit_surfaces(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-cockpit-flow"' in html
    assert 'id="regie-cockpit-flow"' in html

    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'director-cockpit-flow' not in table.text
    assert 'regie-cockpit-flow' not in table.text


def test_regie_bundle_exposes_single_glance_flow_only_in_operator_cockpit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit seam compression',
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
    assert cockpit['seamFlowDiscipline']['mode'] == 'single_glance_only'
    assert cockpit['operatorSummary']['seamFlowCount'] >= 1
    assert cockpit['operatorSummary']['hasSingleGlanceSeamFlow'] is True
    assert cockpit['seamFlowRows'][0]['singleGlanceSummary']
    assert 'seamFlowRows' not in regie.json()['regie'].get('tableOutput', {})
