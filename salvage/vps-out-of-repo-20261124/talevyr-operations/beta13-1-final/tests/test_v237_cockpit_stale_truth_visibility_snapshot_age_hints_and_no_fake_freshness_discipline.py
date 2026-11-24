from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.cockpit_stale_truth_visibility import build_cockpit_stale_truth_visibility
from tests.test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity import _fresh_client


def test_stale_truth_visibility_marks_recent_aging_stale_and_missing_timestamp() -> None:
    recent = build_cockpit_stale_truth_visibility(
        snapshot_built_at='2026-04-24T18:00:00Z',
        now_iso='2026-04-24T18:00:10Z',
    )
    assert recent['staleTruthDiscipline']['mode'] == 'bounded_age_hint_only'
    assert recent['staleTruthRows'][0]['hintKind'] == 'recent_snapshot_hint'

    aging = build_cockpit_stale_truth_visibility(
        snapshot_built_at='2026-04-24T18:00:00Z',
        now_iso='2026-04-24T18:01:10Z',
    )
    assert aging['staleTruthRows'][0]['hintKind'] == 'aging_snapshot_hint'

    stale = build_cockpit_stale_truth_visibility(
        snapshot_built_at='2026-04-24T18:00:00Z',
        now_iso='2026-04-24T18:03:30Z',
    )
    assert stale['staleTruthRows'][0]['hintKind'] == 'stale_snapshot_hint'

    missing = build_cockpit_stale_truth_visibility(snapshot_built_at='')
    assert missing['staleTruthRows'][0]['hintKind'] == 'timestamp_missing_no_freshness_claim'
    assert missing['staleTruthDiscipline']['noFakeFreshness'] is True


def test_play_shell_keeps_snapshot_age_hint_inside_cockpit_summary(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    play = client.get('/play')
    assert play.status_code == 200, play.text
    assert 'director-cockpit-summary' in play.text
    table = client.get('/table')
    assert table.status_code == 200, table.text
    assert 'Snapshot age:' not in table.text


def test_regie_bundle_exposes_stale_truth_visibility_only_in_operator_cockpit(tmp_path: Path) -> None:
    client = _fresh_client(tmp_path)
    response = client.post('/api/play/bootstrap', json={
        'campaignName': 'MJ cockpit stale truth visibility',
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
        'seed': 78,
    })
    assert response.status_code == 200, response.text
    session_id = response.json()['sessionId']

    regie = client.get(f'/api/play/sessions/{session_id}/gm-regie')
    assert regie.status_code == 200, regie.text
    cockpit = regie.json()['regie']['operatorCockpit']
    assert cockpit['staleTruthDiscipline']['mode'] == 'bounded_age_hint_only'
    assert cockpit['operatorSummary']['staleTruthCount'] >= 1
    assert cockpit['operatorSummary']['hasStaleTruthVisibility'] is True
    assert cockpit['snapshotBuiltAt']
    assert cockpit['staleTruthRows'][0]['hintKind'] in {'recent_snapshot_hint', 'aging_snapshot_hint', 'stale_snapshot_hint', 'timestamp_missing_no_freshness_claim'}
    assert 'staleTruthRows' not in regie.json()['regie'].get('tableOutput', {})
