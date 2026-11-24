from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


RECENT_MAX_SECONDS = 20
AGING_MAX_SECONDS = 120


def _parse_utc(value: str) -> datetime | None:
    text = str(value or '').strip()
    if not text:
        return None
    try:
        if text.endswith('Z'):
            text = text[:-1] + '+00:00'
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except Exception:
        return None


def build_cockpit_stale_truth_visibility(
    *,
    snapshot_built_at: str | None,
    recent_commit_at: str | None = None,
    now_iso: str | None = None,
) -> dict[str, Any]:
    now_dt = _parse_utc(now_iso or '') or datetime.now(timezone.utc)
    snapshot_dt = _parse_utc(snapshot_built_at or '')
    commit_dt = _parse_utc(recent_commit_at or '')

    rows: list[dict[str, Any]] = []
    if snapshot_dt is None:
        rows.append({
            'hintId': 'snapshot_age',
            'hintKind': 'timestamp_missing_no_freshness_claim',
            'snapshotBuiltAt': str(snapshot_built_at or ''),
            'snapshotAgeSeconds': None,
            'snapshotAgeBucket': 'unknown',
            'hintText': 'No cockpit snapshot timestamp is available; do not assume this operator truth is fresh.',
            'currentTruthOnly': True,
            'noFakeFreshness': True,
        })
    else:
        age_seconds = max(0, int((now_dt - snapshot_dt).total_seconds()))
        if age_seconds <= RECENT_MAX_SECONDS:
            hint_kind = 'recent_snapshot_hint'
            bucket = 'recent'
            text = 'This cockpit snapshot was built very recently, but it still only reflects bounded current truth rather than guaranteed live freshness.'
        elif age_seconds <= AGING_MAX_SECONDS:
            hint_kind = 'aging_snapshot_hint'
            bucket = 'aging'
            text = 'This cockpit snapshot is starting to age; reread the current runtime truth if the next operator move matters.'
        else:
            hint_kind = 'stale_snapshot_hint'
            bucket = 'stale'
            text = 'This cockpit snapshot may now be stale; reread current runtime truth before leaning on fine operator detail.'
        row: dict[str, Any] = {
            'hintId': 'snapshot_age',
            'hintKind': hint_kind,
            'snapshotBuiltAt': snapshot_dt.replace(microsecond=0).isoformat().replace('+00:00', 'Z'),
            'snapshotAgeSeconds': age_seconds,
            'snapshotAgeBucket': bucket,
            'hintText': text,
            'currentTruthOnly': True,
            'noFakeFreshness': True,
        }
        if commit_dt is not None:
            row['recentCommitAt'] = commit_dt.replace(microsecond=0).isoformat().replace('+00:00', 'Z')
            row['recentCommitAgeSeconds'] = max(0, int((now_dt - commit_dt).total_seconds()))
        rows.append(row)

    return {
        'version': 'cockpit_stale_truth_visibility_v1',
        'staleTruthDiscipline': {
            'mode': 'bounded_age_hint_only',
            'snapshotAgeHints': True,
            'noFakeFreshness': True,
            'currentTruthOnly': True,
            'truthBoundary': 'bounded cockpit snapshot age hint only; does not claim live freshness or auto-verification',
        },
        'staleTruthRows': rows[:1],
        'staleTruthCount': min(len(rows), 1),
        'hasStaleTruthVisibility': bool(rows),
    }
