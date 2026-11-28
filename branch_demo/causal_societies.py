"""Lot39 — causal societies and local history from milieu conditions.

Chain (interrogable):
  milieu & resources → livelihoods → collective dependencies →
  practices & institutions → historical events → present situation →
  character knowledge & player actions

Does not invent a king, war, hostile faction, or crisis to make a region
interesting. Informal institutions, collective organization, and non-state
communities are first-class. Organization differences must change practices,
responsibilities, knowledge, and action affordances — not only names.
"""
from __future__ import annotations

import hashlib
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from branch_demo.world_prep_contract import stable_id


CAUSAL_SOCIETIES_VERSION = 'causal_societies_v1'

# Ontological layers (what a relation asserts).
LAYER_MATERIAL = 'material_existence'
LAYER_INSTITUTION = 'rules_usages_institutions'
LAYER_EVENT = 'historical_events'
LAYER_BELIEF = 'interpretations_beliefs'

REGIME_COLLECTIVE = 'collective_stewardship'
REGIME_CONTRACTUAL = 'contractual_exchange'

# Simulated provider only — no paid network calls.
SIMULATED_PROVIDER = 'simulated_local_v1'


def _norm(value: Any) -> str:
    return str(value or '').casefold().strip()


def _utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def _local_seed(*parts: str, base: int = 0) -> int:
    material = '|'.join([*(str(p) for p in parts), str(base), CAUSAL_SOCIETIES_VERSION])
    return int(hashlib.sha256(material.encode('utf-8')).hexdigest()[:8], 16)


def _relation(
    *,
    kind: str,
    layer: str,
    frm: str,
    to: str,
    world_id: str,
    seed: int,
    depends_on: list[str] | None = None,
    provenance: str = 'procedural',
    validation_status: str = 'accepted',
    valid_from: str | None = None,
    valid_to: str | None = None,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    rid = stable_id('crel', world_id, kind, frm, to, digest=f'{seed:x}')
    return {
        'id': rid,
        'kind': kind,
        'layer': layer,
        'from': frm,
        'to': to,
        'localSeed': _local_seed(rid, kind, base=seed),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': provenance,
        'validationStatus': validation_status,
        'validFrom': valid_from or 'world_baseline',
        'validTo': valid_to,
        'dependsOn': list(depends_on or []),
        'payload': deepcopy(payload or {}),
    }


def causal_societies_document(world_doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(world_doc, dict):
        return None
    doc = world_doc.get('causalSocieties')
    return doc if isinstance(doc, dict) else None


def _shared_environment_from_world(world_doc: dict[str, Any]) -> dict[str, Any]:
    """Reuse causal geography crossing/resource when present; else a shared place resource."""
    from branch_demo.causal_geography import causal_geography_document

    geo = causal_geography_document(world_doc) or {}
    places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict)]
    place_a = places[0] if places else {}
    place_b = places[1] if len(places) > 1 else place_a
    resource_id = None
    resource_kind = 'shared_passage'
    for res in (geo.get('resources') or []):
        if isinstance(res, dict) and res.get('id'):
            resource_id = str(res['id'])
            resource_kind = str(res.get('kind') or resource_kind)
            break
    if not resource_id:
        resource_id = stable_id(
            'cres', str(world_doc.get('worldId') or 'w'), 'shared',
            digest=str(place_a.get('id') or 'p'),
        )
    activity = (geo.get('activities') or [None])[0] if geo else None
    access = (geo.get('accessRules') or [None])[0] if geo else None
    return {
        'id': stable_id('cenv', str(world_doc.get('worldId') or 'w'), 'shared', digest=resource_id[-8:]),
        'layer': LAYER_MATERIAL,
        'placeIds': [str(place_a.get('id') or ''), str(place_b.get('id') or '')],
        'resourceId': resource_id,
        'resourceKind': resource_kind,
        'mechanism': geo.get('mechanism') or 'shared_functional_environment',
        'activityId': str((activity or {}).get('id') or '') if isinstance(activity, dict) else '',
        'accessId': str((access or {}).get('id') or '') if isinstance(access, dict) else '',
        'geoReady': bool(geo.get('ready')),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'derived_from_causal_geography' if geo.get('ready') else 'procedural',
        'validationStatus': 'accepted',
    }


def _regime_bundle(regime: str, *, french: bool = True) -> dict[str, Any]:
    """Structural differences — not narrative templates or population quotas."""
    if regime == REGIME_COLLECTIVE:
        return {
            'organizationRegime': REGIME_COLLECTIVE,
            'livelihoodMode': 'commons_rotating_stewardship',
            'institutionForm': 'informal_assembly',
            'institutionFormality': 'informal',
            'allocationRule': 'assembly_rota',
            'responsibilityKind': 'rotating_steward',
            'decisionVerb': 'deliberate_in_assembly',
            'passageVerb': 'request_commons_clearance',
            'knowledgeChannel': 'assembly_minutes_oral',
            'label': 'gestion collective' if french else 'collective stewardship',
            'practiceLabel': (
                'tour de garde du passage (assemblée)'
                if french else 'rotating passage steward (assembly)'
            ),
            'responsibilityLabel': (
                'steward de tour — ouvre/ferme selon l’accord commun'
                if french else 'rota steward — opens/closes per common accord'
            ),
            'affordanceLabels': [
                'proposer un tour de garde',
                'convoquer l’assemblée du passage',
                'consulter le dernier accord oral',
            ] if french else [
                'propose a stewardship turn',
                'call the passage assembly',
                'consult the last oral accord',
            ],
        }
    return {
        'organizationRegime': REGIME_CONTRACTUAL,
        'livelihoodMode': 'negotiated_passage_contracts',
        'institutionForm': 'pairwise_contracts',
        'institutionFormality': 'informal_contractual',
        'allocationRule': 'contract_terms',
        'responsibilityKind': 'contract_keeper',
        'decisionVerb': 'renegotiate_terms',
        'passageVerb': 'pay_or_attest_contract',
        'knowledgeChannel': 'contract_witnesses',
        'label': 'gestion contractuelle' if french else 'contractual management',
        'practiceLabel': (
            'contrats de passage négociés'
            if french else 'negotiated passage contracts'
        ),
        'responsibilityLabel': (
            'teneur de contrat — vérifie les termes avant le franchissement'
            if french else 'contract keeper — checks terms before crossing'
        ),
        'affordanceLabels': [
            'proposer un nouveau contrat de passage',
            'exiger l’attestation des termes',
            'consulter un témoin contractuel',
        ] if french else [
            'propose a new passage contract',
            'require term attestation',
            'consult a contract witness',
        ],
    }


def _build_community(
    *,
    world_id: str,
    seed: int,
    index: int,
    regime: str,
    env: dict[str, Any],
    place_id: str,
    french: bool,
) -> dict[str, Any]:
    bundle = _regime_bundle(regime, french=french)
    cid = stable_id('ccom', world_id, regime, place_id, digest=f'{seed:x}-{index}')
    inst_id = stable_id('cinst', cid, bundle['institutionForm'], digest=f'{seed:x}')
    practice_id = stable_id('cprac', cid, bundle['allocationRule'], digest=f'{seed:x}')
    resp_id = stable_id('cresp', cid, bundle['responsibilityKind'], digest=f'{seed:x}')
    member_ids = [
        stable_id('cper', cid, 'alpha', digest=f'{seed:x}'),
        stable_id('cper', cid, 'beta', digest=f'{seed:x}'),
    ]
    # Distinct positions: steward/keeper vs peripheral member.
    members = [
        {
            'id': member_ids[0],
            'name': ('Léna' if index == 0 else 'Oren') if french else ('Lena' if index == 0 else 'Oren'),
            'communityId': cid,
            'placeId': place_id,
            'position': bundle['responsibilityKind'],
            'knowsChannels': [bundle['knowledgeChannel'], 'direct_witness'],
            'baselineKnowledge': [f'org:{regime}', f'practice:{practice_id}'],
        },
        {
            'id': member_ids[1],
            'name': ('Mira' if index == 0 else 'Sef') if french else ('Mira' if index == 0 else 'Sef'),
            'communityId': cid,
            'placeId': place_id,
            'position': 'peripheral_member',
            'knowsChannels': ['rumour'],
            'baselineKnowledge': [f'org:{regime}'],
        },
    ]
    institution = {
        'id': inst_id,
        'layer': LAYER_INSTITUTION,
        'form': bundle['institutionForm'],
        'formality': bundle['institutionFormality'],
        'communityId': cid,
        'placeId': place_id,
        'label': bundle['label'],
        'stateful': True,  # not a king/war template — an ongoing usage
        'localSeed': _local_seed(inst_id, base=seed),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [env['id'], env['resourceId']],
        'validFrom': 'world_baseline',
        'validTo': None,
    }
    practice = {
        'id': practice_id,
        'layer': LAYER_INSTITUTION,
        'kind': 'resource_allocation',
        'allocationRule': bundle['allocationRule'],
        'label': bundle['practiceLabel'],
        'communityId': cid,
        'institutionId': inst_id,
        'placeId': place_id,
        'affectsActivityId': env.get('activityId') or '',
        'localSeed': _local_seed(practice_id, base=seed),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [inst_id, env['resourceId']],
        'validFrom': 'world_baseline',
        'validTo': None,
    }
    responsibility = {
        'id': resp_id,
        'layer': LAYER_INSTITUTION,
        'kind': bundle['responsibilityKind'],
        'label': bundle['responsibilityLabel'],
        'holderId': member_ids[0],
        'communityId': cid,
        'practiceId': practice_id,
        'localSeed': _local_seed(resp_id, base=seed),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [practice_id],
        'validFrom': 'world_baseline',
        'validTo': None,
    }
    affordances = []
    for i, label in enumerate(bundle['affordanceLabels']):
        aid = stable_id('caff', cid, str(i), digest=f'{seed:x}')
        affordances.append({
            'id': aid,
            'label': label,
            'verb': bundle['decisionVerb'] if i == 0 else (
                bundle['passageVerb'] if i == 1 else 'consult_local_knowledge'
            ),
            'communityId': cid,
            'requiresPosition': bundle['responsibilityKind'] if i < 2 else None,
            'dependsOn': [practice_id, resp_id],
        })
    return {
        'id': cid,
        'organizationRegime': regime,
        'label': bundle['label'],
        'livelihoodMode': bundle['livelihoodMode'],
        'placeId': place_id,
        'sharedEnvironmentId': env['id'],
        'institution': institution,
        'practice': practice,
        'responsibility': responsibility,
        'actionAffordances': affordances,
        'members': members,
        'knowledgeChannel': bundle['knowledgeChannel'],
        'localSeed': _local_seed(cid, regime, base=seed),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [env['id'], env['resourceId']],
        'validFrom': 'world_baseline',
        'validTo': None,
        'provider': SIMULATED_PROVIDER,
    }


def build_causal_societies(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
    force: bool = False,
    language: str = 'fr',
) -> dict[str, Any]:
    """Derive two communities sharing one functional environment, distinct orgs."""
    out = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    existing = causal_societies_document(out)
    if existing and existing.get('ready') and not force:
        return out

    world_id = str(out.get('worldId') or 'world')
    french = str(language).lower().startswith('fr')
    env = _shared_environment_from_world(out)
    place_ids = [p for p in (env.get('placeIds') or []) if p]
    if len(place_ids) < 2:
        place_ids = (place_ids + place_ids)[:2] or ['place.a', 'place.b']

    # Deterministic distinct regimes from seed — never auto-hostility.
    bit = _local_seed(world_id, 'regimes', base=seed) & 1
    regimes = (
        [REGIME_COLLECTIVE, REGIME_CONTRACTUAL]
        if bit == 0
        else [REGIME_CONTRACTUAL, REGIME_COLLECTIVE]
    )

    communities = [
        _build_community(
            world_id=world_id, seed=seed, index=0, regime=regimes[0],
            env=env, place_id=place_ids[0], french=french,
        ),
        _build_community(
            world_id=world_id, seed=seed, index=1, regime=regimes[1],
            env=env, place_id=place_ids[1], french=french,
        ),
    ]

    relations: list[dict[str, Any]] = []
    relations.append(_relation(
        kind='occupies_shared_environment',
        layer=LAYER_MATERIAL,
        frm=communities[0]['id'], to=env['id'],
        world_id=world_id, seed=seed,
        depends_on=[env['resourceId']],
    ))
    relations.append(_relation(
        kind='occupies_shared_environment',
        layer=LAYER_MATERIAL,
        frm=communities[1]['id'], to=env['id'],
        world_id=world_id, seed=seed + 1,
        depends_on=[env['resourceId']],
    ))
    relations.append(_relation(
        kind='depends_on_resource',
        layer=LAYER_MATERIAL,
        frm=communities[0]['id'], to=env['resourceId'],
        world_id=world_id, seed=seed,
        depends_on=[env['id']],
    ))
    relations.append(_relation(
        kind='depends_on_resource',
        layer=LAYER_MATERIAL,
        frm=communities[1]['id'], to=env['resourceId'],
        world_id=world_id, seed=seed + 1,
        depends_on=[env['id']],
    ))
    for com in communities:
        relations.append(_relation(
            kind='institutes',
            layer=LAYER_INSTITUTION,
            frm=com['id'], to=com['institution']['id'],
            world_id=world_id, seed=seed,
            depends_on=com['dependsOn'],
            payload={'form': com['institution']['form'], 'formality': com['institution']['formality']},
        ))
        relations.append(_relation(
            kind='practices',
            layer=LAYER_INSTITUTION,
            frm=com['id'], to=com['practice']['id'],
            world_id=world_id, seed=seed,
            depends_on=[com['institution']['id']],
            payload={'allocationRule': com['practice']['allocationRule']},
        ))

    # Merge characters into world without inventing antagonists.
    characters = [c for c in (out.get('characters') or []) if isinstance(c, dict)]
    institutions = [i for i in (out.get('institutions') or []) if isinstance(i, dict)]
    existing_char_ids = {str(c.get('id') or '') for c in characters}
    existing_inst_ids = {str(i.get('id') or '') for i in institutions}
    for com in communities:
        inst = com['institution']
        if inst['id'] not in existing_inst_ids:
            institutions.append({
                'id': inst['id'],
                'name': inst['label'],
                'role': inst['form'],
                'placeId': inst['placeId'],
                'summary': f"{inst['formality']}:{inst['form']}",
                'formality': inst['formality'],
                'communityId': com['id'],
                'organizationRegime': com['organizationRegime'],
                'producerVersion': CAUSAL_SOCIETIES_VERSION,
            })
            existing_inst_ids.add(inst['id'])
        for m in com['members']:
            if m['id'] in existing_char_ids:
                continue
            characters.append({
                'id': m['id'],
                'name': m['name'],
                'role': m['position'],
                'placeId': m['placeId'],
                'communityId': com['id'],
                'organizationRegime': com['organizationRegime'],
                'knownInfo': list(m['baselineKnowledge']),
                'summary': f"{com['label']} — {m['position']}",
                'producerVersion': CAUSAL_SOCIETIES_VERSION,
            })
            existing_char_ids.add(m['id'])

    out['institutions'] = institutions
    out['characters'] = characters
    out['causalSocieties'] = {
        'version': CAUSAL_SOCIETIES_VERSION,
        'ready': True,
        'provider': SIMULATED_PROVIDER,
        'sharedEnvironment': env,
        'communities': communities,
        'relations': relations,
        'edges': [
            {'id': r['id'], 'kind': r['kind'], 'layer': r['layer'], 'from': r['from'], 'to': r['to']}
            for r in relations
        ],
        'historicalEvents': [],  # baseline empty — events are campaign/local
        'localSeed': _local_seed(world_id, 'societies', base=seed),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
    }
    return out


def build_societies_bench(*, seed: int = 3901, language: str = 'fr') -> dict[str, Any]:
    """Two communities on a shared hydrological crossing (simulated provider)."""
    from branch_demo.causal_geography import build_causal_bench_pair

    world = build_causal_bench_pair(physical_profile='hydrological_pair', seed=seed)
    return build_causal_societies(world, seed=seed, force=True, language=language)


def community_structural_signature(community: dict[str, Any]) -> dict[str, Any]:
    """Compare orgs beyond names/descriptions."""
    return {
        'organizationRegime': community.get('organizationRegime'),
        'livelihoodMode': community.get('livelihoodMode'),
        'institutionForm': (community.get('institution') or {}).get('form'),
        'institutionFormality': (community.get('institution') or {}).get('formality'),
        'allocationRule': (community.get('practice') or {}).get('allocationRule'),
        'responsibilityKind': (community.get('responsibility') or {}).get('kind'),
        'affordanceVerbs': sorted({
            str(a.get('verb') or '') for a in (community.get('actionAffordances') or [])
            if isinstance(a, dict)
        }),
        'knowledgeChannel': community.get('knowledgeChannel'),
    }


def societies_differ_structurally(doc: dict[str, Any] | None) -> bool:
    communities = list((doc or {}).get('communities') or [])
    if len(communities) < 2:
        return False
    return community_structural_signature(communities[0]) != community_structural_signature(communities[1])


def explain_society_chain(
    world_doc: dict[str, Any],
    *,
    community_id: str = '',
) -> dict[str, Any]:
    """GM-facing causal walk: milieu → livelihood → institution → practice → present."""
    doc = causal_societies_document(world_doc) or {}
    env = doc.get('sharedEnvironment') or {}
    communities = [c for c in (doc.get('communities') or []) if isinstance(c, dict)]
    com = None
    if community_id:
        com = next((c for c in communities if c.get('id') == community_id), None)
    if com is None and communities:
        com = communities[0]
    if not com:
        return {'ok': False, 'reason': 'no_community'}
    steps = [
        {
            'step': 'shared_environment',
            'layer': LAYER_MATERIAL,
            'id': env.get('id'),
            'detail': {
                'resourceId': env.get('resourceId'),
                'resourceKind': env.get('resourceKind'),
                'mechanism': env.get('mechanism'),
            },
        },
        {
            'step': 'livelihood',
            'layer': LAYER_INSTITUTION,
            'id': com.get('id'),
            'detail': {'livelihoodMode': com.get('livelihoodMode'), 'regime': com.get('organizationRegime')},
        },
        {
            'step': 'institution',
            'layer': LAYER_INSTITUTION,
            'id': (com.get('institution') or {}).get('id'),
            'detail': {
                'form': (com.get('institution') or {}).get('form'),
                'formality': (com.get('institution') or {}).get('formality'),
            },
        },
        {
            'step': 'practice',
            'layer': LAYER_INSTITUTION,
            'id': (com.get('practice') or {}).get('id'),
            'detail': {
                'allocationRule': (com.get('practice') or {}).get('allocationRule'),
                'label': (com.get('practice') or {}).get('label'),
            },
        },
        {
            'step': 'responsibility',
            'layer': LAYER_INSTITUTION,
            'id': (com.get('responsibility') or {}).get('id'),
            'detail': {
                'kind': (com.get('responsibility') or {}).get('kind'),
                'holderId': (com.get('responsibility') or {}).get('holderId'),
            },
        },
    ]
    return {
        'ok': True,
        'communityId': com.get('id'),
        'steps': steps,
        'dependsOn': list(com.get('dependsOn') or []),
    }


# --- Campaign overlay: local history ---

def _campaign_societies_overlay(state: dict[str, Any]) -> dict[str, Any]:
    from branch_demo.world_campaign_layers import ensure_campaign_continuity
    continuity = ensure_campaign_continuity(state)
    overlays = continuity.setdefault('populationOverlays', {})
    overlay = overlays.get('causalSocieties')
    if not isinstance(overlay, dict):
        overlay = {
            'historicalJournal': [],
            'eventCache': [],
            'practiceShifts': [],
            'knowledgeByActor': {},
            'initiatives': [],
        }
        overlays['causalSocieties'] = overlay
    overlay.setdefault('historicalJournal', [])
    overlay.setdefault('eventCache', [])
    overlay.setdefault('practiceShifts', [])
    overlay.setdefault('knowledgeByActor', {})
    overlay.setdefault('initiatives', [])
    continuity['populationOverlays'] = overlays
    state['campaignContinuity'] = continuity
    return overlay


def trigger_local_society_event(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    cause: dict[str, Any],
    seed: int = 0,
    command_id: str = '',
    witness_ids: list[str] | None = None,
    occurred_at: str | None = None,
) -> dict[str, Any]:
    """Record a local event with verifiable cause; uneven witness knowledge.

    Cause must cite a concrete rule/action (constraint change, player act, etc.).
    Effects hit: one activity, one practice/institution, two differently placed inhabitants.
    """
    doc = causal_societies_document(world_doc) or {}
    if not doc.get('ready'):
        return {'ok': False, 'reason': 'societies_not_ready'}

    overlay = _campaign_societies_overlay(state)
    cmd = str(command_id or '').strip()
    if cmd:
        for prior in list(overlay.get('historicalJournal') or []):
            if isinstance(prior, dict) and str(prior.get('commandId') or '') == cmd:
                return {
                    'ok': True,
                    'idempotentReplay': True,
                    'event': deepcopy(prior),
                    'writtenTo': 'campaignContinuity.populationOverlays.causalSocieties.historicalJournal',
                }

    communities = [c for c in (doc.get('communities') or []) if isinstance(c, dict)]
    if len(communities) < 2:
        return {'ok': False, 'reason': 'need_two_communities'}

    # Default: event hits first community's passage practice; second community hears unevenly.
    primary = communities[0]
    secondary = communities[1]
    env = doc.get('sharedEnvironment') or {}
    cause_kind = str((cause or {}).get('kind') or 'unspecified')
    cause_ref = str((cause or {}).get('ref') or (cause or {}).get('id') or '')
    if not cause_kind or cause_kind == 'unspecified':
        return {'ok': False, 'reason': 'cause_required'}

    stamp = occurred_at or _utc()
    event_id = stable_id(
        'cevt', str(world_doc.get('worldId') or 'w'), cause_kind, cmd or stamp,
        digest=f'{seed:x}',
    )

    # Select witnesses: primary steward always; peripheral of primary maybe; secondary keeper hears rumour only.
    primary_members = list(primary.get('members') or [])
    secondary_members = list(secondary.get('members') or [])
    steward = next((m for m in primary_members if m.get('position') != 'peripheral_member'), primary_members[0] if primary_members else {})
    peripheral = next((m for m in primary_members if m.get('position') == 'peripheral_member'), None)
    other_keeper = next((m for m in secondary_members if m.get('position') != 'peripheral_member'), secondary_members[0] if secondary_members else {})

    explicit_witnesses = [str(x) for x in (witness_ids or []) if str(x)]
    if not explicit_witnesses and steward:
        explicit_witnesses = [str(steward.get('id') or '')]

    # Knowledge differentiation (belief layer ≠ event layer).
    knowledge_updates: dict[str, dict[str, Any]] = {}
    if steward and steward.get('id'):
        knowledge_updates[str(steward['id'])] = {
            'eventId': event_id,
            'layer': LAYER_BELIEF,
            'currency': 'direct_witness',
            'summary': f"Témoin direct : {cause_kind} ({cause_ref})",
            'knowsCause': True,
            'knowsEffects': True,
        }
    if peripheral and peripheral.get('id'):
        knowledge_updates[str(peripheral['id'])] = {
            'eventId': event_id,
            'layer': LAYER_BELIEF,
            'currency': 'partial_rumour',
            'summary': f"A entendu parler d’un incident au passage ({cause_kind}), sans en voir la cause.",
            'knowsCause': False,
            'knowsEffects': True,
        }
    if other_keeper and other_keeper.get('id') and str(other_keeper['id']) not in knowledge_updates:
        knowledge_updates[str(other_keeper['id'])] = {
            'eventId': event_id,
            'layer': LAYER_BELIEF,
            'currency': 'cross_community_rumour',
            'summary': 'Les voisins du passage ont changé leurs tours ; les termes contractuels restent les nôtres.',
            'knowsCause': False,
            'knowsEffects': False,
        }

    practice_shift = {
        'id': stable_id('cshift', event_id, primary['practice']['id'], digest=f'{seed:x}'),
        'layer': LAYER_INSTITUTION,
        'practiceId': primary['practice']['id'],
        'institutionId': primary['institution']['id'],
        'communityId': primary['id'],
        'before': {'allocationRule': primary['practice'].get('allocationRule'), 'status': 'active'},
        'after': {
            'allocationRule': primary['practice'].get('allocationRule'),
            'status': 'suspended_pending_accord' if primary['organizationRegime'] == REGIME_COLLECTIVE else 'renegotiation_required',
        },
        'causedByEventId': event_id,
        'dependsOn': [event_id, primary['practice']['id']],
    }

    activity_effect = {
        'activityId': env.get('activityId') or '',
        'effect': 'disrupted',
        'reason': f'local_event:{cause_kind}',
        'dependsOn': [event_id, env.get('id') or ''],
    }

    event = {
        'id': event_id,
        'layer': LAYER_EVENT,
        'kind': 'local_passage_disruption',
        'commandId': cmd,
        'occurredAt': stamp,
        'cause': {
            'kind': cause_kind,
            'ref': cause_ref,
            'detail': deepcopy(cause),
            'verifiable': True,
        },
        'effects': {
            'activity': activity_effect,
            'practiceShift': practice_shift,
            'communitiesTouched': [primary['id'], secondary['id']],
        },
        'witnessIds': explicit_witnesses,
        'knowledgeByActor': knowledge_updates,
        'localSeed': _local_seed(event_id, base=seed),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'campaign_play',
        'validationStatus': 'accepted',
        'dependsOn': [env.get('id') or '', primary['practice']['id'], cause_ref],
        'validFrom': stamp,
        'validTo': None,
        'provider': SIMULATED_PROVIDER,
    }

    journal = list(overlay.get('historicalJournal') or [])
    journal.append(event)
    overlay['historicalJournal'] = journal  # never truncate
    cache = list(overlay.get('eventCache') or [])
    cache.append({'id': event_id, 'kind': event['kind'], 'occurredAt': stamp})
    overlay['eventCache'] = cache[-40:]
    shifts = list(overlay.get('practiceShifts') or [])
    shifts.append(practice_shift)
    overlay['practiceShifts'] = shifts  # durable with journal policy
    knowledge = dict(overlay.get('knowledgeByActor') or {})
    for aid, row in knowledge_updates.items():
        knowledge[aid] = row
    overlay['knowledgeByActor'] = knowledge

    # Mirror knownInfo onto state actors / world characters when present.
    _apply_knowledge_to_state(state, knowledge_updates)

    return {
        'ok': True,
        'event': event,
        'writtenTo': 'campaignContinuity.populationOverlays.causalSocieties.historicalJournal',
        'idempotentReplay': False,
    }


def _apply_knowledge_to_state(state: dict[str, Any], knowledge: dict[str, dict[str, Any]]) -> None:
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    for bucket in ('npcs', 'humans', 'aiPlayers'):
        rows = actors.get(bucket) if isinstance(actors.get(bucket), list) else []
        for row in rows:
            if not isinstance(row, dict):
                continue
            kid = str(row.get('id') or '')
            if kid not in knowledge:
                continue
            info = list(row.get('knownInfo') or [])
            summary = str(knowledge[kid].get('summary') or '')
            if summary and summary not in info:
                info.append(summary)
            row['knownInfo'] = info
            row['societyEventKnowledge'] = deepcopy(knowledge[kid])


def inhabitant_event_knowledge(
    state: dict[str, Any],
    *,
    character_id: str,
    event_id: str = '',
) -> dict[str, Any]:
    overlay = _campaign_societies_overlay(state)
    knowledge = (overlay.get('knowledgeByActor') or {}).get(str(character_id or ''))
    if not isinstance(knowledge, dict):
        # Fallback: actor row
        actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
        for bucket in ('npcs', 'humans', 'aiPlayers'):
            for row in (actors.get(bucket) or []):
                if isinstance(row, dict) and str(row.get('id') or '') == str(character_id or ''):
                    sk = row.get('societyEventKnowledge')
                    if isinstance(sk, dict):
                        knowledge = sk
                    break
    if not isinstance(knowledge, dict):
        return {
            'ok': True,
            'characterId': character_id,
            'knowsEvent': False,
            'knowsCause': False,
            'knowsEffects': False,
            'currency': 'none',
            'summary': '',
            'layer': LAYER_BELIEF,
        }
    if event_id and str(knowledge.get('eventId') or '') not in ('', event_id):
        return {
            'ok': True,
            'characterId': character_id,
            'knowsEvent': False,
            'knowsCause': False,
            'knowsEffects': False,
            'currency': 'none',
            'summary': '',
            'layer': LAYER_BELIEF,
        }
    return {
        'ok': True,
        'characterId': character_id,
        'knowsEvent': True,
        'knowsCause': bool(knowledge.get('knowsCause')),
        'knowsEffects': bool(knowledge.get('knowsEffects')),
        'currency': knowledge.get('currency'),
        'summary': knowledge.get('summary'),
        'eventId': knowledge.get('eventId'),
        'layer': LAYER_BELIEF,
    }


def ask_inhabitant_about_event(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    character_id: str,
    text: str = '',
    actor_id: str = '',
    command_id: str = '',
) -> dict[str, Any]:
    """Player interrogates an inhabitant; answer reflects their belief layer only."""
    knowledge = inhabitant_event_knowledge(state, character_id=character_id)
    doc = causal_societies_document(world_doc) or {}
    member = None
    for com in doc.get('communities') or []:
        if not isinstance(com, dict):
            continue
        for m in com.get('members') or []:
            if isinstance(m, dict) and str(m.get('id') or '') == str(character_id or ''):
                member = m
                break
    name = (member or {}).get('name') or character_id
    if not knowledge.get('knowsEvent'):
        answer = f"{name} ne sait rien d’un incident récent au passage."
        outcome = 'no_knowledge'
    elif knowledge.get('knowsCause'):
        answer = f"{name} (témoin) : {knowledge.get('summary')}"
        outcome = 'full_witness'
    elif knowledge.get('knowsEffects'):
        answer = f"{name} (échos partiels) : {knowledge.get('summary')}"
        outcome = 'partial_rumour'
    else:
        answer = f"{name} : {knowledge.get('summary')}"
        outcome = 'distant_rumour'
    return {
        'ok': True,
        'kind': 'society_ask_event',
        'outcome': outcome,
        'characterId': character_id,
        'characterName': name,
        'answer': answer,
        'knowledge': knowledge,
        'actorId': actor_id,
        'requestText': text,
        'commandId': str(command_id or ''),
        'layer': LAYER_BELIEF,
        'writtenTo': 'campaignContinuity.populationOverlays.causalSocieties.knowledgeByActor',
    }


def record_unplanned_initiative(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    text: str,
    actor_id: str = '',
    community_id: str = '',
    command_id: str = '',
    seed: int = 0,
) -> dict[str, Any]:
    """Player initiative not prescribed by a scenario — recorded against a community affordance or freeform."""
    doc = causal_societies_document(world_doc) or {}
    communities = [c for c in (doc.get('communities') or []) if isinstance(c, dict)]
    com = None
    if community_id:
        com = next((c for c in communities if c.get('id') == community_id), None)
    if com is None and communities:
        # Pick community whose affordance verb tokens appear in text, else first.
        low = _norm(text)
        for c in communities:
            verbs = [str(a.get('verb') or '') for a in (c.get('actionAffordances') or [])]
            labels = [str(a.get('label') or '') for a in (c.get('actionAffordances') or [])]
            if any(_norm(v) and _norm(v).replace('_', ' ') in low for v in verbs):
                com = c
                break
            if any(_norm(lb) and _norm(lb) in low for lb in labels):
                com = c
                break
        if com is None:
            com = communities[0]

    overlay = _campaign_societies_overlay(state)
    cmd = str(command_id or '').strip()
    if cmd:
        for prior in list(overlay.get('initiatives') or []):
            if isinstance(prior, dict) and str(prior.get('commandId') or '') == cmd:
                return {'ok': True, 'idempotentReplay': True, 'initiative': deepcopy(prior)}

    matched = None
    low = _norm(text)
    for aff in com.get('actionAffordances') or []:
        if not isinstance(aff, dict):
            continue
        label = _norm(aff.get('label'))
        verb = _norm(aff.get('verb')).replace('_', ' ')
        # Accept infinitive labels or first-person conjugations ("propose" ≈ "proposer").
        label_stem = label.replace('proposer ', 'propose ').replace('convoquer ', 'convoque ').replace('exiger ', 'exige ')
        if (
            (label and label in low)
            or (label_stem and label_stem in low)
            or (verb and verb in low)
            or ('tour de garde' in label and 'tour de garde' in low)
            or ('contrat de passage' in label and 'contrat de passage' in low)
        ):
            matched = aff
            break

    initiative = {
        'id': stable_id('cinit', str(world_doc.get('worldId') or 'w'), cmd or text[:24], digest=f'{seed:x}'),
        'layer': LAYER_INSTITUTION,
        'kind': 'player_initiative',
        'text': str(text or '')[:400],
        'actorId': actor_id,
        'communityId': com.get('id'),
        'organizationRegime': com.get('organizationRegime'),
        'matchedAffordanceId': (matched or {}).get('id'),
        'matchedVerb': (matched or {}).get('verb'),
        'scenarioPrescribed': False,
        'commandId': cmd,
        'occurredAt': _utc(),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'campaign_play',
        'validationStatus': 'accepted',
        'dependsOn': [com.get('id') or '', (matched or {}).get('id') or ''],
        'provider': SIMULATED_PROVIDER,
    }
    initiatives = list(overlay.get('initiatives') or [])
    initiatives.append(initiative)
    overlay['initiatives'] = initiatives  # durable
    return {
        'ok': True,
        'initiative': initiative,
        'communityId': com.get('id'),
        'organizationRegime': com.get('organizationRegime'),
        'writtenTo': 'campaignContinuity.populationOverlays.causalSocieties.initiatives',
    }


def present_situation_trace(
    state: dict[str, Any],
    world_doc: dict[str, Any],
) -> dict[str, Any]:
    """GM can explain the present by walking milieu → event → practice shift → beliefs."""
    doc = causal_societies_document(world_doc) or {}
    overlay = ((state.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalSocieties') or {}
    journal = list(overlay.get('historicalJournal') or [])
    shifts = list(overlay.get('practiceShifts') or [])
    chain = explain_society_chain(world_doc)
    return {
        'ok': True,
        'baselineChain': chain,
        'events': [
            {
                'id': e.get('id'),
                'occurredAt': e.get('occurredAt'),
                'cause': e.get('cause'),
                'effects': {
                    'activity': (e.get('effects') or {}).get('activity'),
                    'practiceShiftId': ((e.get('effects') or {}).get('practiceShift') or {}).get('id'),
                },
                'witnessIds': e.get('witnessIds'),
            }
            for e in journal if isinstance(e, dict)
        ],
        'practiceShifts': shifts,
        'knowledgeByActor': deepcopy(overlay.get('knowledgeByActor') or {}),
        'initiatives': list(overlay.get('initiatives') or []),
    }


def mechanical_society_signature(world_doc: dict[str, Any]) -> dict[str, Any]:
    doc = causal_societies_document(world_doc) or {}
    return {
        'version': doc.get('version'),
        'ready': doc.get('ready'),
        'regimes': [
            c.get('organizationRegime')
            for c in (doc.get('communities') or []) if isinstance(c, dict)
        ],
        'allocationRules': [
            (c.get('practice') or {}).get('allocationRule')
            for c in (doc.get('communities') or []) if isinstance(c, dict)
        ],
        'institutionForms': [
            (c.get('institution') or {}).get('form')
            for c in (doc.get('communities') or []) if isinstance(c, dict)
        ],
        'structurallyDistinct': societies_differ_structurally(doc),
        'relationLayers': sorted({
            str(r.get('layer') or '')
            for r in (doc.get('relations') or []) if isinstance(r, dict)
        }),
    }
