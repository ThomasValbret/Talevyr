from __future__ import annotations

from copy import deepcopy
from typing import Any

from branch_demo.temporal_memory import ensure_temporal_memory


DEVELOPMENT_EVIDENCE_VERSION = 'structured_development_evidence_v1'
UNTRUSTED_SYNTHESIS_SOURCE_PREFIXES = ('gm_same_call_proposal',)
HOSTILE_CAUSE_TYPES = {'hostile_actor', 'betrayal', 'malicious_action'}
COST_LEVEL_SCORE = {
    'none': 0,
    'routine': 1,
    'meaningful': 2,
    'high': 3,
    'extreme': 4,
}

DEFAULT_EVIDENCE_SYNTHESIS_POLICY = {
    'enabled': True,
    'injuryByIdentifiedHostileSource': {
        'minCandidateIncidents': 2,
        'minIncidents': 3,
        'minDistinctRounds': 2,
        'minSeverityScore': 5,
    },
    'costlySupport': {
        'minCandidateEpisodes': 1,
        'minEpisodes': 2,
        'minDistinctRounds': 2,
        'minCostScore': 5,
        'acceptedCostLevels': ['meaningful', 'high', 'extreme'],
    },
    'truth': 'structured_canonical_evidence_only_no_generic_failure_inference',
}


def normalize_evidence_synthesis_policy(value: Any) -> dict[str, Any]:
    raw = value if isinstance(value, dict) else {}
    policy = deepcopy(DEFAULT_EVIDENCE_SYNTHESIS_POLICY)
    if 'enabled' in raw:
        policy['enabled'] = bool(raw.get('enabled'))
    for section in ('injuryByIdentifiedHostileSource', 'costlySupport'):
        patch = raw.get(section) if isinstance(raw.get(section), dict) else {}
        policy[section].update(deepcopy(patch))
    injury = policy['injuryByIdentifiedHostileSource']
    injury['minCandidateIncidents'] = max(1, min(5, int(injury.get('minCandidateIncidents') or 2)))
    injury['minIncidents'] = max(injury['minCandidateIncidents'], min(8, int(injury.get('minIncidents') or 3)))
    injury['minDistinctRounds'] = max(1, min(6, int(injury.get('minDistinctRounds') or 2)))
    injury['minSeverityScore'] = max(2, min(24, int(injury.get('minSeverityScore') or 5)))
    support = policy['costlySupport']
    support['minCandidateEpisodes'] = max(1, min(4, int(support.get('minCandidateEpisodes') or 1)))
    support['minEpisodes'] = max(support['minCandidateEpisodes'], min(8, int(support.get('minEpisodes') or 2)))
    support['minDistinctRounds'] = max(1, min(6, int(support.get('minDistinctRounds') or 2)))
    support['minCostScore'] = max(2, min(24, int(support.get('minCostScore') or 5)))
    accepted = [str(v) for v in (support.get('acceptedCostLevels') or []) if str(v) in COST_LEVEL_SCORE and str(v) != 'none']
    support['acceptedCostLevels'] = accepted or ['meaningful', 'high', 'extreme']
    policy['truth'] = DEFAULT_EVIDENCE_SYNTHESIS_POLICY['truth']
    return policy


def _actors_by_id(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    root = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    result: dict[str, dict[str, Any]] = {}
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        for row in root.get(bucket) or []:
            if isinstance(row, dict) and str(row.get('id') or ''):
                result[str(row.get('id'))] = row
    return result


def _visible_event_ids(state: dict[str, Any], actor_id: str) -> set[str]:
    ensure_temporal_memory(state)
    row = ((state.get('actorBeliefRuntime') or {}).get('actors') or {}).get(actor_id)
    if not isinstance(row, dict):
        return set()
    return {str(v) for v in (row.get('eventIds') or []) if str(v)}


def _event_maps(state: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], dict[int, dict[str, Any]]]:
    ensure_temporal_memory(state)
    events = [row for row in ((state.get('canonicalTimeline') or {}).get('events') or []) if isinstance(row, dict)]
    return (
        {str(row.get('id') or ''): row for row in events if str(row.get('id') or '')},
        {int(row.get('seq') or 0): row for row in events if int(row.get('seq') or 0) > 0},
    )


def _fact_rows(state: dict[str, Any], actor_id: str, family: str) -> list[dict[str, Any]]:
    ensure_temporal_memory(state)
    visible = _visible_event_ids(state, actor_id)
    store = state.get('canonicalFacts') if isinstance(state.get('canonicalFacts'), dict) else {}
    rows = [row for row in (store.get('versions') or []) if isinstance(row, dict)]
    rows += [row for row in (store.get('facts') or {}).values() if isinstance(row, dict)]
    prefix = f'consequence.{family}.'
    result: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for row in rows:
        key = str(row.get('key') or '')
        if not key.startswith(prefix):
            continue
        seq = int(row.get('validFromSeq') or 0)
        identity = (key, seq)
        if identity in seen:
            continue
        seen.add(identity)
        event_id = str(row.get('validFromEventId') or '')
        if event_id and event_id not in visible:
            continue
        source = str(row.get('source') or '')
        if any(source.startswith(prefix_) for prefix_ in UNTRUSTED_SYNTHESIS_SOURCE_PREFIXES):
            continue
        value = row.get('value') if isinstance(row.get('value'), dict) else {}
        result.append({
            'key': key,
            'eventId': event_id,
            'eventSeq': seq,
            'source': source,
            'value': deepcopy(value),
        })
    result.sort(key=lambda item: (int(item.get('eventSeq') or 0), str(item.get('key') or '')))
    return result


def _round_for_seq(by_seq: dict[int, dict[str, Any]], seq: int) -> int:
    event = by_seq.get(int(seq or 0)) if isinstance(by_seq, dict) else None
    return int((event or {}).get('round') or 0)


def _injury_source_candidates(state: dict[str, Any], actor_id: str, policy: dict[str, Any]) -> list[dict[str, Any]]:
    actors = _actors_by_id(state)
    _, by_seq = _event_maps(state)
    cfg = policy['injuryByIdentifiedHostileSource']
    incidents_by_source: dict[str, dict[str, dict[str, Any]]] = {}
    for row in _fact_rows(state, actor_id, 'injury'):
        value = row['value']
        if str(value.get('actorId') or '') != actor_id:
            continue
        cause_actor = str(value.get('causedByActorId') or value.get('sourceActorId') or '')
        cause_type = str(value.get('causeType') or '').strip().lower()
        incident_id = str(value.get('incidentId') or value.get('injuryIncidentId') or '').strip()
        if not cause_actor or cause_actor == actor_id or cause_actor not in actors:
            continue
        # Do not infer an aversion from mere causation.  The canonical record
        # must identify the source as hostile/betrayal/malicious, otherwise an
        # accident, ally sparring, or healer complication could be misread.
        if cause_type not in HOSTILE_CAUSE_TYPES or not incident_id:
            continue
        try:
            severity = max(1, min(3, int(value.get('severity') or value.get('harmDelta') or 1)))
        except Exception:
            severity = 1
        incident = {
            'incidentId': incident_id,
            'eventId': str(row.get('eventId') or ''),
            'eventSeq': int(row.get('eventSeq') or 0),
            'round': _round_for_seq(by_seq, int(row.get('eventSeq') or 0)),
            'severity': severity,
            'causeType': cause_type,
        }
        bucket = incidents_by_source.setdefault(cause_actor, {})
        previous = bucket.get(incident_id)
        if previous is None or severity > int(previous.get('severity') or 0) or int(incident['eventSeq']) > int(previous.get('eventSeq') or 0):
            bucket[incident_id] = incident

    result: list[dict[str, Any]] = []
    for cause_actor, incident_map in incidents_by_source.items():
        incidents = sorted(incident_map.values(), key=lambda item: (int(item.get('eventSeq') or 0), str(item.get('incidentId') or '')))
        if len(incidents) < int(cfg.get('minCandidateIncidents') or 2):
            continue
        score = sum(int(item.get('severity') or 1) for item in incidents)
        rounds = {int(item.get('round') or 0) for item in incidents if int(item.get('round') or 0) > 0}
        consolidated = (
            len(incidents) >= int(cfg.get('minIncidents') or 3)
            and len(rounds) >= int(cfg.get('minDistinctRounds') or 2)
            and score >= int(cfg.get('minSeverityScore') or 5)
        )
        target_name = str((actors.get(cause_actor) or {}).get('name') or cause_actor)
        result.append({
            'key': f'aversion:{cause_actor.casefold()}',
            'kind': 'aversion',
            'subject': target_name,
            'targetActorId': cause_actor,
            'status': 'consolidated' if consolidated else 'forming',
            'promotedBy': 'repeated_identified_hostile_injury' if consolidated else '',
            'evidenceCount': len(incidents),
            'episodeCount': len(incidents),
            'evidenceScore': score,
            'distinctRounds': len(rounds),
            'evidenceEventIds': [str(item.get('eventId') or '') for item in incidents][-8:],
            'firstEvidenceSeq': min((int(item.get('eventSeq') or 0) for item in incidents), default=0),
            'lastEvidenceSeq': max((int(item.get('eventSeq') or 0) for item in incidents), default=0),
            'evidenceQuality': {
                'causalSpecificity': 'identified_hostile_actor',
                'uniqueIncidentCount': len(incidents),
                'severityScore': score,
                'genericFailureInference': False,
            },
            'source': 'structured_canonical_injury_evidence',
        })
    return result


def _cost_level(value: dict[str, Any]) -> str:
    direct = str(value.get('costLevel') or '').strip().lower()
    if direct in COST_LEVEL_SCORE:
        return direct
    nested = value.get('cost') if isinstance(value.get('cost'), dict) else {}
    nested_level = str(nested.get('level') or '').strip().lower()
    if nested_level in COST_LEVEL_SCORE:
        return nested_level
    return 'none'


def _costly_support_candidates(state: dict[str, Any], actor_id: str, policy: dict[str, Any]) -> list[dict[str, Any]]:
    actors = _actors_by_id(state)
    _, by_seq = _event_maps(state)
    cfg = policy['costlySupport']
    accepted_levels = set(str(v) for v in (cfg.get('acceptedCostLevels') or []))
    episodes_by_promisor: dict[str, dict[str, dict[str, Any]]] = {}
    for row in _fact_rows(state, actor_id, 'commitment'):
        value = row['value']
        if str(value.get('status') or '') != 'fulfilled':
            continue
        beneficiaries = {str(v) for v in (value.get('beneficiaryActorIds') or []) if str(v)}
        if actor_id not in beneficiaries:
            continue
        promisor = str(value.get('promisorActorId') or '')
        if not promisor or promisor == actor_id or promisor not in actors:
            continue
        level = _cost_level(value)
        if level not in accepted_levels:
            continue
        cost_bearer = str(value.get('costBearerActorId') or '')
        sacrifice = bool(value.get('sacrifice'))
        support_type = str(value.get('supportType') or '').strip().lower()
        # A high-cost label alone is not enough: the canonical record must tie
        # the cost to the helper, or explicitly mark the act as a sacrifice.
        if cost_bearer != promisor and not sacrifice and support_type not in {'sacrifice', 'rescue_at_cost', 'costly_fulfillment'}:
            continue
        episode_id = str(value.get('supportEpisodeId') or value.get('id') or row.get('key') or '').strip()
        if not episode_id:
            continue
        score = COST_LEVEL_SCORE.get(level, 0)
        item = {
            'episodeId': episode_id,
            'eventId': str(row.get('eventId') or ''),
            'eventSeq': int(row.get('eventSeq') or 0),
            'round': _round_for_seq(by_seq, int(row.get('eventSeq') or 0)),
            'costLevel': level,
            'costScore': score,
        }
        bucket = episodes_by_promisor.setdefault(promisor, {})
        previous = bucket.get(episode_id)
        if previous is None or score > int(previous.get('costScore') or 0) or int(item['eventSeq']) > int(previous.get('eventSeq') or 0):
            bucket[episode_id] = item

    result: list[dict[str, Any]] = []
    for promisor, episode_map in episodes_by_promisor.items():
        episodes = sorted(episode_map.values(), key=lambda item: (int(item.get('eventSeq') or 0), str(item.get('episodeId') or '')))
        if len(episodes) < int(cfg.get('minCandidateEpisodes') or 1):
            continue
        score = sum(int(item.get('costScore') or 0) for item in episodes)
        rounds = {int(item.get('round') or 0) for item in episodes if int(item.get('round') or 0) > 0}
        consolidated = (
            len(episodes) >= int(cfg.get('minEpisodes') or 2)
            and len(rounds) >= int(cfg.get('minDistinctRounds') or 2)
            and score >= int(cfg.get('minCostScore') or 5)
        )
        target_name = str((actors.get(promisor) or {}).get('name') or promisor)
        result.append({
            'key': f'internalized_debt:{promisor.casefold()}',
            'kind': 'internalized_debt',
            'subject': target_name,
            'targetActorId': promisor,
            'status': 'consolidated' if consolidated else 'forming',
            'promotedBy': 'repeated_costly_support' if consolidated else '',
            'evidenceCount': len(episodes),
            'episodeCount': len(episodes),
            'evidenceScore': score,
            'distinctRounds': len(rounds),
            'evidenceEventIds': [str(item.get('eventId') or '') for item in episodes][-8:],
            'firstEvidenceSeq': min((int(item.get('eventSeq') or 0) for item in episodes), default=0),
            'lastEvidenceSeq': max((int(item.get('eventSeq') or 0) for item in episodes), default=0),
            'evidenceQuality': {
                'causalSpecificity': 'cost_borne_by_identified_helper',
                'uniqueEpisodeCount': len(episodes),
                'costScore': score,
                'genericHelpInference': False,
            },
            'source': 'structured_canonical_costly_support_evidence',
        })
    return result


def structured_evolution_candidates(state: dict[str, Any], actor_id: str, policy_value: Any) -> list[dict[str, Any]]:
    policy = normalize_evidence_synthesis_policy(policy_value)
    if not policy.get('enabled'):
        return []
    rows = _injury_source_candidates(state, actor_id, policy)
    rows.extend(_costly_support_candidates(state, actor_id, policy))
    rows.sort(key=lambda row: (int(row.get('lastEvidenceSeq') or 0), str(row.get('key') or '')))
    return rows
