from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.cockpit_stale_first_followup_truth import build_cockpit_stale_first_followup_truth
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_stale_first_followup_nudges_summary_reread_only_when_snapshot_is_aging_or_stale() -> None:
    aging = build_cockpit_stale_first_followup_truth(
        [
            {'guidanceId': 'g1', 'flowId': 'f1', 'openFirstSectionId': 'preview', 'openFirstSectionLabel': 'Repair preview', 'label': 'Repair preview'},
        ],
        [
            {'hintKind': 'aging_snapshot_hint', 'snapshotAgeBucket': 'aging'},
        ],
    )
    assert aging['staleFirstFollowupDiscipline']['mode'] == 'summary_reread_nudge_only'
    assert aging['staleFirstFollowupRows'][0]['staleFirstKind'] == 'summary_reread_first'
    assert aging['staleFirstFollowupRows'][0]['noExtraCockpitBranch'] is True

    recent = build_cockpit_stale_first_followup_truth(
        [
            {'guidanceId': 'g1', 'flowId': 'f1', 'openFirstSectionId': 'preview', 'openFirstSectionLabel': 'Repair preview', 'label': 'Repair preview'},
        ],
        [
            {'hintKind': 'recent_snapshot_hint', 'snapshotAgeBucket': 'recent'},
        ],
    )
    assert recent['staleFirstFollowupRows'] == []
    assert recent['hasStaleFirstFollowupGuidance'] is False


def test_play_shell_keeps_stale_first_followup_inside_cockpit_followup_surface(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    assert 'director-cockpit-followup' in play.text
    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'Stale-first restraint:' not in table.text


def test_regie_bundle_exposes_stale_first_followup_only_in_operator_cockpit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit stale first followup restraint',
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
        'seed': 79,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    cockpit = regie.json()['regie']['operatorCockpit']
    assert cockpit['staleFirstFollowupDiscipline']['mode'] == 'summary_reread_nudge_only'
    assert cockpit['operatorSummary']['staleFirstFollowupCount'] >= 0
    assert 'staleFirstFollowupRows' not in regie.json()['regie'].get('tableOutput', {})
