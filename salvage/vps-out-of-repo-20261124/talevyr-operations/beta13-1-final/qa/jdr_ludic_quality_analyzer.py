#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARTIFACT_DIR = ROOT / 'qa' / 'artifacts' / 'v294'
EXPECTED_CASES = {
    'investigation_horror_realistic',
    'fantasy_adventure',
    'cyberpunk',
}


def load_case(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    data = json.loads(path.read_text(encoding='utf-8'))
    summary = data.get('summary') if isinstance(data.get('summary'), dict) else {}
    cases = summary.get('cases') if isinstance(summary.get('cases'), list) else []
    if len(cases) != 1 or not isinstance(cases[0], dict):
        raise ValueError(f'{path}: expected exactly one case result')
    return summary, cases[0]


def gate_case(case: dict[str, Any]) -> dict[str, Any]:
    ai_ratios = case.get('aiDecisionUniqueRatio') if isinstance(case.get('aiDecisionUniqueRatio'), dict) else {}
    checks = {
        'one_hour_equivalent': int(case.get('turnCount') or 0) >= 18,
        'no_stall': int(case.get('stalls') or 0) == 0,
        'balanced_participation': int(case.get('participationSpread') or 99) <= 1,
        'ai_choices_not_repetitive': min([float(v) for v in ai_ratios.values()] or [0.0]) >= 0.70,
        'ludic_frame_on_every_gm_beat': int(case.get('ludicFrameCoverage') or 0) == int(case.get('gmCalls') or 0),
        'rhythm_variety': len(case.get('phaseCounts') or {}) >= 5,
        'question_variety': len(case.get('questionShapeCounts') or {}) >= 4,
        'revelation_pacing_monotonic': bool(case.get('revealMonotonic')),
        'opener_variety': float(case.get('uniqueOpenerRatio') or 0.0) >= 0.75,
        'invitation_variety': float(case.get('uniqueQuestionRatio') or 0.0) >= 0.60,
        'no_generic_question_loop': int(case.get('genericQuestionCount') or 0) == 0,
        'bounded_consecutive_similarity': float(case.get('meanConsecutiveSimilarity') or 1.0) <= 0.72,
        'atmosphere_on_most_beats': float(case.get('atmosphereCoverage') or 0.0) >= 0.90,
        'sensory_rotation': len(case.get('sensoryChannelCounts') or {}) >= 4,
        'genre_integrity': not bool(case.get('genreContamination')),
        'hidden_truth_not_dumped': not bool(case.get('hiddenTruthLeaked')),
        'scenario_material_used': int(case.get('distinctLeadUses') or 0) >= min(3, int(case.get('leadCount') or 0)),
        'fronts_not_monopolized': float(case.get('frontDominance') or 1.0) <= 0.50,
        'branch_persists': int(case.get('branchBeats') or 0) >= 3 and int(case.get('branchOutputs') or 0) >= int(case.get('branchBeats') or 0),
        'two_canonical_states_reused_in_prompt': len(case.get('continuityStatesInFrames') or []) == 2,
        'two_canonical_states_visible_in_narration': len(case.get('continuityStatesInOutputs') or []) == 2,
        'rich_generated_scenario': int(case.get('frontCount') or 0) >= 3 and int(case.get('leadCount') or 0) >= 4 and int(case.get('routeCount') or 0) >= 3,
        'no_premature_scene_closure': str(case.get('sceneStatus') or '') == 'active',
    }
    return {
        'case': case.get('case'),
        'checks': checks,
        'failed': [name for name, ok in checks.items() if not ok],
        'ok': all(checks.values()),
    }


def baseline_comparison(final_cases: list[dict[str, Any]], baseline_path: Path | None) -> dict[str, Any]:
    if baseline_path is None or not baseline_path.exists():
        return {'available': False}
    baseline = json.loads(baseline_path.read_text(encoding='utf-8'))
    baseline_cases = {str(row.get('case')): row for row in (baseline.get('cases') or []) if isinstance(row, dict)}
    rows = []
    for final in final_cases:
        case_id = str(final.get('case'))
        before = baseline_cases.get(case_id) or {}
        rows.append({
            'case': case_id,
            'genericQuestions': {'before': int(before.get('genericQuestionCount') or 0), 'after': int(final.get('genericQuestionCount') or 0)},
            'ludicFrameCoverage': {'before': int(before.get('ludicFrameCoverage') or 0), 'after': int(final.get('ludicFrameCoverage') or 0)},
            'uniqueOpenerRatio': {'before': float(before.get('uniqueOpenerRatio') or 0.0), 'after': float(final.get('uniqueOpenerRatio') or 0.0)},
            'uniqueQuestionRatio': {'before': float(before.get('uniqueQuestionRatio') or 0.0), 'after': float(final.get('uniqueQuestionRatio') or 0.0)},
            'sensoryChannels': {'before': len(before.get('sensoryChannelCounts') or {}), 'after': len(final.get('sensoryChannelCounts') or {})},
            'canonicalContinuityNarrated': {'before': int(before.get('continuityOutputCoverageAfterChange') or 0), 'after': int(final.get('continuityOutputHits') or 0)},
        })
    return {
        'available': True,
        'rows': rows,
        'aggregate': {
            'genericQuestionsBefore': sum(row['genericQuestions']['before'] for row in rows),
            'genericQuestionsAfter': sum(row['genericQuestions']['after'] for row in rows),
            'meanUniqueOpenerBefore': round(mean(row['uniqueOpenerRatio']['before'] for row in rows), 3),
            'meanUniqueOpenerAfter': round(mean(row['uniqueOpenerRatio']['after'] for row in rows), 3),
            'meanUniqueQuestionBefore': round(mean(row['uniqueQuestionRatio']['before'] for row in rows), 3),
            'meanUniqueQuestionAfter': round(mean(row['uniqueQuestionRatio']['after'] for row in rows), 3),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description='Analyze v294 one-hour-equivalent JDR playtests.')
    parser.add_argument('--input', action='append', type=Path, dest='inputs')
    parser.add_argument('--baseline', type=Path, default=DEFAULT_ARTIFACT_DIR / 'baseline_metrics.json')
    parser.add_argument('--output', type=Path, default=DEFAULT_ARTIFACT_DIR / 'final_analysis.json')
    args = parser.parse_args()

    inputs = args.inputs or [
        DEFAULT_ARTIFACT_DIR / 'investigation_horror_one_hour.json',
        DEFAULT_ARTIFACT_DIR / 'fantasy_adventure_one_hour.json',
        DEFAULT_ARTIFACT_DIR / 'cyberpunk_one_hour.json',
    ]
    loaded = [load_case(path) for path in inputs]
    summaries = [row[0] for row in loaded]
    cases = [row[1] for row in loaded]
    case_ids = {str(row.get('case')) for row in cases}
    gates = [gate_case(row) for row in cases]
    cross_checks = {
        'three_expected_modes': case_ids == EXPECTED_CASES,
        'all_runner_outputs_green': all(str(summary.get('status')) == 'ok' for summary in summaries),
        'at_least_58_turns_total': sum(int(row.get('turnCount') or 0) for row in cases) >= 58,
        'seven_ai_player_seats': sum(max(0, len(row.get('participation') or {}) - 1) for row in cases) == 7,
        'one_gm_beat_per_turn': sum(int(row.get('gmCalls') or 0) for row in cases) == sum(int(row.get('turnCount') or 0) for row in cases),
        'no_hidden_truth_leak_anywhere': not any(bool(row.get('hiddenTruthLeaked')) for row in cases),
        'no_genre_contamination_anywhere': not any(bool(row.get('genreContamination')) for row in cases),
    }
    comparison = baseline_comparison(cases, args.baseline)
    result = {
        'version': 'v294_ludic_quality_analysis_v1',
        'scope': 'synthetic_structural_and_prompt_contract_one_hour_equivalent',
        'realModelQualityClaim': False,
        'caseGates': gates,
        'crossChecks': cross_checks,
        'baselineComparison': comparison,
        'totals': {
            'turns': sum(int(row.get('turnCount') or 0) for row in cases),
            'gmBeats': sum(int(row.get('gmCalls') or 0) for row in cases),
            'genericQuestions': sum(int(row.get('genericQuestionCount') or 0) for row in cases),
            'branchBeats': sum(int(row.get('branchBeats') or 0) for row in cases),
            'continuityOutputHits': sum(int(row.get('continuityOutputHits') or 0) for row in cases),
        },
    }
    result['ok'] = all(row['ok'] for row in gates) and all(cross_checks.values())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
