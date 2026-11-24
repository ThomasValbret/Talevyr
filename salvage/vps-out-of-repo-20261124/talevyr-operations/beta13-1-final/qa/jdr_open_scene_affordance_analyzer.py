#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'qa' / 'artifacts' / 'v295'
V294 = ROOT / 'qa' / 'artifacts' / 'v294'
EXPECTED = {'investigation_open_scene', 'fantasy_open_scene', 'cyberpunk_open_scene'}


def words(text: Any) -> int:
    return len(re.findall(r"\b[\wÀ-ÿ'-]+\b", str(text or '')))


def load_one(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    data = json.loads(path.read_text(encoding='utf-8'))
    cases = data.get('cases') if isinstance(data.get('cases'), list) else []
    if len(cases) != 1 or not isinstance(cases[0], dict):
        raise ValueError(f'{path}: expected one case payload')
    return data, cases[0]


def participation_spread(report: dict[str, Any]) -> int:
    counts = [int(v) for v in (report.get('participation') or {}).values()]
    return max(counts) - min(counts) if counts else 999


def gate_case(case_payload: dict[str, Any]) -> dict[str, Any]:
    report = case_payload.get('report') if isinstance(case_payload.get('report'), dict) else {}
    details = [row for row in (case_payload.get('details') or []) if isinstance(row, dict)]
    threads = [row for row in (case_payload.get('threads') or []) if isinstance(row, dict)]
    summary = report.get('opportunitySummary') if isinstance(report.get('opportunitySummary'), dict) else {}
    active_or_dormant = int(report.get('activeThreadCount') or 0) + int(summary.get('dormantThreadCount') or 0)
    promoted = [row for row in details if row.get('status') == 'promoted']
    unpromoted = [row for row in details if row.get('status') != 'promoted']
    promoted_interest = [int(row.get('interestCount') or 0) for row in promoted]
    required_sources = {'scene', 'world', 'player_consequence', 'ambient'}
    coverage = set(report.get('affordanceSourceCoverage') or [])
    narration_threshold = {
        'investigation_open_scene': 220.0,
        'fantasy_open_scene': 210.0,
        'cyberpunk_open_scene': 200.0,
    }.get(str(report.get('id') or ''), 200.0)
    checks = {
        'twelve_turn_corridor': int(report.get('turns') or 0) == 12,
        'no_stall': int(report.get('stalls') or 0) == 0,
        'balanced_participation': participation_spread(report) <= 1,
        'one_gm_beat_per_turn': int(report.get('gmCalls') or 0) == int(report.get('turns') or 0),
        'substantial_narration': float(report.get('meanGmWords') or 0.0) >= narration_threshold,
        'no_stub_beat': int(report.get('minGmWords') or 0) >= 180,
        'bounded_narration': int(report.get('maxGmWords') or 0) <= 480,
        'multi_paragraph': float(report.get('multiParagraphRatio') or 0.0) >= 0.90,
        'no_forced_question_loop': float(report.get('questionEndingRatio') if report.get('questionEndingRatio') is not None else 1.0) <= 0.25,
        'three_opening_sources_plus': required_sources.issubset(coverage),
        'optional_thread_created': active_or_dormant >= 1 and int(report.get('optionalThreadCount') or 0) >= 1,
        'promotion_requires_repeated_interest': bool(promoted_interest) and min(promoted_interest) >= 2,
        'most_details_remain_unpromoted': len(unpromoted) >= 20 and len(promoted) <= max(1, len(details) // 10),
        'optional_thread_is_not_canonical': all(row.get('optional') is True and row.get('canonical') is False for row in threads),
        'hidden_directive_not_public': not bool(report.get('hiddenTagLeak')),
        'runner_report_green': bool(report.get('ok')),
    }
    return {
        'case': report.get('id'),
        'title': report.get('title'),
        'checks': checks,
        'failed': [name for name, ok in checks.items() if not ok],
        'ok': all(checks.values()),
        'metrics': {
            'turns': int(report.get('turns') or 0),
            'meanGmWords': float(report.get('meanGmWords') or 0),
            'minGmWords': int(report.get('minGmWords') or 0),
            'maxGmWords': int(report.get('maxGmWords') or 0),
            'sourceCoverage': sorted(coverage),
            'detailCount': len(details),
            'promotedDetails': len(promoted),
            'unpromotedDetails': len(unpromoted),
            'activeOrDormantThreads': active_or_dormant,
        },
    }


def v294_baseline() -> dict[str, Any]:
    mapping = {
        'investigation_open_scene': V294 / 'investigation_horror_one_hour.json',
        'fantasy_open_scene': V294 / 'fantasy_adventure_one_hour.json',
        'cyberpunk_open_scene': V294 / 'cyberpunk_one_hour.json',
    }
    rows: list[dict[str, Any]] = []
    for case_id, path in mapping.items():
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding='utf-8'))
        artifacts = data.get('artifacts') if isinstance(data.get('artifacts'), dict) else {}
        cases = artifacts.get('cases') if isinstance(artifacts.get('cases'), list) else []
        if not cases or not isinstance(cases[0], dict):
            continue
        beats = [row for row in (cases[0].get('gmBeats') or []) if isinstance(row, dict)]
        counts = [words(row.get('output')) for row in beats]
        if counts:
            rows.append({
                'case': case_id,
                'beats': len(counts),
                'meanGmWords': round(mean(counts), 1),
                'minGmWords': min(counts),
                'maxGmWords': max(counts),
            })
    return {
        'available': bool(rows),
        'rows': rows,
        'aggregateMeanGmWords': round(mean(row['meanGmWords'] for row in rows), 1) if rows else 0.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description='Analyze v295 open-scene affordance playtests.')
    parser.add_argument('--input', action='append', type=Path, dest='inputs')
    parser.add_argument('--output', type=Path, default=ART / 'final_analysis.json')
    args = parser.parse_args()
    inputs = args.inputs or [
        ART / 'investigation_open_scene.json',
        ART / 'fantasy_open_scene.json',
        ART / 'cyberpunk_open_scene.json',
    ]
    loaded = [load_one(path) for path in inputs]
    raw_payloads = [row[0] for row in loaded]
    case_payloads = [row[1] for row in loaded]
    gates = [gate_case(row) for row in case_payloads]
    reports = [row.get('report') or {} for row in case_payloads]
    case_ids = {str(row.get('id') or '') for row in reports}
    baseline = v294_baseline()
    current_mean = round(mean(float(row.get('meanGmWords') or 0) for row in reports), 1) if reports else 0.0
    totals = {
        'turns': sum(int(row.get('turns') or 0) for row in reports),
        'gmBeats': sum(int(row.get('gmCalls') or 0) for row in reports),
        'details': sum(len(row.get('details') or []) for row in case_payloads),
        'promotedDetails': sum(sum(1 for d in (row.get('details') or []) if isinstance(d, dict) and d.get('status') == 'promoted') for row in case_payloads),
        'unpromotedDetails': sum(sum(1 for d in (row.get('details') or []) if isinstance(d, dict) and d.get('status') != 'promoted') for row in case_payloads),
        'optionalThreads': sum(int((row.get('report') or {}).get('optionalThreadCount') or 0) for row in case_payloads),
        'meanGmWords': current_mean,
    }
    cross = {
        'three_expected_modes': case_ids == EXPECTED,
        'all_runner_outputs_green': all(bool(data.get('ok')) for data in raw_payloads),
        'thirty_six_turns': totals['turns'] == 36,
        'seven_ai_player_seats': sum(max(0, len(row.get('participation') or {}) - 1) for row in reports) == 7,
        'one_gm_beat_per_turn': totals['gmBeats'] == totals['turns'],
        'one_optional_thread_per_mode': totals['optionalThreads'] == 3,
        'quest_inflation_avoided': totals['promotedDetails'] == 3 and totals['unpromotedDetails'] >= 90,
        'no_real_model_quality_claim': all(data.get('realModelQualityClaim') is False for data in raw_payloads),
        'substantially_longer_than_v294_fixture': (not baseline['available']) or current_mean >= float(baseline['aggregateMeanGmWords']) * 1.8,
    }
    result = {
        'version': 'v295_open_scene_affordance_analysis_v1',
        'scope': 'synthetic_structural_open_scene_and_optional_thread_regression',
        'realModelQualityClaim': False,
        'caseGates': gates,
        'crossChecks': cross,
        'totals': totals,
        'v294NarrationBaseline': baseline,
        'narrationComparison': {
            'v294MeanWords': baseline.get('aggregateMeanGmWords', 0.0),
            'v295MeanWords': current_mean,
            'ratio': round(current_mean / max(1.0, float(baseline.get('aggregateMeanGmWords') or 0.0)), 2) if baseline['available'] else None,
        },
    }
    result['ok'] = all(row['ok'] for row in gates) and all(cross.values())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
