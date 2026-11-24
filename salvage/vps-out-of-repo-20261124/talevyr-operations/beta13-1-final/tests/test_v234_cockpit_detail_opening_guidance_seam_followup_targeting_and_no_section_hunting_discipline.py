from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.cockpit_detail_opening_truth import build_cockpit_detail_opening_truth
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_detail_opening_guidance_points_to_first_useful_cockpit_block_after_single_glance_flow() -> None:
    truth = build_cockpit_detail_opening_truth(
        [
            {
                'flowId': 'post_commit::latest_explicit_commit',
                'flowKind': 'post_commit_acknowledged',
                'label': 'Recent explicit cockpit commit',
            },
            {
                'flowId': 'staged::reroute_presenter',
                'flowKind': 'staged_commit_reread',
                'label': 'Reroute GM presenter',
                'priorityRank': 1,
            },
        ],
        [
            {'actionId': 'reroute_presenter', 'label': 'Reroute GM presenter', 'priorityRank': 1},
        ],
        [
            {'actionId': 'reroute_presenter', 'label': 'Reroute GM presenter', 'priorityRank': 1},
        ],
        [
            {'ackId': 'latest_explicit_commit', 'label': 'Recent explicit cockpit commit'},
        ],
        [
            {'label': 'Post-commit reread guidance'},
        ],
    )
    assert truth['detailOpeningDiscipline']['mode'] == 'bounded_followup_targeting_only'
    assert truth['detailOpeningDiscipline']['noSectionHunting'] is True
    assert truth['detailOpeningRows']
    assert truth['detailOpeningRows'][0]['openFirstSectionId'] == 'reread'
    assert truth['detailOpeningRows'][1]['openFirstSectionId'] == 'preview'



def test_play_shell_exposes_detail_opening_guidance_only_in_cockpit_surfaces(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    html = play.text
    assert 'id="director-cockpit-followup"' in html
    assert 'id="regie-cockpit-followup"' in html

    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'director-cockpit-followup' not in table.text
    assert 'regie-cockpit-followup' not in table.text



def test_regie_bundle_exposes_detail_opening_guidance_only_in_operator_cockpit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit detail opening guidance',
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
    assert cockpit['detailOpeningDiscipline']['mode'] == 'bounded_followup_targeting_only'
    assert cockpit['operatorSummary']['detailOpeningCount'] >= 1
    assert cockpit['operatorSummary']['hasDetailOpeningGuidance'] is True
    assert cockpit['detailOpeningRows'][0]['openFirstSectionId'] in {'preview', 'reread'}
    assert 'detailOpeningRows' not in regie.json()['regie'].get('tableOutput', {})
