from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.cockpit_why_this_first_truth import build_cockpit_why_this_first_truth
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_why_this_first_reason_text_stays_bounded_and_non_duplicative() -> None:
    truth = build_cockpit_why_this_first_truth([
        {
            'guidanceId': 'open::post_commit',
            'flowId': 'post_commit::latest',
            'flowKind': 'post_commit_acknowledged',
            'label': 'Recent explicit cockpit commit',
            'openFirstSectionId': 'reread',
            'openFirstSectionLabel': 'Post-commit reread guidance',
        },
        {
            'guidanceId': 'open::staged',
            'flowId': 'staged::reroute_presenter',
            'flowKind': 'staged_commit_reread',
            'label': 'Reroute GM presenter',
            'openFirstSectionId': 'preview',
            'openFirstSectionLabel': 'Repair preview',
        },
    ])
    assert truth['whyThisFirstDiscipline']['mode'] == 'bounded_reason_only'
    assert truth['whyThisFirstDiscipline']['noDetailDuplication'] is True
    assert truth['whyThisFirstRows'][0]['reasonKind'] == 'recent_commit_first'
    assert 'Post-commit reread guidance' not in truth['whyThisFirstRows'][0]['reasonText']
    assert truth['whyThisFirstRows'][1]['reasonKind'] == 'staged_preview_first'
    assert len(truth['whyThisFirstRows']) == 2


def test_play_shell_keeps_why_this_first_inside_cockpit_followup_surface() -> None:
    client = _fresh_client(Path('/tmp'))
    play = client.get('/play')
    assert play.status_code == 200, play.text
    assert 'director-cockpit-followup' in play.text
    assert 'Why first:' not in client.get('/table').text


def test_regie_bundle_exposes_why_this_first_only_in_operator_cockpit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit why-this-first restraint',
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
    assert cockpit['whyThisFirstDiscipline']['mode'] == 'bounded_reason_only'
    assert cockpit['operatorSummary']['whyThisFirstCount'] >= 1
    assert cockpit['operatorSummary']['hasWhyThisFirstGuidance'] is True
    assert cockpit['whyThisFirstRows'][0]['reasonText']
    assert 'whyThisFirstRows' not in regie.json()['regie'].get('tableOutput', {})
