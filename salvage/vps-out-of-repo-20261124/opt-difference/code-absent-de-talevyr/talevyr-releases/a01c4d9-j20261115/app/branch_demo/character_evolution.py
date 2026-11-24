from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from branch_demo.temporal_memory import ensure_temporal_memory
from branch_demo.development_evidence import normalize_evidence_synthesis_policy, structured_evolution_candidates


CHARACTER_EVOLUTION_VERSION = 'character_evolution_depth_v2'
ALLOWED_DEVELOPMENT_SIGNAL_KINDS = {
    'aversion',
    'loyalty',
    'internalized_debt',
    'value_shift',
    'goal_revision',
    'ambivalence',
}
ALLOWED_SIGNAL_EFFECTS = {'reinforce', 'challenge', 'retire'}
ALLOWED_SIGNAL_SALIENCE = {'routine', 'significant', 'major', 'transformative'}

DEFAULT_EVOLUTION_POLICY = {
    'mode': 'conservative_evidence',
    'repetition': {
        'minEvidenceCount': 3,
        'minDistinctRounds': 2,
        'minEvidenceScore': 6,
    },
    'relationshipConsolidation': {
        'minEvidenceCount': 2,
        'minDistinctRounds': 2,
        'minTrustDeltaScore': 3,
        'positiveTrustFloor': 2,
        'negativeTrustCeiling': -2,
    },
    'ambivalence': {
        'minPositiveScore': 2,
        'minNegativeScore': 2,
        'minDirectionSwitches': 2,
        'minDistinctRounds': 3,
        'neutralTrustAbsMax': 1,
    },
    'evidenceSynthesis': {},
    'majorEvent': {
        'requiresDurableHint': True,
        'acceptedSalience': ['major', 'transformative'],
    },
    'maxDurableAdaptationsPerActor': 8,
    'maxCandidatesPerActor': 12,
    'truth': 'derived_from_canonical_history_with_structured_evidence_quality_not_independent_psychology',
}


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _actor_rows(state: dict[str, Any]) -> list[dict[str, Any]]:
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    rows: list[dict[str, Any]] = []
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        for row in actors.get(bucket) or []:
            if isinstance(row, dict) and str(row.get('id') or ''):
                rows.append(row)
    return rows


def _actors_by_id(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(row.get('id')): row for row in _actor_rows(state)}


def normalize_evolution_policy(value: Any) -> dict[str, Any]:
    raw = value if isinstance(value, dict) else {}
    policy = deepcopy(DEFAULT_EVOLUTION_POLICY)
    if str(raw.get('mode') or '') in {'conservative_evidence', 'disabled'}:
        policy['mode'] = str(raw.get('mode'))
    for section in ('repetition', 'relationshipConsolidation', 'majorEvent', 'ambivalence'):
        patch = raw.get(section) if isinstance(raw.get(section), dict) else {}
        policy[section].update(deepcopy(patch))
    for key in ('maxDurableAdaptationsPerActor', 'maxCandidatesPerActor'):
        if key in raw:
            try:
                policy[key] = max(1, min(40, int(raw.get(key))))
            except Exception:
                pass
    rep = policy['repetition']
    rep['minEvidenceCount'] = max(2, min(8, int(rep.get('minEvidenceCount') or 3)))
    rep['minDistinctRounds'] = max(1, min(6, int(rep.get('minDistinctRounds') or 2)))
    rep['minEvidenceScore'] = max(2, min(24, int(rep.get('minEvidenceScore') or 6)))
    rel = policy['relationshipConsolidation']
    rel['minEvidenceCount'] = max(2, min(8, int(rel.get('minEvidenceCount') or 2)))
    rel['minDistinctRounds'] = max(1, min(6, int(rel.get('minDistinctRounds') or 2)))
    rel['minTrustDeltaScore'] = max(2, min(12, int(rel.get('minTrustDeltaScore') or 3)))
    rel['positiveTrustFloor'] = max(1, min(5, int(rel.get('positiveTrustFloor') or 2)))
    rel['negativeTrustCeiling'] = min(-1, max(-5, int(rel.get('negativeTrustCeiling') or -2)))
    amb = policy['ambivalence']
    amb['minPositiveScore'] = max(1, min(12, int(amb.get('minPositiveScore') or 2)))
    amb['minNegativeScore'] = max(1, min(12, int(amb.get('minNegativeScore') or 2)))
    amb['minDirectionSwitches'] = max(1, min(8, int(amb.get('minDirectionSwitches') or 2)))
    amb['minDistinctRounds'] = max(2, min(8, int(amb.get('minDistinctRounds') or 3)))
    amb['neutralTrustAbsMax'] = max(0, min(3, int(amb.get('neutralTrustAbsMax') or 1)))
    accepted = [str(v) for v in (policy['majorEvent'].get('acceptedSalience') or []) if str(v) in ALLOWED_SIGNAL_SALIENCE]
    policy['majorEvent']['acceptedSalience'] = accepted or ['major', 'transformative']
    policy['majorEvent']['requiresDurableHint'] = bool(policy['majorEvent'].get('requiresDurableHint', True))
    policy['evidenceSynthesis'] = normalize_evidence_synthesis_policy(raw.get('evidenceSynthesis'))
    policy['truth'] = 'derived_from_canonical_history_with_structured_evidence_quality_not_independent_psychology'
    return policy


def ensure_evolution_policy(state: dict[str, Any]) -> dict[str, Any]:
    config = state.get('config') if isinstance(state.get('config'), dict) else {}
    policy = normalize_evolution_policy(config.get('characterEvolutionPolicy'))
    config['characterEvolutionPolicy'] = deepcopy(policy)
    state['config'] = config
    return policy


def normalize_development_signals(
    state: dict[str, Any],
    value: Any,
    *,
    default_actor_id: str = '',
) -> list[dict[str, Any]]:
    """Validate explicit development evidence attached to a canonical event.

    This function does not infer psychology.  It only normalizes explicit signals
    supplied by trusted deterministic/operator code.  Same-call GM proposals are
    prevented from auto-committing these signals elsewhere.
    """
    actors = _actors_by_id(state)
    rows = value if isinstance(value, list) else []
    result: list[dict[str, Any]] = []
    for raw in rows[:8]:
        if not isinstance(raw, dict):
            continue
        kind = str(raw.get('kind') or '').strip().lower()
        actor_id = str(raw.get('actorId') or default_actor_id or '').strip()
        if kind not in ALLOWED_DEVELOPMENT_SIGNAL_KINDS or actor_id not in actors:
            continue
        target_actor_id = str(raw.get('targetActorId') or '').strip()
        if target_actor_id and target_actor_id not in actors:
            target_actor_id = ''
        subject = ' '.join(str(raw.get('subject') or '').split())[:180]
        if not subject and target_actor_id:
            subject = str((actors.get(target_actor_id) or {}).get('name') or target_actor_id)
        if not subject and kind != 'goal_revision':
            continue
        effect = str(raw.get('effect') or 'reinforce').strip().lower()
        if effect not in ALLOWED_SIGNAL_EFFECTS:
            effect = 'reinforce'
        salience = str(raw.get('salience') or 'routine').strip().lower()
        if salience not in ALLOWED_SIGNAL_SALIENCE:
            salience = 'routine'
        try:
            weight = max(1, min(3, int(raw.get('weight') or 1)))
        except Exception:
            weight = 1
        operation = str(raw.get('operation') or '').strip().lower()
        if kind == 'goal_revision' and operation not in {'abandon_baseline', 'replace_baseline', 'restore_baseline'}:
            continue
        result.append({
            'actorId': actor_id,
            'kind': kind,
            'subject': subject,
            'targetActorId': target_actor_id,
            'effect': effect,
            'salience': salience,
            'weight': weight,
            'durableHint': bool(raw.get('durableHint')),
            'operation': operation if kind == 'goal_revision' else '',
            'replacementText': ' '.join(str(raw.get('replacementText') or '').split())[:320] if kind == 'goal_revision' else '',
            'note': ' '.join(str(raw.get('note') or '').split())[:280],
            'episodeKey': ' '.join(str(raw.get('episodeKey') or '').split())[:160],
        })
    return result


def _event_maps(state: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], dict[int, dict[str, Any]]]:
    ensure_temporal_memory(state)
    events = [row for row in ((state.get('canonicalTimeline') or {}).get('events') or []) if isinstance(row, dict)]
    return (
        {str(row.get('id') or ''): row for row in events if str(row.get('id') or '')},
        {int(row.get('seq') or 0): row for row in events if int(row.get('seq') or 0) > 0},
    )


def _visible_event_ids(state: dict[str, Any], actor_id: str) -> set[str]:
    ensure_temporal_memory(state)
    row = ((state.get('actorBeliefRuntime') or {}).get('actors') or {}).get(actor_id)
    if not isinstance(row, dict):
        return set()
    return {str(v) for v in (row.get('eventIds') or []) if str(v)}


def _signal_score(signal: dict[str, Any]) -> int:
    salience_bonus = {'routine': 0, 'significant': 1, 'major': 2, 'transformative': 3}.get(str(signal.get('salience') or ''), 0)
    return max(1, int(signal.get('weight') or 1) + salience_bonus)


def _explicit_signal_candidates(state: dict[str, Any], actor_id: str, policy: dict[str, Any]) -> list[dict[str, Any]]:
    visible_ids = _visible_event_ids(state, actor_id)
    by_id, _ = _event_maps(state)
    groups: dict[str, list[dict[str, Any]]] = {}
    for event_id in visible_ids:
        event = by_id.get(event_id)
        if not isinstance(event, dict):
            continue
        details = event.get('details') if isinstance(event.get('details'), dict) else {}
        for signal in details.get('developmentSignals') or []:
            if not isinstance(signal, dict) or str(signal.get('actorId') or '') != actor_id:
                continue
            kind = str(signal.get('kind') or '')
            subject_key = str(signal.get('targetActorId') or signal.get('subject') or 'baseline_goal').casefold()
            key = f'{kind}:{subject_key}'
            row = deepcopy(signal)
            row['eventId'] = event_id
            row['eventSeq'] = int(event.get('seq') or 0)
            row['round'] = int(event.get('round') or 0)
            row['score'] = _signal_score(signal)
            groups.setdefault(key, []).append(row)
    result: list[dict[str, Any]] = []
    rep = policy['repetition']
    major = policy['majorEvent']
    accepted_major = set(major.get('acceptedSalience') or [])
    for key, rows in groups.items():
        rows.sort(key=lambda row: (int(row.get('eventSeq') or 0), str(row.get('eventId') or '')))
        raw_positive = [row for row in rows if str(row.get('effect') or 'reinforce') == 'reinforce']
        # Multiple canonical records can describe one underlying episode.  When
        # trusted code supplies episodeKey, count that episode only once and keep
        # its strongest/latest evidence instead of manufacturing repetition.
        positive_by_episode: dict[str, dict[str, Any]] = {}
        for row in raw_positive:
            episode_key = str(row.get('episodeKey') or row.get('eventId') or '').strip() or str(row.get('eventId') or '')
            current = positive_by_episode.get(episode_key)
            if current is None or (int(row.get('score') or 0), int(row.get('eventSeq') or 0)) > (int(current.get('score') or 0), int(current.get('eventSeq') or 0)):
                positive_by_episode[episode_key] = row
        positive = sorted(positive_by_episode.values(), key=lambda row: (int(row.get('eventSeq') or 0), str(row.get('eventId') or '')))
        challenge = [row for row in rows if str(row.get('effect') or '') == 'challenge']
        retire = [row for row in rows if str(row.get('effect') or '') == 'retire']
        latest = rows[-1]
        score = sum(int(row.get('score') or 0) for row in positive)
        rounds = {int(row.get('round') or 0) for row in positive if int(row.get('round') or 0) > 0}
        major_rows = [
            row for row in positive
            if str(row.get('salience') or '') in accepted_major
            and (bool(row.get('durableHint')) or not bool(major.get('requiresDurableHint', True)))
        ]
        repeated = (
            len(positive) >= int(rep.get('minEvidenceCount') or 3)
            and len(rounds) >= int(rep.get('minDistinctRounds') or 2)
            and score >= int(rep.get('minEvidenceScore') or 6)
        )
        status = 'forming'
        promoted_by = ''
        if major_rows:
            status = 'consolidated'
            promoted_by = 'major_canonical_event'
        elif repeated:
            status = 'consolidated'
            promoted_by = 'repeated_canonical_evidence'
        if retire and int(retire[-1].get('eventSeq') or 0) > max((int(row.get('eventSeq') or 0) for row in positive), default=0):
            status = 'retired'
        elif challenge and int(challenge[-1].get('eventSeq') or 0) > max((int(row.get('eventSeq') or 0) for row in positive), default=0):
            status = 'challenged' if status == 'consolidated' else 'forming'
        result.append({
            'key': key,
            'kind': str(latest.get('kind') or ''),
            'subject': str(latest.get('subject') or ''),
            'targetActorId': str(latest.get('targetActorId') or ''),
            'status': status,
            'promotedBy': promoted_by,
            'evidenceCount': len(positive),
            'episodeCount': len(positive),
            'evidenceScore': score,
            'distinctRounds': len(rounds),
            'evidenceQuality': {
                'uniqueEpisodeCount': len(positive),
                'explicitTrustedSignal': True,
                'genericFailureInference': False,
            },
            'evidenceEventIds': [str(row.get('eventId') or '') for row in positive][-8:],
            'firstEvidenceSeq': min((int(row.get('eventSeq') or 0) for row in rows), default=0),
            'lastEvidenceSeq': max((int(row.get('eventSeq') or 0) for row in rows), default=0),
            'operation': str(latest.get('operation') or ''),
            'replacementText': str(latest.get('replacementText') or ''),
            'note': str(latest.get('note') or ''),
            'source': 'explicit_canonical_development_signal',
        })
    return result


def _relationship_fact_versions(state: dict[str, Any], actor_id: str) -> list[dict[str, Any]]:
    ensure_temporal_memory(state)
    visible_ids = _visible_event_ids(state, actor_id)
    store = state.get('canonicalFacts') if isinstance(state.get('canonicalFacts'), dict) else {}
    rows = [row for row in (store.get('versions') or []) if isinstance(row, dict)]
    rows += [row for row in (store.get('facts') or {}).values() if isinstance(row, dict)]
    result: list[dict[str, Any]] = []
    for row in rows:
        key = str(row.get('key') or '')
        if not key.startswith('consequence.relationship.'):
            continue
        event_id = str(row.get('validFromEventId') or '')
        if event_id and event_id not in visible_ids:
            continue
        value = row.get('value') if isinstance(row.get('value'), dict) else {}
        actor_ids = [str(v) for v in (value.get('actorIds') or []) if str(v)]
        if actor_id not in actor_ids or len(actor_ids) < 2:
            continue
        perspectives = value.get('perspectives') if isinstance(value.get('perspectives'), dict) else {}
        perspective = perspectives.get(actor_id) if isinstance(perspectives.get(actor_id), dict) else {}
        trust = int(perspective.get('trust') if perspective else value.get('trust') or 0)
        target = actor_ids[1] if actor_ids[0] == actor_id else actor_ids[0]
        result.append({
            'key': key,
            'eventId': event_id,
            'eventSeq': int(row.get('validFromSeq') or 0),
            'targetActorId': target,
            'trust': max(-5, min(5, trust)),
            'source': str(perspective.get('source') or row.get('source') or ''),
            'factSource': str(row.get('source') or ''),
        })
    result.sort(key=lambda row: (int(row.get('eventSeq') or 0), str(row.get('key') or '')))
    return result


def _relationship_adaptations(state: dict[str, Any], actor_id: str, policy: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _relationship_fact_versions(state, actor_id)
    _, by_seq = _event_maps(state)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row.get('targetActorId') or ''), []).append(row)
    cfg = policy['relationshipConsolidation']
    result: list[dict[str, Any]] = []
    for target, history in grouped.items():
        if not target or len(history) < 2:
            continue
        positive: list[dict[str, Any]] = []
        negative: list[dict[str, Any]] = []
        previous_trust = int(history[0].get('trust') or 0)
        for row in history[1:]:
            trust = int(row.get('trust') or 0)
            delta = trust - previous_trust
            previous_trust = trust
            source = str(row.get('source') or '')
            fact_source = str(row.get('factSource') or '')
            if source in {'character_frame', 'unspecified_baseline'}:
                continue
            # Same-call GM consequence proposals may update the world's current
            # relationship state, but they are not trusted psychological
            # evidence for durable loyalty/aversion/ambivalence.
            if fact_source.startswith('gm_same_call_proposal'):
                continue
            event = by_seq.get(int(row.get('eventSeq') or 0), {})
            item = {
                **row,
                'round': int(event.get('round') or 0),
                'delta': delta,
                'score': abs(delta),
            }
            if delta > 0:
                positive.append(item)
            elif delta < 0:
                negative.append(item)
        current_trust = int(history[-1].get('trust') or 0)
        direction_sequence = [1 if int(row.get('delta') or 0) > 0 else -1 for row in positive + negative if int(row.get('delta') or 0) != 0]
        # Restore chronological order before counting directional reversals.
        directional_rows = sorted(positive + negative, key=lambda row: int(row.get('eventSeq') or 0))
        direction_sequence = [1 if int(row.get('delta') or 0) > 0 else -1 for row in directional_rows]
        switches = sum(1 for idx in range(1, len(direction_sequence)) if direction_sequence[idx] != direction_sequence[idx - 1])
        positive_score = sum(max(1, int(row.get('score') or 0)) for row in positive)
        negative_score = sum(max(1, int(row.get('score') or 0)) for row in negative)
        amb_cfg = policy.get('ambivalence') if isinstance(policy.get('ambivalence'), dict) else {}
        amb_rounds = {int(row.get('round') or 0) for row in directional_rows if int(row.get('round') or 0) > 0}
        ambivalence_qualifies = (
            positive_score >= int(amb_cfg.get('minPositiveScore') or 2)
            and negative_score >= int(amb_cfg.get('minNegativeScore') or 2)
            and switches >= int(amb_cfg.get('minDirectionSwitches') or 2)
            and len(amb_rounds) >= int(amb_cfg.get('minDistinctRounds') or 3)
        )
        ambivalence_central = ambivalence_qualifies and abs(current_trust) <= int(amb_cfg.get('neutralTrustAbsMax') or 1)
        if ambivalence_qualifies:
            result.append({
                'key': f'relationship:ambivalence:{target}',
                'kind': 'ambivalence',
                'subject': str((_actors_by_id(state).get(target) or {}).get('name') or target),
                'targetActorId': target,
                'status': 'consolidated' if ambivalence_central else 'challenged',
                'promotedBy': 'oscillating_directional_relationship_history',
                'evidenceCount': len(directional_rows),
                'episodeCount': len(directional_rows),
                'evidenceScore': positive_score + negative_score,
                'distinctRounds': len(amb_rounds),
                'evidenceEventIds': [str(row.get('eventId') or '') for row in directional_rows][-8:],
                'firstEvidenceSeq': min((int(row.get('eventSeq') or 0) for row in directional_rows), default=0),
                'lastEvidenceSeq': max((int(row.get('eventSeq') or 0) for row in directional_rows), default=0),
                'currentTrust': current_trust,
                'directionSwitches': switches,
                'positiveEvidenceScore': positive_score,
                'negativeEvidenceScore': negative_score,
                'evidenceQuality': {
                    'directionSwitches': switches,
                    'positiveScore': positive_score,
                    'negativeScore': negative_score,
                    'genericFailureInference': False,
                },
                'source': 'derived_from_oscillating_directional_relationship_history',
            })
        for kind, evidence, sign in (('loyalty', positive, 1), ('aversion', negative, -1)):
            # When both positive and negative relationship episodes repeatedly
            # alternate and the current state remains near-neutral, represent the
            # durable pattern as ambivalence rather than simultaneously claiming
            # loyalty and aversion.
            if ambivalence_central:
                continue
            score = sum(max(1, int(row.get('score') or 0)) for row in evidence)
            rounds = {int(row.get('round') or 0) for row in evidence if int(row.get('round') or 0) > 0}
            qualifies = (
                len(evidence) >= int(cfg.get('minEvidenceCount') or 2)
                and len(rounds) >= int(cfg.get('minDistinctRounds') or 2)
                and score >= int(cfg.get('minTrustDeltaScore') or 3)
            )
            if not qualifies:
                continue
            if kind == 'loyalty':
                if current_trust >= int(cfg.get('positiveTrustFloor') or 2):
                    status = 'consolidated'
                elif current_trust > int(cfg.get('negativeTrustCeiling') or -2):
                    status = 'challenged'
                else:
                    status = 'retired'
            else:
                if current_trust <= int(cfg.get('negativeTrustCeiling') or -2):
                    status = 'consolidated'
                elif current_trust < int(cfg.get('positiveTrustFloor') or 2):
                    status = 'challenged'
                else:
                    status = 'retired'
            result.append({
                'key': f'relationship:{kind}:{target}',
                'kind': kind,
                'subject': str((_actors_by_id(state).get(target) or {}).get('name') or target),
                'targetActorId': target,
                'status': status,
                'promotedBy': 'repeated_directional_relationship_history',
                'evidenceCount': len(evidence),
                'episodeCount': len(evidence),
                'evidenceScore': score,
                'distinctRounds': len(rounds),
                'directionSwitches': switches,
                'evidenceQuality': {
                    'directionSwitches': switches,
                    'directionalTrustDeltaScore': score,
                    'genericFailureInference': False,
                },
                'evidenceEventIds': [str(row.get('eventId') or '') for row in evidence][-8:],
                'firstEvidenceSeq': min((int(row.get('eventSeq') or 0) for row in evidence), default=0),
                'lastEvidenceSeq': max((int(row.get('eventSeq') or 0) for row in evidence), default=0),
                'currentTrust': current_trust,
                'source': 'derived_from_directional_relationship_history',
            })
    return result


def _goal_state_from_adaptations(adaptations: list[dict[str, Any]]) -> dict[str, Any]:
    goal_rows = [row for row in adaptations if str(row.get('kind') or '') == 'goal_revision' and str(row.get('status') or '') in {'consolidated', 'challenged'}]
    if not goal_rows:
        return {'status': 'active', 'replacementText': '', 'source': 'baseline_unchanged'}
    goal_rows.sort(key=lambda row: int(row.get('lastEvidenceSeq') or 0))
    latest = goal_rows[-1]
    operation = str(latest.get('operation') or '')
    if operation == 'restore_baseline':
        return {'status': 'active', 'replacementText': '', 'source': latest.get('key')}
    if operation == 'replace_baseline':
        return {'status': 'replaced', 'replacementText': str(latest.get('replacementText') or ''), 'source': latest.get('key')}
    if operation == 'abandon_baseline':
        return {'status': 'abandoned', 'replacementText': '', 'source': latest.get('key')}
    return {'status': 'active', 'replacementText': '', 'source': 'baseline_unchanged'}


def rebuild_character_evolution_runtime(state: dict[str, Any]) -> dict[str, Any]:
    ensure_temporal_memory(state)
    policy = ensure_evolution_policy(state)
    latest_seq = int((state.get('canonicalTimeline') or {}).get('nextSeq') or 1) - 1
    actors = _actors_by_id(state)
    actor_rows: dict[str, Any] = {}
    for actor_id, actor in actors.items():
        explicit = _explicit_signal_candidates(state, actor_id, policy) if policy.get('mode') != 'disabled' else []
        relation = _relationship_adaptations(state, actor_id, policy) if policy.get('mode') != 'disabled' else []
        structured = structured_evolution_candidates(state, actor_id, policy.get('evidenceSynthesis')) if policy.get('mode') != 'disabled' else []
        combined: dict[str, dict[str, Any]] = {}
        status_rank = {'consolidated': 4, 'challenged': 3, 'forming': 2, 'retired': 1}
        for row in relation + structured + explicit:
            key = str(row.get('key') or '')
            if not key:
                continue
            current = combined.get(key)
            candidate_rank = (status_rank.get(str(row.get('status') or ''), 0), int(row.get('evidenceScore') or 0), int(row.get('lastEvidenceSeq') or 0))
            current_rank = (status_rank.get(str((current or {}).get('status') or ''), 0), int((current or {}).get('evidenceScore') or 0), int((current or {}).get('lastEvidenceSeq') or 0))
            if current is None or candidate_rank >= current_rank:
                combined[key] = deepcopy(row)
        all_rows = list(combined.values())
        all_rows.sort(key=lambda row: (
            0 if str(row.get('status') or '') == 'consolidated' else 1 if str(row.get('status') or '') == 'challenged' else 2 if str(row.get('status') or '') == 'forming' else 3,
            -int(row.get('lastEvidenceSeq') or 0),
            str(row.get('key') or ''),
        ))
        durable = [row for row in all_rows if str(row.get('status') or '') in {'consolidated', 'challenged'}][:int(policy.get('maxDurableAdaptationsPerActor') or 8)]
        candidates = [row for row in all_rows if str(row.get('status') or '') == 'forming'][:int(policy.get('maxCandidatesPerActor') or 12)]
        retired = [row for row in all_rows if str(row.get('status') or '') == 'retired'][:8]
        actor_rows[actor_id] = {
            'actorId': actor_id,
            'actorName': str(actor.get('name') or actor_id),
            'durableAdaptations': durable,
            'candidates': candidates,
            'retiredAdaptations': retired,
            'baselineGoalState': _goal_state_from_adaptations(all_rows),
            'derivedFromCanonicalSeq': latest_seq,
            'updatedAt': _utc_stamp(),
            'truth': 'durable_but_revisable_projection_from_canonical_evidence',
        }
    runtime = {
        'version': CHARACTER_EVOLUTION_VERSION,
        'policy': deepcopy(policy),
        'actors': actor_rows,
        'derivedFromCanonicalSeq': latest_seq,
        'updatedAt': _utc_stamp(),
        'truth': DEFAULT_EVOLUTION_POLICY['truth'],
    }
    state['characterEvolutionRuntime'] = runtime
    return runtime


def ensure_character_evolution_runtime(state: dict[str, Any]) -> dict[str, Any]:
    ensure_temporal_memory(state)
    policy = ensure_evolution_policy(state)
    latest_seq = int((state.get('canonicalTimeline') or {}).get('nextSeq') or 1) - 1
    runtime = state.get('characterEvolutionRuntime') if isinstance(state.get('characterEvolutionRuntime'), dict) else {}
    if (
        str(runtime.get('version') or '') != CHARACTER_EVOLUTION_VERSION
        or int(runtime.get('derivedFromCanonicalSeq') or -1) != latest_seq
        or not isinstance(runtime.get('actors'), dict)
        or runtime.get('policy') != policy
    ):
        return rebuild_character_evolution_runtime(state)
    return runtime


def character_evolution_projection(state: dict[str, Any], actor_id: str) -> dict[str, Any]:
    runtime = ensure_character_evolution_runtime(state)
    row = (runtime.get('actors') or {}).get(str(actor_id or '')) if isinstance(runtime.get('actors'), dict) else None
    return deepcopy(row) if isinstance(row, dict) else {}


def character_evolution_prompt_frame(state: dict[str, Any], actor_id: str, *, max_items: int = 3) -> str:
    row = character_evolution_projection(state, actor_id)
    if not row:
        return ''
    durable = [item for item in (row.get('durableAdaptations') or []) if isinstance(item, dict)][:max(0, int(max_items))]
    goal_state = row.get('baselineGoalState') if isinstance(row.get('baselineGoalState'), dict) else {}
    lines: list[str] = []
    if durable:
        lines.append('Durable adaptations from repeated/major canonical experience (revisable, not a momentary mood):')
        for item in durable:
            kind = str(item.get('kind') or '')
            status = str(item.get('status') or '')
            subject = str(item.get('subject') or item.get('targetActorId') or '')[:120]
            if kind == 'loyalty':
                text = f'loyalty toward {subject}'
            elif kind == 'aversion':
                text = f'aversion toward {subject}'
            elif kind == 'internalized_debt':
                text = f'internalized debt toward {subject}'
            elif kind == 'value_shift':
                text = f'value shift: {subject}'
            elif kind == 'ambivalence':
                text = f'ambivalent relationship toward {subject}'
            elif kind == 'goal_revision':
                op = str(item.get('operation') or '')
                replacement = str(item.get('replacementText') or '')[:140]
                text = f'goal revision {op}' + (f' → {replacement}' if replacement else '')
            else:
                text = f'{kind}: {subject}'
            lines.append(f'- {text}; status={status}; evidence={int(item.get("evidenceCount") or 0)}')
    if str(goal_state.get('status') or 'active') == 'abandoned':
        lines.append('- Baseline objective was explicitly abandoned by canonical development evidence; do not silently restore it.')
    elif str(goal_state.get('status') or '') == 'replaced':
        lines.append(f"- Baseline objective was explicitly replaced by: {str(goal_state.get('replacementText') or '')[:180]}")
    return '\n'.join(lines)
