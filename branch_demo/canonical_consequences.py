from __future__ import annotations

import json
import re
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from branch_demo.temporal_memory import append_canonical_event, ensure_temporal_memory, actor_known_fact
from branch_demo.character_evolution import normalize_development_signals


CONSEQUENCE_LEDGER_VERSION = 'canonical_consequence_ledger_v1'
SUPPORTED_CONSEQUENCE_FAMILIES = (
    'commitment',
    'possession',
    'injury',
    'clue',
    'relationship',
    'npc_status',
    'location_state',
)


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _slug(value: Any, fallback: str = 'item') -> str:
    text = str(value or '').strip().lower()
    text = re.sub(r'[^a-z0-9]+', '-', text).strip('-')
    return text[:80] or fallback


def _actors(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    actor_root = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    for bucket in ('humans', 'aiPlayers', 'npcs'):
        for row in actor_root.get(bucket) or []:
            if isinstance(row, dict) and str(row.get('id') or ''):
                result[str(row.get('id'))] = row
    return result


def ensure_consequence_ledger(state: dict[str, Any]) -> dict[str, Any]:
    ledger = state.get('canonicalConsequenceLedger') if isinstance(state.get('canonicalConsequenceLedger'), dict) else {}
    records = ledger.get('records') if isinstance(ledger.get('records'), dict) else {}
    by_family = ledger.get('byFamily') if isinstance(ledger.get('byFamily'), dict) else {}
    for family in SUPPORTED_CONSEQUENCE_FAMILIES:
        if not isinstance(by_family.get(family), list):
            by_family[family] = []
    ledger = {
        'version': CONSEQUENCE_LEDGER_VERSION,
        'records': records,
        'byFamily': by_family,
        'updatedAt': str(ledger.get('updatedAt') or _utc_stamp()),
    }
    state['canonicalConsequenceLedger'] = ledger
    return ledger


def _canonical_fact_key(family: str, consequence_id: str) -> str:
    return f'consequence.{family}.{consequence_id}'


def canonical_consequence_key(family: str, consequence_id: str) -> str:
    """The existing canonical identity normalization, shared by typed consumers."""
    return _canonical_fact_key(str(family), _slug(consequence_id, str(family)))


def _relationship_consequence_id(actor_a: str, actor_b: str) -> str:
    return _slug('-'.join(sorted([str(actor_a or ''), str(actor_b or '')])), 'relationship')


def _merge_previous(state: dict[str, Any], key: str, data: dict[str, Any]) -> dict[str, Any]:
    ensure_temporal_memory(state)
    fact = ((state.get('canonicalFacts') or {}).get('facts') or {}).get(key)
    previous = fact.get('value') if isinstance(fact, dict) and isinstance(fact.get('value'), dict) else {}
    merged = deepcopy(previous)
    merged.update(deepcopy(data))
    return merged


def _normalize_family_payload(state: dict[str, Any], family: str, data: dict[str, Any], consequence_id: str) -> dict[str, Any]:
    actors = _actors(state)
    row = deepcopy(data)
    row['id'] = consequence_id
    row['family'] = family
    row['updatedAt'] = _utc_stamp()
    if family == 'commitment':
        row.setdefault('status', 'active')
        row.setdefault('promisorActorId', '')
        row.setdefault('beneficiaryActorIds', [])
        row.setdefault('text', row.get('label') or '')
        cost_level = str(row.get('costLevel') or '').strip().lower()
        row['costLevel'] = cost_level if cost_level in {'none', 'routine', 'meaningful', 'high', 'extreme'} else 'none'
        cost_bearer = str(row.get('costBearerActorId') or '').strip()
        row['costBearerActorId'] = cost_bearer if cost_bearer in actors else ''
        row['sacrifice'] = bool(row.get('sacrifice'))
        row['supportType'] = str(row.get('supportType') or '').strip().lower()[:80]
        row['supportEpisodeId'] = str(row.get('supportEpisodeId') or '').strip()[:120]
    elif family == 'possession':
        row.setdefault('status', 'held')
        row.setdefault('ownerActorId', row.get('holderActorId') or '')
        row.setdefault('holderActorId', row.get('ownerActorId') or '')
        row.setdefault('quantity', 1)
        row.setdefault('itemLabel', row.get('label') or consequence_id)
    elif family == 'injury':
        row.setdefault('status', 'active')
        row.setdefault('actorId', '')
        row.setdefault('severity', 1)
        row.setdefault('label', row.get('description') or 'injury')
        cause_actor = str(row.get('causedByActorId') or row.get('sourceActorId') or '').strip()
        row['causedByActorId'] = cause_actor if cause_actor in actors else ''
        row['sourceActorId'] = row['causedByActorId']
        cause_type = str(row.get('causeType') or '').strip().lower()
        row['causeType'] = cause_type if cause_type in {'hostile_actor', 'betrayal', 'malicious_action', 'accident', 'hazard', 'self', 'unknown'} else 'unknown'
        row['incidentId'] = str(row.get('incidentId') or row.get('injuryIncidentId') or '').strip()[:120]
    elif family == 'clue':
        row.setdefault('status', 'discovered')
        row.setdefault('discoveredByActorIds', [])
        row.setdefault('label', row.get('text') or consequence_id)
        row.setdefault('informationKind', 'unspecified')
    elif family == 'relationship':
        participants = [str(value) for value in (row.get('actorIds') or []) if str(value)]
        if len(participants) < 2:
            for key in ('actorId', 'targetActorId'):
                value = str(row.get(key) or '')
                if value and value not in participants:
                    participants.append(value)
        row['actorIds'] = participants[:2]
        row.setdefault('stance', 'neutral')
        row.setdefault('trust', 0)
        row.setdefault('conflict', '')
        perspectives = row.get('perspectives') if isinstance(row.get('perspectives'), dict) else {}
        normalized_perspectives: dict[str, Any] = {}
        for actor_id, perspective in perspectives.items():
            aid = str(actor_id or '')
            if not aid or aid not in row['actorIds'] or not isinstance(perspective, dict):
                continue
            normalized_perspectives[aid] = {
                'trust': max(-5, min(5, int(perspective.get('trust') or 0))),
                'stance': str(perspective.get('stance') or 'working'),
                'conflict': str(perspective.get('conflict') or ''),
                'relation': str(perspective.get('relation') or ''),
                'pressure': str(perspective.get('pressure') or ''),
                'source': str(perspective.get('source') or ''),
                'lastCommitmentId': str(perspective.get('lastCommitmentId') or ''),
                'lastResponseShape': str(perspective.get('lastResponseShape') or ''),
                'lastOutcome': str(perspective.get('lastOutcome') or ''),
            }
        row['perspectives'] = normalized_perspectives
    elif family == 'npc_status':
        row.setdefault('npcId', row.get('actorId') or '')
        row.setdefault('lifeStatus', 'alive')
        row.setdefault('presence', 'present')
        row.setdefault('attitude', 'neutral')
    elif family == 'location_state':
        row.setdefault('locationId', consequence_id)
        row.setdefault('accessible', True)
        row.setdefault('condition', 'stable')
        row.setdefault('transformations', [])
    for field in ('actorId', 'promisorActorId', 'ownerActorId', 'holderActorId', 'npcId'):
        aid = str(row.get(field) or '')
        if aid and aid in actors:
            row[f'{field}Name'] = str(actors[aid].get('name') or '')
    return row


def _label_for(family: str, row: dict[str, Any]) -> str:
    if family == 'commitment':
        return f"Commitment · {str(row.get('text') or row.get('id') or '')[:100]}"
    if family == 'possession':
        return f"Possession · {row.get('itemLabel') or row.get('id')}"
    if family == 'injury':
        return f"Injury · {row.get('label') or row.get('id')}"
    if family == 'clue':
        return f"Clue · {row.get('label') or row.get('id')}"
    if family == 'relationship':
        return f"Relationship · {' ↔ '.join(str(v) for v in (row.get('actorIds') or []))}"
    if family == 'npc_status':
        return f"NPC status · {row.get('npcId') or row.get('id')}"
    if family == 'location_state':
        return f"Location · {row.get('label') or row.get('locationId') or row.get('id')}"
    return f'{family} · {row.get("id")}'


def _apply_commitment_relationship_implications(
    state: dict[str, Any],
    *,
    commitment: dict[str, Any],
    previous_status: str,
    source: str,
    visibility: str = 'shared',
    visible_actor_ids: list[str] | None = None,
) -> None:
    status = str(commitment.get('status') or 'active')
    if status not in {'fulfilled', 'broken'} or status == str(previous_status or ''):
        return
    promisor = str(commitment.get('promisorActorId') or '')
    beneficiaries = [str(v) for v in (commitment.get('beneficiaryActorIds') or []) if str(v)]
    if not promisor or not beneficiaries:
        return
    cost_level = str(commitment.get('costLevel') or 'none')
    trusted_cost_context = not str(source or '').startswith('gm_same_call')
    # A fulfilled commitment that demonstrably cost the promisor something can
    # move trust faster than a trivial promise.  Do not accept a same-call GM
    # proposal's self-declared cost as evidence for this bonus.
    fulfilled_delta = 2 if trusted_cost_context and cost_level in {'high', 'extreme'} else 1
    delta = fulfilled_delta if status == 'fulfilled' else -2
    stance = 'warm' if status == 'fulfilled' else 'strained'
    actors = _actors(state)
    visible_ids = [str(v) for v in (visible_actor_ids or []) if str(v)]
    shared = str(visibility or 'shared') == 'shared'
    for beneficiary in beneficiaries:
        if beneficiary == promisor or beneficiary not in actors or promisor not in actors:
            continue
        # A beneficiary cannot update trust from a commitment transition they
        # were never allowed to observe.  Preserve the source consequence's
        # epistemic boundary instead of creating a new shared relationship fact.
        if not shared and beneficiary not in visible_ids:
            continue
        pair = sorted([promisor, beneficiary])
        consequence_id = _relationship_consequence_id(promisor, beneficiary)
        key = _canonical_fact_key('relationship', consequence_id)
        previous = _merge_previous(state, key, {})
        perspectives = deepcopy(previous.get('perspectives') or {}) if isinstance(previous.get('perspectives'), dict) else {}
        view = perspectives.get(beneficiary) if isinstance(perspectives.get(beneficiary), dict) else {}
        trust = max(-5, min(5, int(view.get('trust', 0) if perspectives else previous.get('trust') or 0) + delta))
        perspectives[beneficiary] = {
            **deepcopy(view),
            'trust': trust,
            'stance': stance if status == 'fulfilled' or trust > -3 else 'hostile',
            'conflict': str(view.get('conflict') or previous.get('conflict') or ('broken commitment' if status == 'broken' else '')),
            'lastCommitmentId': str(commitment.get('id') or ''),
            'lastCommitmentCostLevel': cost_level,
            'source': f'commitment_{status}',
        }
        perspectives.setdefault(promisor, {
            'trust': 0 if previous.get('perspectives') else int(previous.get('trust') or 0),
            'stance': str(previous.get('stance') or 'working'),
            'conflict': str(previous.get('conflict') or ''),
            'source': 'legacy_or_unspecified',
        })
        apply_canonical_consequence(
            state,
            family='relationship',
            consequence_id=consequence_id,
            actor_id=beneficiary,
            target_actor_ids=[promisor],
            data={
                'actorIds': pair,
                'perspectives': perspectives,
                'trust': trust,
                'stance': str(perspectives[beneficiary].get('stance') or stance),
                'conflict': str(perspectives[beneficiary].get('conflict') or ''),
                'lastCommitmentId': str(commitment.get('id') or ''),
            },
            summary=(
                f"Trust changes after {promisor} fulfills a commitment to {beneficiary}."
                if status == 'fulfilled'
                else f"Trust changes after {promisor} breaks a commitment to {beneficiary}."
            ),
            visibility='shared' if shared else 'actors',
            visible_actor_ids=[] if shared else visible_ids,
            source=f'{source}:commitment_relationship_implication',
        )


def apply_canonical_consequence(
    state: dict[str, Any],
    *,
    family: str,
    data: dict[str, Any],
    consequence_id: str = '',
    summary: str = '',
    actor_id: str = '',
    target_actor_ids: list[str] | None = None,
    visibility: str = 'shared',
    visible_actor_ids: list[str] | None = None,
    source: str = 'structured_consequence',
) -> dict[str, Any]:
    family = str(family or '').strip().lower()
    if family not in SUPPORTED_CONSEQUENCE_FAMILIES:
        raise ValueError(f'unsupported canonical consequence family: {family}')
    raw_id = consequence_id or data.get('id') or data.get('itemId') or data.get('clueId') or data.get('npcId') or data.get('locationId')
    if not raw_id:
        if family == 'relationship':
            raw_id = '-'.join(sorted(str(value) for value in (data.get('actorIds') or []) if str(value)))
        elif family == 'injury':
            raw_id = f"{data.get('actorId') or actor_id}-{data.get('label') or 'injury'}"
        elif family == 'commitment':
            raw_id = f"{data.get('promisorActorId') or actor_id}-{data.get('text') or data.get('label') or 'commitment'}"
    consequence_id = _slug(raw_id or uuid.uuid4().hex[:10], family)
    key = _canonical_fact_key(family, consequence_id)
    raw_data = deepcopy(data) if isinstance(data, dict) else {}
    development_signals = normalize_development_signals(
        state,
        raw_data.pop('developmentSignals', []),
        default_actor_id=str(actor_id or raw_data.get('actorId') or raw_data.get('promisorActorId') or ''),
    )
    merged = _merge_previous(state, key, raw_data)
    normalized = _normalize_family_payload(state, family, merged, consequence_id)
    label = _label_for(family, normalized)
    current_fact = ((state.get('canonicalFacts') or {}).get('facts') or {}).get(key)
    current_value = current_fact.get('value') if isinstance(current_fact, dict) and isinstance(current_fact.get('value'), dict) else None
    previous_status = str((current_value or {}).get('status') or '') if isinstance(current_value, dict) else ''
    if isinstance(current_value, dict):
        comparable_current = deepcopy(current_value)
        comparable_new = deepcopy(normalized)
        comparable_current.pop('updatedAt', None)
        comparable_new.pop('updatedAt', None)
        if (comparable_current == comparable_new and not development_signals
                and str(current_fact.get('visibility') or 'shared') == str(visibility or 'shared')
                and set(current_fact.get('visibleActorIds') or []) == set(visible_actor_ids or [])):
            ledger = ensure_consequence_ledger(state)
            existing = ledger.get('records', {}).get(key) if isinstance(ledger.get('records'), dict) else None
            return {'event': None, 'record': deepcopy(existing or {'key': key, 'family': family, 'consequenceId': consequence_id, 'value': normalized}), 'unchanged': True}
    if family == 'possession':
        from branch_demo.state_changes import project_possession
        project_possession(state, normalized, current_value or {})
    event_summary = str(summary or normalized.get('summary') or label).strip()
    event = append_canonical_event(
        state,
        kind=f'consequence_{family}',
        summary=event_summary,
        actor_id=str(actor_id or normalized.get('actorId') or normalized.get('promisorActorId') or ''),
        target_actor_ids=target_actor_ids or [str(value) for value in (normalized.get('beneficiaryActorIds') or normalized.get('actorIds') or []) if str(value)],
        visibility=visibility,
        visible_actor_ids=visible_actor_ids or [],
        source=source,
        canonicality='canonical_consequence',
        facts=[{
            'key': key,
            'value': normalized,
            'label': label,
            'category': family,
            'visibility': visibility,
            'visibleActorIds': visible_actor_ids or [],
            'source': source,
        }],
        details={
            'family': family,
            'consequenceId': consequence_id,
            'developmentSignals': development_signals,
        },
    )
    ledger = ensure_consequence_ledger(state)
    record = {
        'key': key,
        'family': family,
        'consequenceId': consequence_id,
        'value': deepcopy(normalized),
        'eventId': str(event.get('id') or ''),
        'eventSeq': int(event.get('seq') or 0),
        'visibility': visibility,
        'visibleActorIds': list(visible_actor_ids or []),
        'updatedAt': str(event.get('occurredAt') or _utc_stamp()),
    }
    ledger['records'][key] = record
    family_keys = [str(value) for value in (ledger['byFamily'].get(family) or []) if str(value)]
    if key not in family_keys:
        family_keys.append(key)
    ledger['byFamily'][family] = family_keys[-240:]
    ledger['updatedAt'] = record['updatedAt']
    state['canonicalConsequenceLedger'] = ledger
    if family == 'commitment':
        _apply_commitment_relationship_implications(
            state,
            commitment=normalized,
            previous_status=previous_status,
            source=source,
            visibility=visibility,
            visible_actor_ids=visible_actor_ids or [],
        )
    return {'event': event, 'record': record}



def record_actor_harm_incident(
    state: dict[str, Any],
    actor: dict[str, Any],
    *,
    harm_delta: int,
    source: str,
    caused_by_actor_id: str = '',
    cause_type: str = 'unknown',
    incident_id: str = '',
    visibility: str = 'shared',
    visible_actor_ids: list[str] | None = None,
) -> dict[str, Any] | None:
    """Record one concrete harm episode without guessing a causal actor.

    The aggregate ``<actor>-health`` consequence remains the current health
    snapshot.  This per-incident record exists so later development logic can
    distinguish three separate hostile injuries from three updates to one wound.
    ``caused_by_actor_id`` is accepted only when the caller actually knows it.
    """
    actor_id = str(actor.get('id') or '')
    amount = max(0, int(harm_delta or 0))
    if not actor_id or amount <= 0:
        return None
    cause_actor = str(caused_by_actor_id or '').strip()
    normalized_cause = str(cause_type or 'unknown').strip().lower()
    if normalized_cause not in {'hostile_actor', 'betrayal', 'malicious_action', 'accident', 'hazard', 'self', 'unknown'}:
        normalized_cause = 'unknown'
    stable_incident = str(incident_id or '').strip() or f"{actor_id}-{source}-{uuid.uuid4().hex[:10]}"
    return apply_canonical_consequence(
        state,
        family='injury',
        consequence_id=f'{actor_id}-incident-{_slug(stable_incident, "harm")}',
        actor_id=actor_id,
        target_actor_ids=[cause_actor] if cause_actor else [],
        data={
            'actorId': actor_id,
            'label': f"{actor.get('name') or actor_id} harm incident",
            'status': 'active',
            'severity': min(3, amount),
            'harmDelta': amount,
            'incidentId': stable_incident[:120],
            'causedByActorId': cause_actor,
            'causeType': normalized_cause,
        },
        summary=f"{actor.get('name') or actor_id} takes {amount} harm.",
        visibility=visibility,
        visible_actor_ids=visible_actor_ids or [],
        source=source,
    )

def sync_actor_health_consequence(state: dict[str, Any], actor: dict[str, Any], *, source: str = 'runtime_health_sync') -> dict[str, Any]:
    actor_id = str(actor.get('id') or '')
    return apply_canonical_consequence(
        state,
        family='injury',
        consequence_id=f'{actor_id}-health',
        actor_id=actor_id,
        data={
            'actorId': actor_id,
            'label': f"{actor.get('name') or actor_id} health",
            'status': 'active' if int(actor.get('harm') or 0) > 0 or actor.get('wounds') else 'clear',
            'harm': int(actor.get('harm') or 0),
            'maxHarm': int(actor.get('maxHarm') or 0),
            'conditions': list(actor.get('conditions') or []),
            'wounds': deepcopy(actor.get('wounds') or []),
        },
        summary=f"Health state updated for {actor.get('name') or actor_id}.",
        source=source,
    )


def sync_actor_inventory_snapshot(state: dict[str, Any], actor: dict[str, Any], *, source: str = 'runtime_inventory_sync') -> dict[str, Any]:
    actor_id = str(actor.get('id') or '')
    return apply_canonical_consequence(
        state,
        family='possession',
        consequence_id=f'{actor_id}-inventory',
        actor_id=actor_id,
        data={
            'itemLabel': f"{actor.get('name') or actor_id} inventory",
            'ownerActorId': actor_id,
            'holderActorId': actor_id,
            'status': 'inventory_snapshot',
            'items': list(actor.get('inventory') or []),
            'equipment': deepcopy(actor.get('equipment') or {}),
        },
        summary=f"Inventory state updated for {actor.get('name') or actor_id}.",
        visibility='actors',
        visible_actor_ids=[actor_id] if actor_id else [],
        source=source,
    )


def sync_social_relationship(
    state: dict[str, Any],
    *,
    actor_id: str,
    target_actor_id: str,
    social_resolution: dict[str, Any],
    source: str = 'social_resolution',
) -> dict[str, Any] | None:
    if not actor_id or not target_actor_id or actor_id == target_actor_id:
        return None
    translation = social_resolution.get('narrativeTranslation') if isinstance(social_resolution.get('narrativeTranslation'), dict) else {}
    outcome = str(social_resolution.get('outcome') or social_resolution.get('comparisonOutcome') or '')
    response_shape = str(translation.get('responseShape') or '')
    counter_pressure = str(translation.get('counterPressure') or '')
    stance = 'softened' if response_shape in {'concession', 'strong_concession', 'narrow_concession', 'obedient_step'} else 'hostile' if response_shape in {'defiance_or_alert', 'refusal', 'fearful_break'} else 'guarded'
    trust_delta = 1 if stance == 'softened' else -1 if stance == 'hostile' else 0
    pair = sorted([actor_id, target_actor_id])
    consequence_id = _relationship_consequence_id(actor_id, target_actor_id)
    key = _canonical_fact_key('relationship', consequence_id)
    previous = _merge_previous(state, key, {})
    perspectives = deepcopy(previous.get('perspectives') or {}) if isinstance(previous.get('perspectives'), dict) else {}
    # Social resolution primarily tells us how the *target* reacted to the
    # acting character.  Keep that direction instead of forcing both actors to
    # share one symmetric trust score.
    target_view = perspectives.get(target_actor_id) if isinstance(perspectives.get(target_actor_id), dict) else {}
    target_trust = max(-5, min(5, int(target_view.get('trust', 0) if perspectives else previous.get('trust') or 0) + trust_delta))
    target_conflict = counter_pressure if counter_pressure not in {'', 'none'} else str(target_view.get('conflict') or previous.get('conflict') or '')
    perspectives[target_actor_id] = {
        **deepcopy(target_view),
        'trust': target_trust,
        'stance': stance,
        'conflict': target_conflict,
        'lastResponseShape': response_shape,
        'lastOutcome': outcome,
        'source': source,
    }
    perspectives.setdefault(actor_id, {
        'trust': 0 if previous.get('perspectives') else int(previous.get('trust') or 0),
        'stance': str(previous.get('stance') or 'working'),
        'conflict': str(previous.get('conflict') or ''),
        'source': 'legacy_or_unspecified',
    })
    return apply_canonical_consequence(
        state,
        family='relationship',
        consequence_id=consequence_id,
        actor_id=actor_id,
        target_actor_ids=[target_actor_id],
        data={
            'actorIds': pair,
            'perspectives': perspectives,
            # Legacy scalar remains the latest changed perspective so older
            # consumers continue to function while v283 reads perspectives.
            'stance': stance,
            'trust': target_trust,
            'conflict': target_conflict,
            'lastResponseShape': response_shape,
            'lastOutcome': outcome,
        },
        summary=f"Relationship between {actor_id} and {target_actor_id} shifts to {stance}.",
        source=source,
    )


def consequence_summary(state: dict[str, Any], *, actor_id: str = '', max_items: int = 40) -> dict[str, Any]:
    ensure_consequence_ledger(state)
    ensure_temporal_memory(state)
    records = []
    beliefs = ((state.get('actorBeliefRuntime') or {}).get('actors') or {}).get(actor_id) if actor_id else None
    known_keys = set((beliefs.get('facts') or {}).keys()) if isinstance(beliefs, dict) else set()
    for key, record in (state['canonicalConsequenceLedger'].get('records') or {}).items():
        if not isinstance(record, dict):
            continue
        if actor_id and key not in known_keys:
            continue
        if actor_id:
            known = actor_known_fact(state, key, actor_id)
            if not known or not isinstance(known.get('value'), dict):
                continue
            event = next((e for e in state['canonicalTimeline'].get('events', [])
                          if e.get('id') == known.get('sourceEventId')), {})
            records.append({'key': key, 'family': str(known.get('category') or key.split('.')[1]),
                            'consequenceId': str(known['value'].get('id') or key.split('.', 2)[-1]),
                            'value': deepcopy(known['value']), 'eventId': str(known.get('sourceEventId') or ''),
                            'eventSeq': int(known.get('learnedAtSeq') or 0),
                            'updatedAt': str(known.get('learnedAt') or ''),
                            'visibility': str(event.get('visibility') or 'actors'),
                            'visibleActorIds': list(event.get('visibleActorIds') or [actor_id]) if event.get('visibility') != 'shared' else [],
                            'knowledgeStatus': str(known.get('status') or 'believed_current'),
                            'label': str(known.get('label') or '')})
        else:
            records.append(deepcopy(record))
    records.sort(key=lambda row: (int(row.get('eventSeq') or 0), str(row.get('key') or '')), reverse=True)
    counts: dict[str, int] = {}
    for row in records:
        family = str(row.get('family') or 'unknown')
        counts[family] = counts.get(family, 0) + 1
    return {
        'version': CONSEQUENCE_LEDGER_VERSION,
        'actorId': actor_id,
        'counts': counts,
        'records': records[:max(1, int(max_items))],
    }


_GM_PROPOSAL_PATTERN = re.compile(r"<canonical_consequences>\s*(\[.*?\])\s*</canonical_consequences>", re.IGNORECASE | re.DOTALL)


def consequence_proposal_instruction(max_items: int = 1) -> str:
    """Executable clue example; evidence is provenance, not semantic truth."""
    example=[{'family':'clue','consequenceId':'observed-seal',
              'summary':'Un sceau bleu est observé sur le document.',
              'evidence':'Le document porte un sceau bleu.',
              'visibility':'shared',
              'data':{'label':'Sceau bleu sur le document','text':'Le document porte un sceau bleu.',
                      'informationKind':'observation'}}]
    return (f'Optional ≤{max(0,int(max_items))} grounded consequence proposal(s). Never fabricate a missing label, audience or grounding evidence. '
            'A genuinely new, narratively established element may receive a new stable consequenceId; reuse its identity for updates. '
            'Supported families: commitment, possession, injury, clue, relationship, npc_status, location_state. '
            'For family clue, data.label is required; data.text carries useful content. '
            'Material repairs use location_state with stable identity, condition, accessibility and transformations; never infer a completed repair from a mere attempt. Partial resolution cannot restore full function. '
            'Commitments retain promisorActorId, beneficiaryActorIds, text, limits, conditions and an explicit fulfillmentCondition or breachCondition. '
            'Use offered until authorized parties explicitly accept; active requires acceptedByActorIds and exact acceptanceEvidenceByActorId. Never accept or promise for another human. '
            'Fulfilled/broken requires a later relevant canonical evidenceEventIds, not just prose; acceptance is not completion. '
            'Other minimum data: commitment{promisorActorId,text}, possession{itemLabel,holderActorId}, injury{actorId}, '
            'relationship{actorIds:[two existing IDs]}, npc_status{npcId}, location_state{locationId}. '
            'An information clue cannot grant movement, possession, statistics, harm, progress or rewards. '
            'data.informationKind may be observation, testimony, hypothesis or document. '
            'A canonical clue records the observation, statement, hypothesis or document, not universal truth of its content. '
            'For attributed testimony, data.attributedToActorId must refer to an existing actor. '
            'Evidence must quote the published account exactly; a quote is provenance, never proof of world truth. '
            'Private/scoped proposals require explicit authorized commitment, not same-call auto-commit. '
            'The shared default follows the existing table policy; never change an explicit private scope to shared. '
            'Executable example only when this observation actually occurred (do not copy this sample into an unrelated scene): '
            '<canonical_consequences>'+json.dumps(example,ensure_ascii=False,separators=(',',':'))+'</canonical_consequences>.')


def split_gm_consequence_proposals(text: str, *, max_items: int = 1) -> tuple[str, list[dict[str, Any]]]:
    """Strip an optional same-call proposal block from public GM prose.

    These rows are proposals only.  They are never made canonical by this
    parser; the deterministic kernel or an operator must still commit them.
    """
    raw = str(text or '')
    match = _GM_PROPOSAL_PATTERN.search(raw)
    if match is None:
        return raw.strip(), []
    # Always remove the auxiliary block from public prose, even when the
    # active policy accepts zero proposals.  This prevents structured helper
    # metadata from leaking into the table or confusing the generic role
    # normalizer.
    public_text = (raw[:match.start()] + raw[match.end():]).strip()
    if max_items <= 0:
        return public_text, []
    try:
        payload = json.loads(match.group(1))
    except Exception:
        return public_text or raw.strip(), []
    if not isinstance(payload, list):
        return public_text or raw.strip(), []
    proposals: list[dict[str, Any]] = []
    for row in payload[:max(0, int(max_items))]:
        if not isinstance(row, dict):
            continue
        family = str(row.get('family') or '').strip().lower()
        data = row.get('data') if isinstance(row.get('data'), dict) else {}
        if family not in SUPPORTED_CONSEQUENCE_FAMILIES or not data:
            continue
        proposals.append({
            'family': family,
            'consequenceId': str(row.get('consequenceId') or '')[:160],
            'summary': str(row.get('summary') or '')[:600],
            'evidence': str(row.get('evidence') or '')[:240],
            'actorId': str(row.get('actorId') or '')[:160],
            'targetActorIds': [str(v)[:160] for v in (row.get('targetActorIds') or []) if str(v)][:8],
            'visibility': str(row.get('visibility') or 'shared')[:40],
            'visibleActorIds': [str(v)[:160] for v in (row.get('visibleActorIds') or []) if str(v)][:12],
            'data': deepcopy(data),
        })
    return public_text, proposals


def queue_gm_consequence_proposals(state: dict[str, Any], proposals: list[dict[str, Any]], *, source: str = 'gm_same_call') -> list[dict[str, Any]]:
    """Persist bounded untrusted GM proposals without making them canonical."""
    if not proposals:
        return []
    actors = _actors(state)
    runtime = state.get('canonicalConsequenceProposals') if isinstance(state.get('canonicalConsequenceProposals'), dict) else {}
    rows = runtime.get('rows') if isinstance(runtime.get('rows'), list) else []
    accepted: list[dict[str, Any]] = []
    for proposal in proposals[:5]:
        visible_ids = [aid for aid in (proposal.get('visibleActorIds') or []) if str(aid) in actors]
        actor_id = str(proposal.get('actorId') or '')
        if actor_id and actor_id not in actors and proposal.get('family')!='clue':
            actor_id = ''
        target_ids = [aid for aid in (proposal.get('targetActorIds') or []) if str(aid) in actors]
        if proposal.get('family')=='clue':
            visible_ids=[str(aid) for aid in (proposal.get('visibleActorIds') or [])]
            target_ids=[str(aid) for aid in (proposal.get('targetActorIds') or [])]
        row = {
            'id': f'proposal-{uuid.uuid4().hex[:12]}',
            'status': 'pending',
            'family': str(proposal.get('family') or ''),
            'consequenceId': str(proposal.get('consequenceId') or ''),
            'summary': str(proposal.get('summary') or ''),
            'evidence': str(proposal.get('evidence') or '')[:240],
            'actorId': actor_id,
            'targetActorIds': target_ids,
            'visibility': str(proposal.get('visibility') or 'shared'),
            'visibleActorIds': visible_ids,
            'data': deepcopy(proposal.get('data') or {}),
            'source': source,
            'createdAt': _utc_stamp(),
            'truth': 'untrusted_model_proposal_not_canonical',
        }
        rows.append(row)
        accepted.append(deepcopy(row))
    runtime['version'] = 'canonical_consequence_proposals_v1'
    runtime['rows'] = rows[-40:]
    runtime['updatedAt'] = _utc_stamp()
    state['canonicalConsequenceProposals'] = runtime
    return accepted


def _normalized_evidence_text(value: Any) -> str:
    return ' '.join(str(value or '').casefold().split())


def _grounded_proposal_shape_valid(state: dict[str, Any], proposal: dict[str, Any]) -> tuple[bool, str]:
    """Conservative structural gate for same-call auto-commit.

    This does not decide semantic truth. It only ensures the proposal names a
    supported family and references the minimum identifiers required to turn an
    already-grounded public consequence into canonical structured state.
    """
    actors = _actors(state)
    family = str(proposal.get('family') or '')
    data = proposal.get('data') if isinstance(proposal.get('data'), dict) else {}
    if family not in SUPPORTED_CONSEQUENCE_FAMILIES or not data:
        return False, 'unsupported_or_empty'
    if not str(proposal.get('consequenceId') or '').strip():
        return False, 'missing_stable_consequence_id'
    if family == 'commitment':
        # A transition references its accepted canonical terms by stable ID.
        # Do not force a provider to repeat (and risk rewriting) those terms.
        previous = (((state.get('canonicalFacts') or {}).get('facts') or {}).get(canonical_consequence_key('commitment',proposal['consequenceId'])) or {}).get('value')
        effective = {**previous, **data} if isinstance(previous,dict) else data
        aid = str(effective.get('promisorActorId') or proposal.get('actorId') or '')
        return bool(aid in actors and str(effective.get('text') or '').strip()), 'invalid_commitment_shape'
    if family == 'possession':
        holder = str(data.get('holderActorId') or data.get('ownerActorId') or '')
        return bool(str(data.get('itemLabel') or '').strip() and holder in actors), 'invalid_possession_shape'
    if family == 'injury':
        aid = str(data.get('actorId') or proposal.get('actorId') or '')
        return aid in actors, 'invalid_injury_shape'
    if family == 'clue':
        if not isinstance(data.get('label'),str) or not data['label'].strip():return False, 'invalid_clue_shape'
        if 'text' in data and not isinstance(data['text'],str):return False, 'invalid_clue_content'
        if not isinstance(data.get('informationKind','unspecified'),str) or data.get('informationKind', 'unspecified') not in {'unspecified','observation','testimony','hypothesis','document'}:return False, 'invalid_clue_information_kind'
        if data.get('attributedToActorId') and str(data['attributedToActorId']) not in actors:return False, 'invalid_clue_source_actor'
        if 'discoveredByActorIds' in data and not isinstance(data['discoveredByActorIds'],list):return False, 'invalid_clue_actor_reference'
        refs=[proposal.get('actorId')]+list(proposal.get('targetActorIds') or [])+list(proposal.get('visibleActorIds') or [])+list(data.get('discoveredByActorIds') or [])
        if any(str(aid) not in actors for aid in refs if aid):return False, 'invalid_clue_actor_reference'
        return True, 'invalid_clue_shape'
    if family == 'relationship':
        ids = [str(v) for v in (data.get('actorIds') or []) if str(v)]
        return len(ids) == 2 and all(v in actors for v in ids) and ids[0] != ids[1], 'invalid_relationship_shape'
    if family == 'npc_status':
        npc_id = str(data.get('npcId') or proposal.get('actorId') or '')
        npc_ids = {str(row.get('id') or '') for row in ((state.get('actors') or {}).get('npcs') or []) if isinstance(row, dict)}
        return npc_id in npc_ids, 'invalid_npc_status_shape'
    if family == 'location_state':
        return bool(str(data.get('locationId') or '').strip()), 'invalid_location_shape'
    return False, 'unsupported_shape'


# A deliberately small condition contract, shared by durable world consumers.
_REQUIREMENT_FIELDS = {'location_state': {'condition', 'accessible'}, 'commitment': {'status'}}


def canonical_requirement_valid(requirement: Any) -> bool:
    """Pure bounded shape validation for an explicitly authored condition."""
    if not isinstance(requirement, dict) or set(requirement) - {'family','consequenceId','field','equals','knownByActorId'}:
        return False
    family = requirement.get('family')
    field = requirement.get('field')
    if not isinstance(family,str) or not isinstance(field,str) or family not in _REQUIREMENT_FIELDS or field not in _REQUIREMENT_FIELDS[family]:
        return False
    cid = requirement.get('consequenceId')
    if not isinstance(cid, str) or not cid.strip() or len(cid)>160 or 'equals' not in requirement:
        return False
    expected = requirement['equals']
    if type(expected) not in (str, bool, int, float, type(None)):
        return False
    if isinstance(expected, float):
        import math
        if not math.isfinite(expected): return False
    if field == 'accessible' and type(expected) is not bool:
        return False
    if field in {'status','condition'} and (not isinstance(expected,str) or not expected):
        return False
    return requirement.get('knownByActorId') is None or isinstance(requirement.get('knownByActorId'), str)


def canonical_requirement_met(state: dict[str, Any], requirement: Any, *, actor_id: str = '') -> bool:
    """Read a typed canonical condition, optionally from a known actor version.

    `knownByActorId` is an existing actor ID or '$actor' for the caller. Its
    absence deliberately requests objective world state. No read bootstraps a
    timeline and no expression, property path or arbitrary comparison executes.
    """
    if not canonical_requirement_valid(requirement):
        return False
    family, field, cid, expected = (requirement[k]for k in ('family','field','consequenceId','equals'))
    key = canonical_consequence_key(family, cid)
    known_actor = requirement.get('knownByActorId')
    if known_actor == '$actor': known_actor = actor_id
    if requirement.get('knownByActorId') and (not known_actor or known_actor not in _actors(state)):
        return False
    if known_actor:
        record = ((((state.get('actorBeliefRuntime') or {}).get('actors') or {}).get(known_actor) or {}).get('facts') or {}).get(key) or {}
    else:
        record = (((state.get('canonicalFacts') or {}).get('facts') or {}).get(key) or {})
    value = record.get('value') if isinstance(record,dict) else None
    return isinstance(value,dict) and field in value and type(value[field]) is type(expected) and value[field] == expected


def _proposal_authority_guard(state: dict[str, Any], proposal: dict[str, Any], *, action_text: str,
                              public_text: str, acting_actor_id: str, resolved_outcome: str,
                              resolution_event_ids: list[str]) -> tuple[bool, str]:
    """Bounded same-call material/promise gates; explicit operator API is separate."""
    family = proposal.get('family')
    if family not in {'location_state','commitment'}:
        return True, ''
    actors = _actors(state)
    if acting_actor_id not in actors:
        return False, 'missing_execution_actor'
    data = proposal.get('data') or {}
    predecessor = (((state.get('canonicalFacts') or {}).get('facts') or {}).get(canonical_consequence_key(family,proposal.get('consequenceId'))) or {})
    if predecessor and predecessor.get('visibility','shared') != 'shared':
        # Merging a private predecessor into a shared same-call row would also
        # publish terms/details omitted from the new proposal. Keep the
        # explicit authorized private update/sharing paths instead.
        return False, 'private_consequence_requires_explicit_commit'
    outcome = str(resolved_outcome or '').casefold().strip()
    success = outcome in {'accepted','success','critical success','strong success','critical_success','strong_success'}
    partial = outcome in {'partial','partial success','partial_success','mixed'}
    if family == 'location_state':
        if proposal.get('actorId') and proposal.get('actorId') != acting_actor_id:
            return False, 'material_actor_mismatch'
        if data.get('actorId') and data.get('actorId') != acting_actor_id:
            return False, 'material_actor_mismatch'
        scene = state.get('scene') or {}
        for reference in (scene.get('preparedObjective') or {}).get('references') or []:
            if reference.get('consequenceId') == proposal.get('consequenceId') and reference.get('family') == family:
                if data.get('locationId') != reference.get('locationId'):
                    return False, 'prepared_material_reference_mismatch'
        locations = {str(scene.get(k) or '') for k in ['locationId','location']}
        for runtime_key in ['worldMemory','worldContinuityRuntime']:
            runtime = state.get(runtime_key) or {}
            for key,row in (runtime.get('locations') or {}).items():
                locations.add(str(key))
                if isinstance(row,dict):
                    locations.update(str(row.get(k) or '')for k in ['id','locationId','locationName','name'])
        for row in (state.get('campaignFrame') or {}).get('locations') or []:
            if isinstance(row,dict):locations.update(str(row.get(k) or '')for k in ['id','name','label'])
        if _slug(data.get('locationId'),'') not in {_slug(v,'')for v in locations if v}:
            return False, 'material_location_not_established'
        from branch_demo.opening_presence import local_effect_allowed
        present, presence_reason = local_effect_allowed(state, acting_actor_id, data.get('locationId'))
        if not present:
            return False, presence_reason
        if not success and not partial:
            return False, 'material_change_without_resolved_authority'
        condition = str(data.get('condition') or '').casefold().strip()
        if not condition:
            return False, 'material_condition_missing'
        if partial and (data.get('accessible') is True or condition in {'repaired','restored','functional','operational','stable','intact','ready'}):
            return False, 'partial_resolution_cannot_restore_full_function'
        if partial and not (condition.startswith('partial') or condition in {'damaged','blocked','unusable','incomplete','unstable','degraded'}):
            return False, 'partial_resolution_requires_incomplete_condition'
        if 'accessible' in data and type(data['accessible']) is not bool:
            return False, 'invalid_location_accessibility'
        if 'condition' in data and (not isinstance(data['condition'],str) or not data['condition'].strip()):
            return False, 'invalid_location_condition'
        if 'transformations' in data and (not isinstance(data['transformations'],list) or any(not isinstance(t,str) for t in data['transformations'])):
            return False, 'invalid_location_transformations'
        return True, ''
    cid = str(proposal.get('consequenceId') or '')
    previous = ((((state.get('canonicalFacts') or {}).get('facts') or {}).get(canonical_consequence_key('commitment',cid))) or {})
    old = previous.get('value') if isinstance(previous.get('value'),dict) else {}
    merged = {**old, **data}
    promisor = str(merged.get('promisorActorId') or proposal.get('actorId') or '')
    beneficiaries = merged.get('beneficiaryActorIds')
    if not isinstance(beneficiaries,list) or not beneficiaries or any(not isinstance(a,str) or a not in actors or a==promisor for a in beneficiaries):
        return False, 'invalid_commitment_parties'
    if promisor not in actors:
        return False, 'invalid_commitment_promisor'
    if not isinstance(merged.get('text'),str) or not merged['text'].strip():
        return False, 'invalid_commitment_terms'
    status = str(merged.get('status') or '')
    if status not in {'offered','active','fulfilled','broken'}:
        return False, 'invalid_commitment_status'
    old_status = str(old.get('status') or '')
    if old_status in {'fulfilled','broken'} and status != old_status:
        return False, 'terminal_commitment_requires_explicit_review'
    # The model cannot alter the deal while announcing that it was accepted or
    # completed. A changed deal needs a distinct explicit offer/identity.
    for field in ['promisorActorId','beneficiaryActorIds','text','limits','conditions','fulfillmentCondition','breachCondition','offerText']:
        if old and field in data and data[field] != old.get(field):
            return False, 'commitment_terms_changed'
    for field in ['limits','conditions']:
        if field in merged and (not isinstance(merged[field],list) or any(not isinstance(x,str)for x in merged[field])):
            return False, 'invalid_commitment_limits'
    if old_status in {'active','fulfilled','broken'}:
        for field in ['acceptedByActorIds','acceptanceEvidenceByActorId']:
            if field in data and data[field] != old.get(field):
                return False, 'commitment_acceptance_changed'
    if old_status in {'fulfilled','broken'}:
        # A repeated identical assertion is harmless; changing a concluded deal
        # requires explicit review, not a second consequence or trust award.
        if any(data[k] != old.get(k) for k in data if k != 'acceptedAtSeq'):
            return False, 'terminal_commitment_requires_explicit_review'
        return True, ''
    humans = {aid for aid,row in actors.items() if row.get('type')=='human' or row.get('actorKind')=='human' or aid in {str(a.get('id')) for a in ((state.get('actors')or{}).get('humans')or[])}}
    if promisor in humans and promisor != acting_actor_id and (not old or status != old_status):
        return False, 'cannot_commit_another_human'
    if status == 'offered':
        if old_status and old_status != 'offered':
            return False, 'accepted_commitment_cannot_become_offer'
        return True, ''
    if status == 'active':
        if old_status=='active': return True, ''
        accepted = merged.get('acceptedByActorIds')
        if not isinstance(accepted,list) or any(not isinstance(a,str)for a in accepted) or set(accepted) != {promisor,*beneficiaries}:
            return False, 'commitment_acceptance_missing'
        if any(aid in humans and aid != acting_actor_id for aid in accepted):
            return False, 'cannot_accept_for_another_human'
        evidence = merged.get('acceptanceEvidenceByActorId')
        if not isinstance(evidence,dict): return False, 'commitment_acceptance_missing'
        for aid in accepted:
            quote = _normalized_evidence_text(evidence.get(aid))
            haystack = _normalized_evidence_text(action_text if aid in humans else public_text)
            if len(quote)<8 or quote not in haystack:
                return False, 'commitment_acceptance_not_grounded'
            if aid in humans:
                from branch_demo.table_intents import normalized, without_question_clauses
                # A voluntary offer may be accepted in its explicit personal
                # scope; no magic acceptance formula and no group delegation.
                if quote not in _normalized_evidence_text(without_question_clauses(action_text)):
                    return False, 'commitment_requires_explicit_personal_offer'
                positive = normalized(without_question_clauses(str(evidence.get(aid) or '')))
                if not re.search(r"\b(?:je (?:m engage|promets|accepte|propose|peux aider|veux bien)|j offre|i (?:promise|accept|agree|commit|offer|can help))\b",positive):
                    return False, 'commitment_requires_explicit_personal_offer'
                if re.search(r"\b(?:ne|n)\b.{0,40}\b(?:pas|jamais|aucun)\b|\b(?:not|never|cannot|nothing|rien|personne|nous|we|our group)\b",positive):
                    return False, 'commitment_requires_explicit_personal_offer'
            else:
                # Technical table delivery is not a fictional communication
                # channel. An explicitly remote NPC cannot accept locally.
                actor_location = str(actors[acting_actor_id].get('currentLocation') or '')
                npc_location = str(actors[aid].get('currentLocation') or '')
                if actor_location and npc_location and _slug(actor_location) != _slug(npc_location):
                    return False, 'commitment_npc_not_locally_available'
                from branch_demo.table_intents import normalized, without_question_clauses
                npc_quote = normalized(without_question_clauses(str(evidence.get(aid) or '')))
                if (_normalized_evidence_text(actors[aid].get('name')) not in quote
                        or not re.search(r'\b(?:accepte|acquiesce|accord|accepts?|agrees?|consents?)\b',npc_quote)
                        or re.search(r'\b(?:ne|n)\b.{0,40}\b(?:pas|jamais)\b|\b(?:not|never|refuse|refuses)\b',npc_quote)):
                    return False, 'commitment_npc_acceptance_not_attributed'
        return True, ''
    if old_status!='active':
        return False, 'commitment_was_not_accepted'
    condition = merged.get('fulfillmentCondition' if status=='fulfilled' else 'breachCondition')
    if not isinstance(condition,dict) or not canonical_requirement_met(state,condition,actor_id=acting_actor_id):
        return False, 'commitment_condition_not_established'
    supplied = data.get('evidenceEventIds')
    if not isinstance(supplied,list):return False, 'commitment_event_evidence_missing'
    authorized = set(str(e)for e in resolution_event_ids)
    condition_key = canonical_consequence_key(condition['family'],condition['consequenceId'])
    facts = state.get('canonicalFacts') or {}
    versions = list((facts.get('facts')or{}).values())+list(facts.get('versions')or[])
    accepted_seq = int(old.get('acceptedAtSeq') or previous.get('validFromSeq') or 0)
    for event in (state.get('canonicalTimeline')or{}).get('events')or[]:
        if event.get('id')not in authorized or event.get('id')not in supplied or int(event.get('seq')or 0)<=accepted_seq:
            continue
        if event.get('visibility','shared')!='shared':
            continue  # same-call shared outcome cannot publish a private basis
        if condition_key not in event.get('factKeys',[]):continue
        version=next((v for v in versions if v.get('key')==condition_key and v.get('validFromEventId')==event['id']),None)
        val=(version or{}).get('value')or{}
        if isinstance(val,dict) and condition['field']in val and type(val[condition['field']])is type(condition['equals']) and val[condition['field']]==condition['equals']:
            return True, ''
    return False, 'commitment_event_evidence_not_relevant'


def process_gm_consequence_proposals(
    state: dict[str, Any],
    proposals: list[dict[str, Any]],
    *,
    public_text: str,
    action_text: str = '',
    auto_commit_grounded_shared: bool = False,
    source: str = 'gm_same_call_proposal',
    acting_actor_id: str = '',
    resolved_outcome: str = '',
    resolution_event_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Queue proposals and optionally commit only exact-grounded shared rows.

    The model must copy a short evidence phrase that occurs in the public GM
    prose or current player action. Actor-private rows never auto-commit here.
    """
    queued = queue_gm_consequence_proposals(state, proposals, source=source)
    if not queued:
        return {'queued': [], 'committed': []}
    runtime = state.get('canonicalConsequenceProposals') if isinstance(state.get('canonicalConsequenceProposals'), dict) else {}
    rows = runtime.get('rows') if isinstance(runtime.get('rows'), list) else []
    row_by_id = {str(row.get('id') or ''): row for row in rows if isinstance(row, dict)}
    public_haystack = _normalized_evidence_text(public_text)
    action_haystack = _normalized_evidence_text(action_text)
    committed: list[dict[str, Any]] = []
    for snapshot in queued:
        live = row_by_id.get(str(snapshot.get('id') or ''))
        if not isinstance(live, dict):
            continue
        evidence = _normalized_evidence_text(live.get('evidence'))
        valid_shape, shape_reason = _grounded_proposal_shape_valid(state, live)
        family = str(live.get('family') or '')
        # A player's attempted physical action is not evidence that the world
        # changed.  Only commitments may ground directly in the player's own
        # accepted utterance; all other semantic world changes require public
        # GM prose (or a deterministic runtime hook elsewhere).
        grounded = bool(
            len(evidence) >= 8
            and (evidence in public_haystack or (family == 'commitment' and evidence in action_haystack))
        )
        shared = str(live.get('visibility') or 'shared') == 'shared'
        if not auto_commit_grounded_shared:
            live['reviewReason'] = 'policy_queue_only'
            continue
        if str(live.get('visibility') or 'shared') not in {'shared','actors'}:
            live['reviewReason']='invalid_consequence_visibility'
            continue
        if not shared:
            live['reviewReason'] = 'private_or_scoped_requires_explicit_commit'
            continue
        if not grounded:
            live['reviewReason'] = 'missing_exact_grounding_evidence'
            continue
        if not valid_shape:
            live['reviewReason'] = shape_reason
            continue
        if family=='clue' and (live.get('data') or {}).get('attributedToActorId'):
            source_actor=_actors(state).get(str(live['data']['attributedToActorId'])) or {}
            source_name=_normalized_evidence_text(source_actor.get('name'))
            if not source_name or source_name not in public_haystack:
                live['reviewReason']='source_attribution_not_in_published_account'
                continue
        allowed, authority_reason = _proposal_authority_guard(
            state, live, action_text=action_text, public_text=public_text,
            acting_actor_id=acting_actor_id, resolved_outcome=resolved_outcome,
            resolution_event_ids=resolution_event_ids or [],
        )
        if not allowed:
            live['reviewReason'] = authority_reason
            continue
        grounded_data = deepcopy(live.get('data') or {})
        if family == 'location_state' and 'accessible' not in grounded_data:
            previous_location = (((state.get('canonicalFacts') or {}).get('facts') or {}).get(canonical_consequence_key('location_state',live.get('consequenceId'))) or {}).get('value') or {}
            grounded_data['accessible'] = previous_location.get('accessible',False)
        if family == 'commitment':
            grounded_data.pop('acceptedAtSeq',None)  # server-owned, never model chosen
            grounded_data.pop('offerText',None)
            previous_commitment = (((state.get('canonicalFacts') or {}).get('facts') or {}).get(canonical_consequence_key('commitment',live.get('consequenceId'))) or {}).get('value') or {}
            promisor = str(grounded_data.get('promisorActorId') or previous_commitment.get('promisorActorId') or '')
            human_ids = {str(a.get('id')) for a in ((state.get('actors') or {}).get('humans') or [])}
            if not previous_commitment and promisor in human_ids:
                # Retain the complete actual contribution, including explicit
                # limits omitted by a model's short quote or summary.
                grounded_data['offerText'] = str(action_text or '')
        if family == 'commitment' and grounded_data.get('status') == 'active':
            prior = (((state.get('canonicalFacts') or {}).get('facts') or {}).get(canonical_consequence_key('commitment',live.get('consequenceId'))) or {}).get('value') or {}
            if prior.get('status') != 'active':
                grounded_data['acceptedAtSeq'] = int((state.get('canonicalTimeline') or {}).get('nextSeq') or 1)
        # Same-call GM metadata may establish grounded world consequences, but it
        # may never auto-promote a psychological adaptation.  Durable development
        # signals require deterministic/operator canonical authority.
        grounded_data.pop('developmentSignals', None)
        applied = apply_canonical_consequence(
            state,
            family=str(live.get('family') or ''),
            consequence_id=str(live.get('consequenceId') or ''),
            summary=str(live.get('summary') or ''),
            actor_id=acting_actor_id if family == 'location_state' else str(live.get('actorId') or ''),
            target_actor_ids=[str(v) for v in (live.get('targetActorIds') or []) if str(v)],
            visibility='shared',
            visible_actor_ids=[],
            data=grounded_data,
            source='gm_same_call_grounded',
        )
        live['status'] = 'committed'
        live['truth'] = 'grounded_shared_model_proposal_committed_by_kernel'
        live['reviewReason'] = 'exact_evidence_match'
        live['committedAt'] = _utc_stamp()
        live['committedEventId'] = str(((applied.get('event') or {}).get('id') or ''))
        live['committedFactKey'] = str(((applied.get('record') or {}).get('key') or ''))
        committed.append(deepcopy(live))
    runtime['rows'] = rows[-40:]
    runtime['updatedAt'] = _utc_stamp()
    state['canonicalConsequenceProposals'] = runtime
    return {'queued': deepcopy(queued), 'committed': committed}
