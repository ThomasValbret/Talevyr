#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any


def _load(path: str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding='utf-8'))


def analyze_case(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload.get('summary') if isinstance(payload.get('summary'), dict) else {}
    stats = summary.get('stats') if isinstance(summary.get('stats'), dict) else {}
    kinds = Counter(str(value) for value in (payload.get('canonicalEventKinds') or []))
    transitions = [row for row in (payload.get('transitions') or []) if isinstance(row, dict)]
    public_checks = payload.get('publicLeakChecks') if isinstance(payload.get('publicLeakChecks'), dict) else {}
    checks = {
        'fourTransitions': len(transitions) == 4,
        'fiveSceneSequence': int(summary.get('sceneCount') or 0) == 5,
        'clockAdvanced': int(((summary.get('clock') or {}).get('elapsedMinutes') or 0)) >= 1200,
        'returnedToOpeningLocation': bool(payload.get('returnedToOpeningLocation')),
        'persistentOriginElementSurvived': int(payload.get('persistentOriginElementCount') or 0) >= 1,
        'transientElementsExpired': int(payload.get('expiredElementCount') or 0) >= 1,
        'originAffordanceRestored': bool((payload.get('restoredCounts') or []) and int((payload.get('restoredCounts') or [])[-1]) >= 1),
        'frontsMovedOffscreen': int(stats.get('frontAdvances') or 0) >= 1,
        'npcsActedOffscreen': int(stats.get('npcOffscreenActions') or 0) >= 1,
        'sceneTransitionsCanonical': kinds['scene_transitioned'] == 4,
        'timePassageCanonical': kinds['world_time_advanced'] == 4,
        'npcStatusCanonical': kinds['consequence_npc_status'] >= 2,
        'publicProjectionHidesFronts': bool(public_checks.get('frontsAbsent')),
        'publicProjectionHidesBackgroundEvents': bool(public_checks.get('backgroundEventsAbsent')),
        'publicProjectionHidesFrontDrives': bool(public_checks.get('gmOnlyFrontDriveAbsent')),
        'promptCarriesWorldContinuity': 'Inter-scene world continuity' in str(payload.get('promptFrame') or ''),
        'noExtraProviderCalls': int(payload.get('providerCalls') or 0) == 0,
        'transitionTextsPresent': all(str(row.get('publicText') or '').strip() for row in transitions),
    }
    return {
        'case': str(payload.get('case') or ''),
        'status': 'ok' if all(checks.values()) else 'failed',
        'checks': checks,
        'metrics': {
            'elapsedMinutes': int(((summary.get('clock') or {}).get('elapsedMinutes') or 0)),
            'sceneCount': int(summary.get('sceneCount') or 0),
            'archivedSceneCount': int(summary.get('archivedSceneCount') or 0),
            'locationCount': int(summary.get('locationCount') or 0),
            'frontAdvances': int(stats.get('frontAdvances') or 0),
            'npcOffscreenActions': int(stats.get('npcOffscreenActions') or 0),
            'locationRevisits': int(stats.get('locationRevisits') or 0),
            'persistentOriginElementCount': int(payload.get('persistentOriginElementCount') or 0),
            'expiredElementCount': int(payload.get('expiredElementCount') or 0),
            'restoredCounts': list(payload.get('restoredCounts') or []),
            'providerCalls': int(payload.get('providerCalls') or 0),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', action='append', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    rows = [analyze_case(_load(path)) for path in args.input]
    result = {
        'scope': 'synthetic_structural_inter_scene_world_persistence_qa',
        'realModelQualityClaim': False,
        'status': 'ok' if rows and all(row['status'] == 'ok' for row in rows) else 'failed',
        'caseCount': len(rows),
        'cases': rows,
        'aggregate': {
            'totalTransitions': sum(row['metrics']['archivedSceneCount'] for row in rows),
            'totalElapsedMinutes': sum(row['metrics']['elapsedMinutes'] for row in rows),
            'totalFrontAdvances': sum(row['metrics']['frontAdvances'] for row in rows),
            'totalNpcOffscreenActions': sum(row['metrics']['npcOffscreenActions'] for row in rows),
            'totalProviderCalls': sum(row['metrics']['providerCalls'] for row in rows),
        },
    }
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['status'] == 'ok' else 1


if __name__ == '__main__':
    raise SystemExit(main())
