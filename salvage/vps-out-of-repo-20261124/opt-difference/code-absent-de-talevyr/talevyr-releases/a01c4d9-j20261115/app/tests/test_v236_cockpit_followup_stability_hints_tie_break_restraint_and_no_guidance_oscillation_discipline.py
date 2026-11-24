from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.cockpit_followup_stability_truth import build_cockpit_followup_stability_truth
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_followup_stability_marks_stable_first_target_or_bounded_tie_break() -> None:
    stable = build_cockpit_followup_stability_truth(
        [
            {'guidanceId': 'g1', 'flowId': 'f1', 'openFirstSectionId': 'preview', 'label': 'Repair preview', 'priorityRank': 1},
            {'guidanceId': 'g2', 'flowId': 'f2', 'openFirstSectionId': 'reread', 'label': 'Reread runtime truth', 'priorityRank': 2},
        ],
        [{'guidanceId': 'g1', 'reasonKind': 'staged_preview_first'}],
    )
    assert stable['followupStabilityDiscipline']['mode'] == 'bounded_stability_hint_only'
    assert stable['followupStabilityRows'][0]['stabilityKind'] == 'stable_first_target'

    tie = build_cockpit_followup_stability_truth(
        [
            {'guidanceId': 'g1', 'flowId': 'f1', 'openFirstSectionId': 'preview', 'label': 'Repair preview', 'priorityRank': 1},
            {'guidanceId': 'g2', 'flowId': 'f2', 'openFirstSectionId': 'reread', 'label': 'Reread runtime truth', 'priorityRank': 1},
        ],
        [{'guidanceId': 'g1', 'reasonKind': 'staged_preview_first'}],
    )
    assert tie['followupStabilityRows'][0]['stabilityKind'] == 'bounded_tie_break'
    assert tie['followupStabilityRows'][0]['boundedTieBreak'] is True


def test_play_shell_keeps_followup_stability_inside_cockpit_followup_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    assert 'director-cockpit-followup' in play.text
    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'Follow-up stability:' not in table.text


def test_regie_bundle_exposes_followup_stability_only_in_operator_cockpit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit followup stability hints',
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
    assert cockpit['followupStabilityDiscipline']['mode'] == 'bounded_stability_hint_only'
    assert cockpit['operatorSummary']['followupStabilityCount'] >= 1
    assert cockpit['operatorSummary']['hasFollowupStabilityGuidance'] is True
    assert cockpit['followupStabilityRows'][0]['stabilityKind'] in {'stable_first_target', 'bounded_tie_break'}
    assert 'followupStabilityRows' not in regie.json()['regie'].get('tableOutput', {})
