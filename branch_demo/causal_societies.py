"""Lot39 / 39bis — causal societies and local history from milieu conditions.

Chain (interrogable):
  milieu & resources → livelihoods → collective dependencies →
  practices & institutions → historical events → present situation →
  character knowledge & player actions

39bis reception invariants:
- Cause status is ``verified`` / ``unverified`` / ``disputed`` — a filled field
  alone never makes a cause verified.
- Direct-witness knowledge only for people present or with a reliable source.
- Rumours travel on explicit channels (provenance, date, deformation, uncertainty).
- Per-character memories accumulate; they are never overwritten by a newer event.
- GM/NPC projections filter by reader rights.
- Historical journal survives practice replacement and character departure.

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
REGIME_KINSHIP = 'kinship_household'

ALL_REGIMES = (REGIME_COLLECTIVE, REGIME_CONTRACTUAL, REGIME_KINSHIP)

CAUSE_VERIFIED = 'verified'
CAUSE_UNVERIFIED = 'unverified'
CAUSE_DISPUTED = 'disputed'

CURRENCY_DIRECT = 'direct_witness'
CURRENCY_RELIABLE = 'reliable_source'
CURRENCY_RUMOUR = 'rumour'
CURRENCY_NONE = 'none'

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


def _social_composition(regime: str) -> dict[str, str]:
    """Composable axes: decision, access, work, kinship, sanction, legitimation."""
    if regime == REGIME_COLLECTIVE:
        return {
            'decision': 'assembly_deliberation',
            'access': 'commons_clearance',
            'work': 'rotating_stewardship',
            'kinship': 'optional_household_tie',
            'sanction': 'assembly_censure',
            'legitimation': 'oral_accord_record',
        }
    if regime == REGIME_KINSHIP:
        return {
            'decision': 'elder_household_counsel',
            'access': 'kin_sponsored_passage',
            'work': 'household_duty_rota',
            'kinship': 'primary_organizing_tie',
            'sanction': 'household_exclusion',
            'legitimation': 'line_memory_and_oath',
        }
    return {
        'decision': 'pairwise_renegotiation',
        'access': 'contract_attestation',
        'work': 'negotiated_labour_terms',
        'kinship': 'irrelevant_to_passage',
        'sanction': 'contract_breach_mark',
        'legitimation': 'witnessed_terms',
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
            'initiativeEffect': {
                'practiceStatus': 'rota_reopened',
                'accessModifier': 'commons_pending_clearance',
                'allocationRule': 'assembly_rota',
            },
            'socialComposition': _social_composition(REGIME_COLLECTIVE),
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
    if regime == REGIME_KINSHIP:
        return {
            'organizationRegime': REGIME_KINSHIP,
            'livelihoodMode': 'household_shared_duties',
            'institutionForm': 'elder_household_circle',
            'institutionFormality': 'customary_informal',
            'allocationRule': 'kin_duty_share',
            'responsibilityKind': 'household_elder',
            'decisionVerb': 'convene_household_counsel',
            'passageVerb': 'sponsor_kin_passage',
            'knowledgeChannel': 'line_memory_oral',
            'initiativeEffect': {
                'practiceStatus': 'duty_share_revised',
                'accessModifier': 'kin_sponsor_required',
                'allocationRule': 'kin_duty_share',
            },
            'socialComposition': _social_composition(REGIME_KINSHIP),
            'label': 'maisonnée parentèle' if french else 'kinship household',
            'practiceLabel': (
                'partage des devoirs de passage (maisonnée)'
                if french else 'household passage duty share'
            ),
            'responsibilityLabel': (
                'aîné·e de maisonnée — parraine ou refuse le passage'
                if french else 'household elder — sponsors or refuses passage'
            ),
            'affordanceLabels': [
                'convoquer le conseil de maisonnée',
                'parrainer un passage parenté',
                'consulter la mémoire de lignée',
            ] if french else [
                'convene the household counsel',
                'sponsor a kin passage',
                'consult the line memory',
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
        'initiativeEffect': {
            'practiceStatus': 'terms_renegotiation_open',
            'accessModifier': 'attestation_pending',
            'allocationRule': 'contract_terms',
        },
        'socialComposition': _social_composition(REGIME_CONTRACTUAL),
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
    lead_names_fr = ('Léna', 'Oren', 'Nara')
    lead_names_en = ('Lena', 'Oren', 'Nara')
    peri_names_fr = ('Mira', 'Sef', 'Tavi')
    peri_names_en = ('Mira', 'Sef', 'Tavi')
    lead = (lead_names_fr if french else lead_names_en)[index % 3]
    peri = (peri_names_fr if french else peri_names_en)[index % 3]
    members = [
        {
            'id': member_ids[0],
            'name': lead,
            'communityId': cid,
            'placeId': place_id,
            'position': bundle['responsibilityKind'],
            'knowsChannels': [bundle['knowledgeChannel'], 'direct_witness'],
            'baselineKnowledge': [f'org:{regime}', f'practice:{practice_id}'],
        },
        {
            'id': member_ids[1],
            'name': peri,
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
        'socialComposition': deepcopy(bundle.get('socialComposition') or {}),
        'initiativeEffect': deepcopy(bundle.get('initiativeEffect') or {}),
        'localSeed': _local_seed(cid, regime, base=seed),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'procedural',
        'validationStatus': 'accepted',
        'dependsOn': [env['id'], env['resourceId']],
        'validFrom': 'world_baseline',
        'validTo': None,
        'provider': SIMULATED_PROVIDER,
    }


def _default_regime_pair(world_id: str, seed: int) -> list[str]:
    bit = _local_seed(world_id, 'regimes', base=seed) & 1
    return (
        [REGIME_COLLECTIVE, REGIME_CONTRACTUAL]
        if bit == 0
        else [REGIME_CONTRACTUAL, REGIME_COLLECTIVE]
    )


def build_causal_societies(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
    force: bool = False,
    language: str = 'fr',
    regimes: list[str] | None = None,
    compose_extra: bool = False,
) -> dict[str, Any]:
    """Derive communities sharing one functional environment, distinct orgs.

    Default remains two demo regimes (lot39). Pass ``regimes`` or
    ``compose_extra=True`` (when ≥3 places) to include kinship household.
    """
    out = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    existing = causal_societies_document(out)
    if existing and existing.get('ready') and not force:
        return out

    world_id = str(out.get('worldId') or 'world')
    french = str(language).lower().startswith('fr')
    env = _shared_environment_from_world(out)
    # Prefer all world places when composing beyond the shared pair.
    all_places = [
        str(p.get('id') or '') for p in (out.get('places') or [])
        if isinstance(p, dict) and p.get('id')
    ]
    place_ids = [p for p in (env.get('placeIds') or []) if p]
    if len(place_ids) < 2:
        place_ids = (place_ids + place_ids)[:2] or ['place.a', 'place.b']
    for pid in all_places:
        if pid and pid not in place_ids:
            place_ids.append(pid)

    if regimes:
        chosen = [r for r in regimes if r in ALL_REGIMES]
        if len(chosen) < 2:
            chosen = _default_regime_pair(world_id, seed)
    else:
        chosen = _default_regime_pair(world_id, seed)
        if compose_extra and len(place_ids) >= 3 and REGIME_KINSHIP not in chosen:
            chosen = list(chosen) + [REGIME_KINSHIP]

    communities = [
        _build_community(
            world_id=world_id, seed=seed, index=i, regime=chosen[i],
            env=env, place_id=place_ids[i % len(place_ids)], french=french,
        )
        for i in range(len(chosen))
    ]

    relations: list[dict[str, Any]] = []
    for i, com in enumerate(communities):
        relations.append(_relation(
            kind='occupies_shared_environment',
            layer=LAYER_MATERIAL,
            frm=com['id'], to=env['id'],
            world_id=world_id, seed=seed + i,
            depends_on=[env['resourceId']],
        ))
        relations.append(_relation(
            kind='depends_on_resource',
            layer=LAYER_MATERIAL,
            frm=com['id'], to=env['resourceId'],
            world_id=world_id, seed=seed + i,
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
        'historicalEvents': [],  # filled by seed_baseline_society_history (WF3)
        'composedRegimes': list(chosen),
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
    composition = community.get('socialComposition') or {}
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
        'decisionAxis': composition.get('decision'),
        'accessAxis': composition.get('access'),
        'kinshipAxis': composition.get('kinship'),
        'sanctionAxis': composition.get('sanction'),
        'legitimationAxis': composition.get('legitimation'),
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
        overlay = {}
        overlays['causalSocieties'] = overlay
    overlay.setdefault('historicalJournal', [])
    overlay.setdefault('eventCache', [])
    overlay.setdefault('practiceShifts', [])
    # actor_id -> list[memory] (never a single overwritten dict)
    overlay.setdefault('knowledgeByActor', {})
    overlay.setdefault('rumourTransmissions', [])
    overlay.setdefault('initiatives', [])
    overlay.setdefault('accessModifiers', [])
    overlay.setdefault('departures', [])
    # Migrate legacy single-memory maps to lists.
    kb = overlay.get('knowledgeByActor') or {}
    migrated = {}
    for aid, row in kb.items():
        if isinstance(row, list):
            migrated[str(aid)] = row
        elif isinstance(row, dict) and row:
            migrated[str(aid)] = [row]
        else:
            migrated[str(aid)] = []
    overlay['knowledgeByActor'] = migrated
    continuity['populationOverlays'] = overlays
    state['campaignContinuity'] = continuity
    return overlay


def resolve_cause_status(
    cause: dict[str, Any] | None,
    state: dict[str, Any] | None = None,
    world_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Classify cause as verified / unverified / disputed.

    A populated ``ref`` or ``kind`` field alone is never enough for ``verified``.
    """
    cause = cause if isinstance(cause, dict) else {}
    kind = str(cause.get('kind') or '').strip()
    ref = str(cause.get('ref') or cause.get('id') or '').strip()
    if not kind:
        return {
            'status': CAUSE_UNVERIFIED,
            'reason': 'cause_kind_missing',
            'kind': '',
            'ref': ref,
            'evidence': [],
        }

    explicit = str(cause.get('verificationStatus') or cause.get('status') or '').strip().casefold()
    if explicit in {CAUSE_DISPUTED, 'contesté', 'contested'}:
        return {
            'status': CAUSE_DISPUTED,
            'reason': 'explicitly_disputed',
            'kind': kind,
            'ref': ref,
            'evidence': list(cause.get('evidence') or []),
        }
    if cause.get('disputed') is True or cause.get('conflictingClaims'):
        return {
            'status': CAUSE_DISPUTED,
            'reason': 'conflicting_claims',
            'kind': kind,
            'ref': ref,
            'evidence': list(cause.get('evidence') or []),
            'claims': deepcopy(cause.get('conflictingClaims') or []),
        }

    evidence: list[dict[str, Any]] = []
    for row in list(cause.get('evidence') or []):
        if isinstance(row, dict) and (row.get('id') or row.get('kind') or row.get('ref')):
            evidence.append(deepcopy(row))

    state = state if isinstance(state, dict) else {}
    world_doc = world_doc if isinstance(world_doc, dict) else {}
    overlay = ((state.get('campaignContinuity') or {}).get('populationOverlays') or {})
    geo_ov = overlay.get('causalGeography') if isinstance(overlay.get('causalGeography'), dict) else {}
    soc_ov = overlay.get('causalSocieties') if isinstance(overlay.get('causalSocieties'), dict) else {}

    # Resolve evidence against recorded campaign facts / accepted world structure.
    resolved: list[dict[str, Any]] = []
    for ev in evidence:
        ekind = str(ev.get('kind') or '')
        eid = str(ev.get('id') or ev.get('ref') or '')
        ok = False
        detail = ''
        if ekind == 'campaign_act' and eid:
            journal = list((geo_ov.get('historicalJournal') or [])) + list((soc_ov.get('historicalJournal') or []))
            ok = any(isinstance(j, dict) and str(j.get('commandId') or j.get('id') or '') == eid for j in journal)
            detail = 'matched_campaign_journal' if ok else 'act_not_in_journal'
        elif ekind == 'constraint_override' and eid:
            overrides = list(geo_ov.get('constraintOverrides') or [])
            ok = any(isinstance(o, dict) and (str(o.get('id') or '') == eid or str(o.get('key') or '') == eid) for o in overrides)
            detail = 'matched_constraint_override' if ok else 'override_missing'
        elif ekind == 'accepted_world_fact' and eid:
            # Fact must exist on sealed world / places with matching id or key.
            blob = str(world_doc.get('worldId') or '')
            places = [p for p in (world_doc.get('places') or []) if isinstance(p, dict)]
            ok = any(str(p.get('id') or '') == eid or str(p.get(eid) or '') != '' for p in places) or eid in blob
            # Also accept explicit structured keys like place.waterLevel when place carries it.
            if not ok and '.' in eid:
                place_id, field = eid.split('.', 1)
                place = next((p for p in places if str(p.get('id') or '') == place_id), None)
                if isinstance(place, dict) and place.get(field) not in (None, ''):
                    ok = True
            if not ok:
                # Nested hydrology / pressure accepted facts.
                for p in places:
                    if eid.endswith('hydrology') and isinstance(p.get('hydrology'), dict) and p['hydrology'].get('present') is True:
                        ok = True
                        break
                    if eid.endswith('waterLevel') and p.get('waterLevel') not in (None, ''):
                        ok = True
                        break
            detail = 'matched_accepted_fact' if ok else 'fact_not_found'
        elif ekind == 'eye_witness_statement' and eid:
            # Statement alone is not verification of the physical cause — only of testimony.
            ok = False
            detail = 'testimony_is_not_cause_verification'
        else:
            detail = 'unsupported_evidence_kind'
        resolved.append({**ev, 'resolved': ok, 'resolveDetail': detail})

    if explicit in {CAUSE_VERIFIED, 'vérifié', 'verified'}:
        # Explicit claim still requires at least one resolved evidence item.
        if any(r.get('resolved') for r in resolved):
            return {
                'status': CAUSE_VERIFIED,
                'reason': 'explicit_with_resolved_evidence',
                'kind': kind,
                'ref': ref,
                'evidence': resolved,
            }
        return {
            'status': CAUSE_UNVERIFIED,
            'reason': 'explicit_verified_without_resolved_evidence',
            'kind': kind,
            'ref': ref,
            'evidence': resolved,
        }

    if any(r.get('resolved') for r in resolved):
        return {
            'status': CAUSE_VERIFIED,
            'reason': 'evidence_resolved',
            'kind': kind,
            'ref': ref,
            'evidence': resolved,
        }

    # Filled ref/kind without evidence → unverified (never auto-verified).
    return {
        'status': CAUSE_UNVERIFIED,
        'reason': 'no_resolved_evidence' if (ref or kind) else 'empty',
        'kind': kind,
        'ref': ref,
        'evidence': resolved,
    }


def _actor_location_id(state: dict[str, Any], actor_id: str) -> str:
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    for bucket in ('npcs', 'humans', 'aiPlayers'):
        for row in (actors.get(bucket) or []):
            if isinstance(row, dict) and str(row.get('id') or '') == str(actor_id or ''):
                return str(row.get('currentLocationId') or row.get('currentLocation') or '')
    return ''


def _member_place(doc: dict[str, Any], character_id: str) -> str:
    for com in doc.get('communities') or []:
        if not isinstance(com, dict):
            continue
        for m in com.get('members') or []:
            if isinstance(m, dict) and str(m.get('id') or '') == str(character_id or ''):
                return str(m.get('placeId') or com.get('placeId') or '')
    return ''


def _is_present_for_event(
    state: dict[str, Any],
    doc: dict[str, Any],
    *,
    character_id: str,
    event_place_ids: list[str],
    present_ids: list[str] | None,
) -> bool:
    if present_ids is not None:
        return str(character_id) in {str(x) for x in present_ids}
    loc = _actor_location_id(state, character_id)
    if loc and loc in {str(x) for x in event_place_ids if x}:
        return True
    # Fall back to home place only when actor has no live location (not yet placed).
    if not loc:
        home = _member_place(doc, character_id)
        return bool(home and home in {str(x) for x in event_place_ids if x})
    return False


def _append_memory(
    overlay: dict[str, Any],
    *,
    character_id: str,
    memory: dict[str, Any],
) -> None:
    kb = overlay.setdefault('knowledgeByActor', {})
    rows = list(kb.get(str(character_id)) or [])
    # Idempotent on (eventId, currency, channelId) — never overwrite other memories.
    key = (
        str(memory.get('eventId') or ''),
        str(memory.get('currency') or ''),
        str(memory.get('channelId') or memory.get('transmissionId') or ''),
    )
    for prior in rows:
        if not isinstance(prior, dict):
            continue
        pkey = (
            str(prior.get('eventId') or ''),
            str(prior.get('currency') or ''),
            str(prior.get('channelId') or prior.get('transmissionId') or ''),
        )
        if pkey == key:
            return
    rows.append(deepcopy(memory))
    kb[str(character_id)] = rows


def _apply_memories_to_state(state: dict[str, Any], character_id: str, memory: dict[str, Any]) -> None:
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    for bucket in ('npcs', 'humans', 'aiPlayers'):
        rows = actors.get(bucket) if isinstance(actors.get(bucket), list) else []
        for row in rows:
            if not isinstance(row, dict):
                continue
            if str(row.get('id') or '') != str(character_id or ''):
                continue
            info = list(row.get('knownInfo') or [])
            summary = str(memory.get('summary') or '')
            if summary and summary not in info:
                info.append(summary)
            row['knownInfo'] = info  # accumulate, no hard cap here (reader may truncate display)
            memories = list(row.get('societyMemories') or [])
            mid = str(memory.get('id') or '')
            if mid and not any(str(m.get('id') or '') == mid for m in memories if isinstance(m, dict)):
                memories.append(deepcopy(memory))
            elif not mid:
                memories.append(deepcopy(memory))
            row['societyMemories'] = memories
            # Legacy single pointer → latest only for old readers; list is authoritative.
            row['societyEventKnowledge'] = deepcopy(memory)


def transmit_rumour(
    state: dict[str, Any],
    *,
    event_id: str,
    from_actor_id: str,
    to_actor_id: str,
    channel: str,
    summary: str,
    transmitted_at: str | None = None,
    deformation: str = '',
    uncertainty: float = 0.5,
    seed: int = 0,
    knows_cause: bool = False,
    knows_effects: bool = True,
    command_id: str = '',
) -> dict[str, Any]:
    """Move a rumour along an explicit channel; never invents direct-witness knowledge."""
    overlay = _campaign_societies_overlay(state)
    stamp = transmitted_at or _utc()
    tid = stable_id('crum', event_id, from_actor_id, to_actor_id, channel, digest=f'{seed:x}')
    cmd = str(command_id or '').strip()
    if cmd:
        for prior in list(overlay.get('rumourTransmissions') or []):
            if isinstance(prior, dict) and str(prior.get('commandId') or '') == cmd:
                return {'ok': True, 'idempotentReplay': True, 'transmission': deepcopy(prior)}

    unc = max(0.0, min(1.0, float(uncertainty)))
    transmission = {
        'id': tid,
        'layer': LAYER_BELIEF,
        'eventId': event_id,
        'fromActorId': from_actor_id,
        'toActorId': to_actor_id,
        'channel': str(channel or 'unspecified'),
        'transmittedAt': stamp,
        'deformation': str(deformation or '')[:400],
        'uncertainty': unc,
        'summary': str(summary or '')[:400],
        'knowsCauseClaim': bool(knows_cause),
        'knowsEffectsClaim': bool(knows_effects),
        'commandId': cmd,
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'rumour_transmission',
        'validationStatus': 'accepted',
    }
    rows = list(overlay.get('rumourTransmissions') or [])
    rows.append(transmission)
    overlay['rumourTransmissions'] = rows  # durable

    memory = {
        'id': stable_id('cmem', tid, to_actor_id, digest=f'{seed:x}'),
        'eventId': event_id,
        'layer': LAYER_BELIEF,
        'currency': CURRENCY_RUMOUR,
        'channel': transmission['channel'],
        'channelId': tid,
        'transmissionId': tid,
        'summary': transmission['summary'],
        'deformation': transmission['deformation'],
        'uncertainty': unc,
        'knowsCause': bool(knows_cause) and unc < 0.35,
        'knowsEffects': bool(knows_effects),
        'sourceActorId': from_actor_id,
        'recordedAt': stamp,
        'provenance': 'rumour_transmission',
    }
    _append_memory(overlay, character_id=to_actor_id, memory=memory)
    _apply_memories_to_state(state, to_actor_id, memory)
    return {'ok': True, 'transmission': transmission, 'memory': memory}


def trigger_local_society_event(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    cause: dict[str, Any],
    seed: int = 0,
    command_id: str = '',
    witness_ids: list[str] | None = None,
    present_ids: list[str] | None = None,
    reliable_source_ids: list[str] | None = None,
    occurred_at: str | None = None,
    event_place_ids: list[str] | None = None,
    auto_rumour: bool = True,
) -> dict[str, Any]:
    """Record a local event; witness knowledge requires presence or reliable source."""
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

    primary = communities[0]
    secondary = communities[1]
    env = doc.get('sharedEnvironment') or {}
    cause_resolution = resolve_cause_status(cause, state, world_doc)
    if not cause_resolution.get('kind'):
        return {'ok': False, 'reason': 'cause_required'}

    stamp = occurred_at or _utc()
    event_id = stable_id(
        'cevt', str(world_doc.get('worldId') or 'w'), cause_resolution['kind'], cmd or stamp,
        digest=f'{seed:x}',
    )

    places = list(event_place_ids or env.get('placeIds') or [])
    primary_members = list(primary.get('members') or [])
    secondary_members = list(secondary.get('members') or [])
    steward = next(
        (m for m in primary_members if m.get('position') != 'peripheral_member'),
        primary_members[0] if primary_members else {},
    )
    peripheral = next((m for m in primary_members if m.get('position') == 'peripheral_member'), None)
    other_keeper = next(
        (m for m in secondary_members if m.get('position') != 'peripheral_member'),
        secondary_members[0] if secondary_members else {},
    )

    claimed_witnesses = [str(x) for x in (witness_ids or []) if str(x)]
    reliable = {str(x) for x in (reliable_source_ids or []) if str(x)}
    present_set = None if present_ids is None else {str(x) for x in present_ids}

    # Validate direct witnesses: must be present (or listed present) OR reliable source.
    validated_witnesses: list[str] = []
    rejected_witnesses: list[dict[str, Any]] = []
    candidates = claimed_witnesses or (
        [str(steward.get('id') or '')] if steward and present_ids is None else []
    )
    # If caller passed explicit present_ids empty and no witness_ids → nobody saw it.
    if witness_ids is not None and not claimed_witnesses:
        candidates = []
    if present_ids is not None and witness_ids is None:
        candidates = [str(x) for x in present_ids if str(x)]

    for wid in candidates:
        if not wid:
            continue
        is_present = _is_present_for_event(
            state, doc, character_id=wid, event_place_ids=places, present_ids=present_ids,
        )
        is_reliable = wid in reliable
        if is_present or is_reliable:
            validated_witnesses.append(wid)
        else:
            rejected_witnesses.append({
                'characterId': wid,
                'reason': 'not_present_and_no_reliable_source',
            })

    memories: dict[str, list[dict[str, Any]]] = {}

    def _add(cid: str, mem: dict[str, Any]) -> None:
        _append_memory(overlay, character_id=cid, memory=mem)
        _apply_memories_to_state(state, cid, mem)
        memories.setdefault(cid, []).append(mem)

    for wid in validated_witnesses:
        is_present = _is_present_for_event(
            state, doc, character_id=wid, event_place_ids=places, present_ids=present_ids,
        )
        currency = CURRENCY_DIRECT if is_present else CURRENCY_RELIABLE
        # Direct/reliable witnesses know effects; cause knowledge follows verification honesty:
        # they may *believe* a cause even when unverified, but GM status stays separate.
        believes_cause = cause_resolution['status'] != CAUSE_DISPUTED or wid in reliable
        mem = {
            'id': stable_id('cmem', event_id, wid, currency, digest=f'{seed:x}'),
            'eventId': event_id,
            'layer': LAYER_BELIEF,
            'currency': currency,
            'summary': (
                f"{'Témoin direct' if currency == CURRENCY_DIRECT else 'Source fiable'} : "
                f"{cause_resolution['kind']} ({cause_resolution.get('ref') or 'sans réf.'}) "
                f"[{cause_resolution['status']}]"
            ),
            'knowsCause': bool(believes_cause),
            'knowsEffects': True,
            'causeStatusKnown': cause_resolution['status'] if currency == CURRENCY_RELIABLE else (
                cause_resolution['status'] if cause_resolution['status'] == CAUSE_VERIFIED else CAUSE_UNVERIFIED
            ),
            'uncertainty': 0.0 if currency == CURRENCY_DIRECT and cause_resolution['status'] == CAUSE_VERIFIED else (
                0.15 if currency == CURRENCY_DIRECT else 0.25
            ),
            'recordedAt': stamp,
            'provenance': currency,
            'present': is_present,
        }
        _add(wid, mem)

    practice_shift = {
        'id': stable_id('cshift', event_id, primary['practice']['id'], digest=f'{seed:x}'),
        'layer': LAYER_INSTITUTION,
        'practiceId': primary['practice']['id'],
        'institutionId': primary['institution']['id'],
        'communityId': primary['id'],
        'before': {'allocationRule': primary['practice'].get('allocationRule'), 'status': 'active'},
        'after': {
            'allocationRule': primary['practice'].get('allocationRule'),
            'status': (
                'suspended_pending_accord'
                if primary['organizationRegime'] == REGIME_COLLECTIVE
                else 'renegotiation_required'
            ),
        },
        'causedByEventId': event_id,
        'dependsOn': [event_id, primary['practice']['id']],
        'replaced': False,
        'validFrom': stamp,
        'validTo': None,
    }

    activity_effect = {
        'activityId': env.get('activityId') or '',
        'effect': 'disrupted',
        'reason': f"local_event:{cause_resolution['kind']}",
        'dependsOn': [event_id, env.get('id') or ''],
    }

    event = {
        'id': event_id,
        'layer': LAYER_EVENT,
        'kind': 'local_passage_disruption',
        'commandId': cmd,
        'occurredAt': stamp,
        'cause': {
            'kind': cause_resolution['kind'],
            'ref': cause_resolution.get('ref') or '',
            'detail': deepcopy(cause),
            'verificationStatus': cause_resolution['status'],
            'verificationReason': cause_resolution.get('reason'),
            'evidence': cause_resolution.get('evidence') or [],
            # Deprecated alias — always mirrors status == verified; do not set independently.
            'verifiable': cause_resolution['status'] == CAUSE_VERIFIED,
        },
        'effects': {
            'activity': activity_effect,
            'practiceShift': practice_shift,
            'communitiesTouched': [primary['id'], secondary['id']],
        },
        'placeIds': places,
        'witnessIds': validated_witnesses,
        'rejectedWitnessClaims': rejected_witnesses,
        'presentIds': list(present_ids) if present_ids is not None else None,
        'localSeed': _local_seed(event_id, base=seed),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'campaign_play',
        'validationStatus': 'accepted',
        'dependsOn': [env.get('id') or '', primary['practice']['id'], cause_resolution.get('ref') or ''],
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
    overlay['practiceShifts'] = shifts

    transmissions = []
    if auto_rumour and validated_witnesses:
        source = validated_witnesses[0]
        # Peripheral hears via oral channel from witness — not automatic omniscience.
        if peripheral and peripheral.get('id') and str(peripheral['id']) not in validated_witnesses:
            rum = transmit_rumour(
                state,
                event_id=event_id,
                from_actor_id=source,
                to_actor_id=str(peripheral['id']),
                channel=str(primary.get('knowledgeChannel') or 'oral_neighbour'),
                summary=(
                    f"A entendu parler d’un incident au passage ({cause_resolution['kind']}), "
                    f"sans en établir la cause."
                ),
                transmitted_at=stamp,
                deformation='cause_omitted',
                uncertainty=0.55,
                seed=seed,
                knows_cause=False,
                knows_effects=True,
                command_id=f'{cmd}:rumour:{peripheral["id"]}' if cmd else '',
            )
            transmissions.append(rum.get('transmission'))
        if other_keeper and other_keeper.get('id') and str(other_keeper['id']) not in validated_witnesses:
            rum = transmit_rumour(
                state,
                event_id=event_id,
                from_actor_id=str(peripheral['id']) if peripheral and peripheral.get('id') else source,
                to_actor_id=str(other_keeper['id']),
                channel='cross_community_oral',
                summary=(
                    'Les voisins du passage ont changé leurs tours ; '
                    'les termes contractuels restent les nôtres.'
                ),
                transmitted_at=stamp,
                deformation='effects_generalised_cause_unknown',
                uncertainty=0.7,
                seed=seed + 1,
                knows_cause=False,
                knows_effects=False,
                command_id=f'{cmd}:rumour:{other_keeper["id"]}' if cmd else '',
            )
            transmissions.append(rum.get('transmission'))

    return {
        'ok': True,
        'event': event,
        'causeResolution': cause_resolution,
        'memories': memories,
        'rumourTransmissions': transmissions,
        'writtenTo': 'campaignContinuity.populationOverlays.causalSocieties.historicalJournal',
        'idempotentReplay': False,
    }


def replace_community_practice(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    community_id: str,
    new_allocation_rule: str,
    seed: int = 0,
    command_id: str = '',
) -> dict[str, Any]:
    """Replace a practice; historical events and prior shifts remain in the journal."""
    doc = causal_societies_document(world_doc) or {}
    overlay = _campaign_societies_overlay(state)
    com = next((c for c in (doc.get('communities') or []) if isinstance(c, dict) and c.get('id') == community_id), None)
    if not com:
        return {'ok': False, 'reason': 'community_not_found'}
    journal_before = len(overlay.get('historicalJournal') or [])
    stamp = _utc()
    old_practice = deepcopy(com.get('practice') or {})
    new_practice_id = stable_id('cprac', community_id, new_allocation_rule, digest=f'{seed:x}-repl')
    shift = {
        'id': stable_id('cshift', community_id, new_practice_id, digest=f'{seed:x}'),
        'layer': LAYER_INSTITUTION,
        'practiceId': new_practice_id,
        'replacedPracticeId': old_practice.get('id'),
        'institutionId': (com.get('institution') or {}).get('id'),
        'communityId': community_id,
        'before': {'allocationRule': old_practice.get('allocationRule'), 'status': 'active'},
        'after': {'allocationRule': new_allocation_rule, 'status': 'active'},
        'replaced': True,
        'commandId': str(command_id or ''),
        'validFrom': stamp,
        'validTo': None,
        'dependsOn': [old_practice.get('id') or ''],
    }
    # Close prior open shifts for this practice without deleting them.
    for prior in list(overlay.get('practiceShifts') or []):
        if isinstance(prior, dict) and prior.get('practiceId') == old_practice.get('id') and not prior.get('validTo'):
            prior['validTo'] = stamp
            prior['replaced'] = True
    shifts = list(overlay.get('practiceShifts') or [])
    shifts.append(shift)
    overlay['practiceShifts'] = shifts
    assert len(overlay.get('historicalJournal') or []) == journal_before
    return {
        'ok': True,
        'practiceShift': shift,
        'historicalJournalCount': journal_before,
        'writtenTo': 'campaignContinuity.populationOverlays.causalSocieties.practiceShifts',
    }


def mark_character_departure(
    state: dict[str, Any],
    *,
    character_id: str,
    left_at: str | None = None,
    command_id: str = '',
) -> dict[str, Any]:
    """Character leaves the region; their memories and the historical journal remain."""
    overlay = _campaign_societies_overlay(state)
    stamp = left_at or _utc()
    cmd = str(command_id or '').strip()
    if cmd:
        for prior in list(overlay.get('departures') or []):
            if isinstance(prior, dict) and str(prior.get('commandId') or '') == cmd:
                return {'ok': True, 'idempotentReplay': True, 'departure': deepcopy(prior)}
    memories = list((overlay.get('knowledgeByActor') or {}).get(str(character_id)) or [])
    journal_count = len(overlay.get('historicalJournal') or [])
    departure = {
        'characterId': character_id,
        'leftAt': stamp,
        'commandId': cmd,
        'memoriesRetained': len(memories),
        'historicalJournalCount': journal_count,
    }
    deps = list(overlay.get('departures') or [])
    deps.append(departure)
    overlay['departures'] = deps
    # Mark actor row but keep societyMemories.
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    for bucket in ('npcs', 'humans', 'aiPlayers'):
        for row in (actors.get(bucket) or []):
            if isinstance(row, dict) and str(row.get('id') or '') == str(character_id or ''):
                row['regionStatus'] = 'departed'
                row['departedAt'] = stamp
                row.setdefault('societyMemories', list(row.get('societyMemories') or []))
    return {
        'ok': True,
        'departure': departure,
        'memories': memories,
        'historicalJournalCount': journal_count,
    }


def inhabitant_memories(
    state: dict[str, Any],
    *,
    character_id: str,
    event_id: str = '',
) -> list[dict[str, Any]]:
    overlay = _campaign_societies_overlay(state)
    rows = list((overlay.get('knowledgeByActor') or {}).get(str(character_id)) or [])
    if event_id:
        rows = [r for r in rows if isinstance(r, dict) and str(r.get('eventId') or '') == str(event_id)]
    if rows:
        return [deepcopy(r) for r in rows if isinstance(r, dict)]
    # Fallback actor list
    actors = state.get('actors') if isinstance(state.get('actors'), dict) else {}
    for bucket in ('npcs', 'humans', 'aiPlayers'):
        for row in (actors.get(bucket) or []):
            if isinstance(row, dict) and str(row.get('id') or '') == str(character_id or ''):
                mem = list(row.get('societyMemories') or [])
                if event_id:
                    mem = [m for m in mem if isinstance(m, dict) and str(m.get('eventId') or '') == str(event_id)]
                return [deepcopy(m) for m in mem if isinstance(m, dict)]
    return []


def inhabitant_event_knowledge(
    state: dict[str, Any],
    *,
    character_id: str,
    event_id: str = '',
) -> dict[str, Any]:
    """Aggregate view over memories for one event (or latest if unspecified)."""
    memories = inhabitant_memories(state, character_id=character_id, event_id=event_id)
    if not memories:
        return {
            'ok': True,
            'characterId': character_id,
            'knowsEvent': False,
            'knowsCause': False,
            'knowsEffects': False,
            'currency': CURRENCY_NONE,
            'summary': '',
            'layer': LAYER_BELIEF,
            'memories': [],
        }
    # Prefer highest-quality currency.
    rank = {CURRENCY_DIRECT: 3, CURRENCY_RELIABLE: 2, CURRENCY_RUMOUR: 1, CURRENCY_NONE: 0}
    best = max(memories, key=lambda m: (rank.get(str(m.get('currency') or ''), 0), str(m.get('recordedAt') or '')))
    return {
        'ok': True,
        'characterId': character_id,
        'knowsEvent': True,
        'knowsCause': any(bool(m.get('knowsCause')) for m in memories),
        'knowsEffects': any(bool(m.get('knowsEffects')) for m in memories),
        'currency': best.get('currency'),
        'summary': best.get('summary'),
        'eventId': best.get('eventId'),
        'layer': LAYER_BELIEF,
        'uncertainty': best.get('uncertainty'),
        'memories': memories,
        'memoryCount': len(memories),
    }


def project_society_knowledge_for_reader(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    character_id: str = '',
    viewer_actor_id: str = '',
    viewer_role: str = '',
    include_gm_secrets: bool = False,
    event_id: str = '',
) -> dict[str, Any]:
    """Filter society memories by reader rights (GM vs self vs other player)."""
    gm_roles = {'gm', 'gm_presenter', 'operator', 'creative_critique', 'campaign_architect', 'world_foundry'}
    is_gm = bool(include_gm_secrets) or str(viewer_role or '').strip().casefold() in gm_roles
    is_self = bool(viewer_actor_id) and str(viewer_actor_id) == str(character_id or '')

    overlay = _campaign_societies_overlay(state)
    journal = list(overlay.get('historicalJournal') or [])
    if event_id:
        journal = [e for e in journal if isinstance(e, dict) and e.get('id') == event_id]

    if is_gm:
        return {
            'ok': True,
            'authorization': 'gm_role',
            'reader': 'gm',
            'events': deepcopy(journal),
            'knowledgeByActor': deepcopy(overlay.get('knowledgeByActor') or {}),
            'rumourTransmissions': deepcopy(overlay.get('rumourTransmissions') or []),
            'practiceShifts': deepcopy(overlay.get('practiceShifts') or []),
            'characterMemories': inhabitant_memories(state, character_id=character_id, event_id=event_id) if character_id else None,
        }

    if character_id and is_self:
        mem = inhabitant_memories(state, character_id=character_id, event_id=event_id)
        # Player/self: belief layer only — no cause verificationStatus from journal.
        public_events = []
        for e in journal:
            if not isinstance(e, dict):
                continue
            if any(str(m.get('eventId') or '') == str(e.get('id') or '') for m in mem):
                public_events.append({
                    'id': e.get('id'),
                    'occurredAt': e.get('occurredAt'),
                    'kind': e.get('kind'),
                    'knownVia': 'own_memory',
                })
        return {
            'ok': True,
            'authorization': 'self',
            'reader': 'character',
            'characterId': character_id,
            'memories': mem,
            'events': public_events,
            'rumourTransmissions': [
                deepcopy(t) for t in (overlay.get('rumourTransmissions') or [])
                if isinstance(t, dict) and str(t.get('toActorId') or '') == str(character_id)
            ],
        }

    # Other players / unauthorized: no private memories.
    return {
        'ok': True,
        'authorization': 'denied',
        'reader': 'other',
        'characterId': character_id,
        'memories': [],
        'events': [],
        'note': 'society memories are not disclosed without self or gm authorization',
    }


def society_knowledge_prompt_frame(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    character_id: str = '',
    viewer_role: str = 'gm',
    max_memories: int = 6,
) -> str:
    """Text frame so GM/NPC prompts actually consume individual society knowledge."""
    proj = project_society_knowledge_for_reader(
        state, world_doc,
        character_id=character_id,
        viewer_actor_id=character_id if viewer_role == 'self' else '',
        viewer_role=viewer_role,
        include_gm_secrets=(viewer_role in {'gm', 'gm_presenter', 'operator'}),
    )
    lines = ['[causal_societies knowledge]']
    if proj.get('authorization') == 'denied':
        lines.append('No authorized society memories for this reader.')
        return '\n'.join(lines)
    if proj.get('reader') == 'gm':
        for e in (proj.get('events') or [])[:max_memories]:
            if not isinstance(e, dict):
                continue
            cause = e.get('cause') or {}
            lines.append(
                f"EVENT {e.get('id')}: {e.get('kind')} @ {e.get('occurredAt')} "
                f"cause={cause.get('kind')} status={cause.get('verificationStatus')} "
                f"witnesses={e.get('witnessIds')}"
            )
        kb = proj.get('knowledgeByActor') or {}
        for aid, mems in list(kb.items())[:8]:
            for m in (mems or [])[:2]:
                if isinstance(m, dict):
                    lines.append(
                        f"MEM {aid}: currency={m.get('currency')} unc={m.get('uncertainty')} "
                        f"cause={m.get('knowsCause')} :: {m.get('summary')}"
                    )
    else:
        for m in (proj.get('memories') or [])[:max_memories]:
            if isinstance(m, dict):
                lines.append(
                    f"I recall ({m.get('currency')}, unc={m.get('uncertainty')}): {m.get('summary')}"
                )
        if not proj.get('memories'):
            lines.append('I have no retained memory of a local society event.')
    return '\n'.join(lines)


def ask_inhabitant_about_event(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    character_id: str,
    text: str = '',
    actor_id: str = '',
    command_id: str = '',
    event_id: str = '',
) -> dict[str, Any]:
    """Player interrogates an inhabitant; answer reflects their belief memories only."""
    knowledge = inhabitant_event_knowledge(state, character_id=character_id, event_id=event_id)
    # NPC prompt consumption check — frame must mention memory when present.
    npc_frame = society_knowledge_prompt_frame(
        state, world_doc, character_id=character_id, viewer_role='self', max_memories=4,
    )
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
    elif knowledge.get('currency') in {CURRENCY_DIRECT, CURRENCY_RELIABLE} and knowledge.get('knowsCause'):
        answer = f"{name} ({knowledge.get('currency')}) : {knowledge.get('summary')}"
        outcome = 'full_witness'
    elif knowledge.get('knowsEffects'):
        answer = f"{name} (échos partiels) : {knowledge.get('summary')}"
        outcome = 'partial_rumour'
    else:
        answer = f"{name} : {knowledge.get('summary')}"
        outcome = 'distant_rumour'
    timeline_event = None
    if knowledge.get('knowsEvent'):
        timeline_event = unify_society_ask_into_temporal_memory(
            state,
            character_id=character_id,
            knowledge=knowledge if isinstance(knowledge, dict) else {},
            command_id=str(command_id or ''),
        )
    return {
        'ok': True,
        'kind': 'society_ask_event',
        'outcome': outcome,
        'characterId': character_id,
        'characterName': name,
        'answer': answer,
        'knowledge': knowledge,
        'npcPromptFrame': npc_frame,
        'npcFrameUsesMemory': bool(knowledge.get('knowsEvent')) and (
            str(knowledge.get('summary') or '')[:40] in npc_frame
            or 'I recall' in npc_frame
        ),
        'temporalMemoryEventId': (timeline_event or {}).get('id') if isinstance(timeline_event, dict) else None,
        'actorId': actor_id,
        'requestText': text,
        'commandId': str(command_id or ''),
        'layer': LAYER_BELIEF,
        'writtenTo': 'campaignContinuity.populationOverlays.causalSocieties.knowledgeByActor',
    }


def _actor_position_in_community(com: dict[str, Any], actor_id: str) -> str | None:
    aid = str(actor_id or '')
    if not aid:
        return None
    for m in com.get('members') or []:
        if isinstance(m, dict) and str(m.get('id') or '') == aid:
            return str(m.get('position') or '') or None
    return None


def apply_initiative_institutional_effect(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    community: dict[str, Any],
    matched: dict[str, Any] | None,
    actor_id: str,
    initiative_id: str,
    seed: int = 0,
    command_id: str = '',
) -> dict[str, Any]:
    """Rewrite practice/access from a matched affordance when position allows."""
    overlay = _campaign_societies_overlay(state)
    if not matched:
        return {
            'applied': False,
            'reason': 'no_matched_affordance',
            'accessModifier': None,
            'practiceShift': None,
        }
    required = matched.get('requiresPosition')
    position = _actor_position_in_community(community, actor_id)
    if required and position != required:
        return {
            'applied': False,
            'reason': 'position_refused',
            'requiredPosition': required,
            'actorPosition': position,
            'accessModifier': None,
            'practiceShift': None,
        }

    effect_spec = community.get('initiativeEffect') or _regime_bundle(
        str(community.get('organizationRegime') or REGIME_CONTRACTUAL)
    ).get('initiativeEffect') or {}
    stamp = _utc()
    practice = community.get('practice') or {}
    after_rule = effect_spec.get('allocationRule') or practice.get('allocationRule')
    after_status = effect_spec.get('practiceStatus') or 'initiative_applied'
    access_mod = effect_spec.get('accessModifier') or 'access_pending'
    shift = {
        'id': stable_id('cshift', initiative_id, practice.get('id') or 'p', digest=f'{seed:x}'),
        'layer': LAYER_INSTITUTION,
        'kind': 'initiative_effect',
        'practiceId': practice.get('id'),
        'institutionId': (community.get('institution') or {}).get('id'),
        'communityId': community.get('id'),
        'initiativeId': initiative_id,
        'before': {
            'allocationRule': practice.get('allocationRule'),
            'status': 'active',
            'accessModifier': None,
        },
        'after': {
            'allocationRule': after_rule,
            'status': after_status,
            'accessModifier': access_mod,
        },
        'causedByInitiativeId': initiative_id,
        'matchedAffordanceId': matched.get('id'),
        'matchedVerb': matched.get('verb'),
        'commandId': str(command_id or ''),
        'replaced': False,
        'validFrom': stamp,
        'validTo': None,
        'dependsOn': [initiative_id, practice.get('id') or ''],
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'campaign_play',
        'validationStatus': 'accepted',
    }
    shifts = list(overlay.get('practiceShifts') or [])
    shifts.append(shift)
    overlay['practiceShifts'] = shifts
    # Durable access rewrite visible to GM/player traces (campaign overlay).
    access_rows = list(overlay.get('accessModifiers') or [])
    access_rows.append({
        'id': stable_id('cacc', initiative_id, access_mod, digest=f'{seed:x}'),
        'communityId': community.get('id'),
        'modifier': access_mod,
        'initiativeId': initiative_id,
        'practiceShiftId': shift['id'],
        'validFrom': stamp,
        'validTo': None,
    })
    overlay['accessModifiers'] = access_rows
    return {
        'applied': True,
        'reason': 'position_ok',
        'requiredPosition': required,
        'actorPosition': position,
        'accessModifier': access_mod,
        'practiceShift': shift,
        'writtenTo': 'campaignContinuity.populationOverlays.causalSocieties.practiceShifts',
    }


def resolve_member_autonomous_decision(
    state: dict[str, Any], world_doc: dict[str, Any], *,
    actor_id: str, place_id: str, at_minute: int,
    agenda: str = '', seed: int = 0,
) -> dict[str, Any] | None:
    """Resolve a bounded institutional choice from an accepted member's own duties.

    No name matching, no authority inferred from a title, no fabricated resources.
    A routine that only observes or consults must not rewrite a practice.
    """
    doc = causal_societies_document(world_doc) or {}
    if not doc.get('ready') or not actor_id or not place_id:
        return None
    community = next((c for c in doc.get('communities') or []
                      if isinstance(c, dict) and str(c.get('placeId') or '') == place_id
                      and _actor_position_in_community(c, actor_id)), None)
    if community is None:
        return None
    member = next(m for m in community['members'] if str(m.get('id') or '') == actor_id)
    cmd = f"npc-duty:{actor_id}:{community['id']}:{int(at_minute)}"
    overlay = _campaign_societies_overlay(state)
    decisions = overlay.setdefault('npcDecisions', [])
    prior = next((row for row in decisions if row.get('commandId') == cmd), None)
    if prior:
        return deepcopy(prior)
    practice = community.get('practice') or {}
    position = _actor_position_in_community(community, actor_id)
    # The accepted member profile supplies both the motive and the feasible verbs.
    routines = {str(r.get('verb') or '') for r in member.get('routines') or []
                if isinstance(r, dict) and r.get('practiceId') == practice.get('id')}
    eligible = [a for a in community.get('actionAffordances') or []
                if isinstance(a, dict) and a.get('requiresPosition') == position
                and a.get('verb') in routines and position
                and a.get('verb') != 'consult_local_knowledge']
    spec = community.get('initiativeEffect') or {}
    last = next((row for row in reversed(overlay.get('practiceShifts') or [])
                 if row.get('practiceId') == practice.get('id') and not row.get('replaced')), {})
    before = last.get('after') or {'status': 'active', 'allocationRule': practice.get('allocationRule')}
    target = {'status': spec.get('practiceStatus'), 'allocationRule': spec.get('allocationRule') or practice.get('allocationRule'),
              'accessModifier': spec.get('accessModifier')}
    motive = str(member.get('personalObjective') or agenda or practice.get('label') or '')[:400]
    decision = {
        'id': stable_id('npcdecision', actor_id, cmd, digest=f'{seed:x}'),
        'commandId': cmd, 'actorId': actor_id, 'communityId': community['id'],
        'placeId': place_id, 'atMinute': int(at_minute), 'motive': motive,
        'position': position, 'practiceId': practice.get('id'), 'before': deepcopy(before),
        'status': 'deferred', 'reason': 'no_authorized_routine', 'effectApplied': False,
        'visibility': 'gm_only',
    }
    if eligible and motive and all(target.values()):
        matched = eligible[0]
        decision['affordanceId'] = matched.get('id')
        decision['verb'] = matched.get('verb')
        if all(before.get(k) == v for k, v in target.items()):
            decision.update(status='maintained', reason='practice_already_matches_duty')
        else:
            effect = apply_initiative_institutional_effect(
                state, world_doc, community=community, matched=matched,
                actor_id=actor_id, initiative_id=decision['id'], seed=seed, command_id=cmd,
            )
            if effect.get('applied'):
                shift = effect['practiceShift']
                shift['before'] = deepcopy(before)
                decision.update(status='applied', reason='authorized_duty',
                                effectApplied=True, practiceShiftId=shift['id'],
                                after=deepcopy(shift['after']))
            else:
                decision['reason'] = effect.get('reason') or 'refused'
    decisions.append(deepcopy(decision))
    return decision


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
    """Player initiative not prescribed by a scenario — may rewrite practice/access."""
    doc = causal_societies_document(world_doc) or {}
    communities = [c for c in (doc.get('communities') or []) if isinstance(c, dict)]
    com = None
    if community_id:
        com = next((c for c in communities if c.get('id') == community_id), None)
    if com is None and communities:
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
    overlay.setdefault('accessModifiers', [])
    cmd = str(command_id or '').strip()
    if cmd:
        for prior in list(overlay.get('initiatives') or []):
            if isinstance(prior, dict) and str(prior.get('commandId') or '') == cmd:
                return {
                    'ok': True,
                    'idempotentReplay': True,
                    'initiative': deepcopy(prior),
                    'effect': deepcopy(prior.get('effect') or {}),
                }

    matched = None
    low = _norm(text)
    for aff in (com or {}).get('actionAffordances') or []:
        if not isinstance(aff, dict):
            continue
        label = _norm(aff.get('label'))
        verb = _norm(aff.get('verb')).replace('_', ' ')
        label_stem = (
            label.replace('proposer ', 'propose ')
            .replace('convoquer ', 'convoque ')
            .replace('exiger ', 'exige ')
            .replace('parrainer ', 'parraine ')
        )
        if (
            (label and label in low)
            or (label_stem and label_stem in low)
            or (verb and verb in low)
            or ('tour de garde' in label and 'tour de garde' in low)
            or ('contrat de passage' in label and 'contrat de passage' in low)
            or ('conseil de maisonnée' in label and 'maisonnée' in low)
            or ('household counsel' in label and 'household' in low)
        ):
            matched = aff
            break

    initiative_id = stable_id(
        'cinit', str(world_doc.get('worldId') or 'w'), cmd or text[:24], digest=f'{seed:x}',
    )
    effect = apply_initiative_institutional_effect(
        state, world_doc,
        community=com or {},
        matched=matched,
        actor_id=actor_id,
        initiative_id=initiative_id,
        seed=seed,
        command_id=cmd,
    )

    initiative = {
        'id': initiative_id,
        'layer': LAYER_INSTITUTION,
        'kind': 'player_initiative',
        'text': str(text or '')[:400],
        'actorId': actor_id,
        'communityId': (com or {}).get('id'),
        'organizationRegime': (com or {}).get('organizationRegime'),
        'matchedAffordanceId': (matched or {}).get('id'),
        'matchedVerb': (matched or {}).get('verb'),
        'effectApplied': bool(effect.get('applied')),
        'effectReason': effect.get('reason'),
        'effect': {
            'applied': bool(effect.get('applied')),
            'reason': effect.get('reason'),
            'accessModifier': effect.get('accessModifier'),
            'practiceShiftId': (effect.get('practiceShift') or {}).get('id'),
            'requiredPosition': effect.get('requiredPosition'),
            'actorPosition': effect.get('actorPosition'),
        },
        'scenarioPrescribed': False,
        'commandId': cmd,
        'occurredAt': _utc(),
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'campaign_play',
        'validationStatus': 'accepted',
        'dependsOn': [(com or {}).get('id') or '', (matched or {}).get('id') or ''],
        'provider': SIMULATED_PROVIDER,
    }
    initiatives = list(overlay.get('initiatives') or [])
    initiatives.append(initiative)
    overlay['initiatives'] = initiatives
    return {
        'ok': True,
        'initiative': initiative,
        'effect': effect,
        'communityId': (com or {}).get('id'),
        'organizationRegime': (com or {}).get('organizationRegime'),
        'writtenTo': 'campaignContinuity.populationOverlays.causalSocieties.initiatives',
    }


def present_situation_trace(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    viewer_role: str = 'gm',
) -> dict[str, Any]:
    """GM can explain the present by walking milieu → event → practice shift → beliefs."""
    chain = explain_society_chain(world_doc)
    proj = project_society_knowledge_for_reader(
        state, world_doc, viewer_role=viewer_role, include_gm_secrets=(viewer_role == 'gm'),
    )
    overlay = ((state.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalSocieties') or {}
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
            for e in (proj.get('events') or []) if isinstance(e, dict)
        ],
        'practiceShifts': list(overlay.get('practiceShifts') or []),
        'knowledgeByActor': deepcopy(overlay.get('knowledgeByActor') or {}),
        'rumourTransmissions': list(overlay.get('rumourTransmissions') or []),
        'initiatives': list(overlay.get('initiatives') or []),
        'gmPromptFrame': society_knowledge_prompt_frame(state, world_doc, viewer_role='gm'),
        'authorization': proj.get('authorization'),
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
        'decisionAxes': [
            (c.get('socialComposition') or {}).get('decision')
            for c in (doc.get('communities') or []) if isinstance(c, dict)
        ],
        'baselineEventCount': len(doc.get('historicalEvents') or []),
        'structurallyDistinct': societies_differ_structurally(doc),
        'relationLayers': sorted({
            str(r.get('layer') or '')
            for r in (doc.get('relations') or []) if isinstance(r, dict)
        }),
    }


def seed_baseline_society_history(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
    event_count: int = 3,
) -> dict[str, Any]:
    """Seed 2–4 dated world-baseline events with material traces and divergent readings.

    Writes only on the reusable world document — campaigns keep separate journals.
    Never invents king/war/crisis; uses milieu strain + practice adjustment.
    """
    out = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    doc = causal_societies_document(out)
    if not isinstance(doc, dict) or not doc.get('ready'):
        return out
    existing = [e for e in (doc.get('historicalEvents') or []) if isinstance(e, dict)]
    if existing:
        return out

    communities = [c for c in (doc.get('communities') or []) if isinstance(c, dict)]
    env = doc.get('sharedEnvironment') or {}
    world_id = str(out.get('worldId') or 'world')
    n = max(2, min(4, int(event_count or 3)))
    templates = [
        {
            'kind': 'resource_strain_notice',
            'materialTrace': 'worn_crossing_mark',
            'causeKind': 'resource_pressure',
        },
        {
            'kind': 'practice_adjustment',
            'materialTrace': 'relocated_duty_token',
            'causeKind': 'usage_drift',
        },
        {
            'kind': 'shared_access_accord',
            'materialTrace': 'oral_accord_token',
            'causeKind': 'local_accord',
        },
        {
            'kind': 'knowledge_channel_shift',
            'materialTrace': 'witness_list_update',
            'causeKind': 'channel_change',
        },
    ]
    events: list[dict[str, Any]] = []
    for i in range(n):
        tmpl = templates[i % len(templates)]
        year_offset = (n - i) * 3 + (_local_seed(world_id, tmpl['kind'], base=seed) % 3)
        dated = f'Y-{year_offset:02d}-03-{(i % 27) + 1:02d}'
        eid = stable_id('cbev', world_id, tmpl['kind'], digest=f'{seed:x}-{i}')
        primary = communities[i % len(communities)] if communities else {}
        secondary = communities[(i + 1) % len(communities)] if len(communities) > 1 else primary
        interpretations = []
        for com in communities[:3]:
            regime = str(com.get('organizationRegime') or '')
            if regime == REGIME_COLLECTIVE:
                reading = 'L’assemblée a réparti le fardeau ; la cause reste locale.'
            elif regime == REGIME_KINSHIP:
                reading = 'La maisonnée retient une dette de devoir, pas une hostilité.'
            else:
                reading = 'Les termes ont bougé ; chacun garde sa lecture contractuelle.'
            interpretations.append({
                'communityId': com.get('id'),
                'organizationRegime': regime,
                'layer': LAYER_BELIEF,
                'summary': reading,
                'agreesWithCause': regime != REGIME_CONTRACTUAL or i % 2 == 0,
            })
        # Ensure at least one divergent pair when ≥2 communities.
        if len(interpretations) >= 2:
            interpretations[0]['agreesWithCause'] = True
            interpretations[1]['agreesWithCause'] = False
            interpretations[1]['summary'] = (
                interpretations[1]['summary'] + ' Lecture divergente sur la cause.'
            )
        events.append({
            'id': eid,
            'layer': LAYER_EVENT,
            'kind': tmpl['kind'],
            'dated': dated,
            'scope': 'world_baseline',
            'cause': {
                'kind': tmpl['causeKind'],
                'verificationStatus': CAUSE_UNVERIFIED,
                'ref': env.get('resourceId') or '',
            },
            'materialTrace': {
                'kind': tmpl['materialTrace'],
                'placeId': primary.get('placeId'),
                'dependsOn': [env.get('id') or '', env.get('resourceId') or ''],
            },
            'effects': {
                'communitiesTouched': [primary.get('id'), secondary.get('id')],
                'practiceHint': (primary.get('practice') or {}).get('allocationRule'),
            },
            'interpretations': interpretations,
            'localSeed': _local_seed(eid, base=seed),
            'producerVersion': CAUSAL_SOCIETIES_VERSION,
            'provenance': 'procedural_baseline',
            'validationStatus': 'accepted',
            'provider': SIMULATED_PROVIDER,
            'campaignIsolated': True,
        })

    doc['historicalEvents'] = events
    doc['baselineHistorySeeded'] = True
    out['causalSocieties'] = doc
    return out


def build_wf3_bench(*, profile: str, seed: int, language: str = 'fr') -> dict[str, Any]:
    """WF3 benches: A fantasy non-feudal, B kinship-heavy, C habitat, E mixed compose."""
    from branch_demo.causal_geography import (
        INFRA_EXISTING,
        INFRA_PROPOSED,
        build_causal_geography_network,
        seed_baseline_geography_event,
    )
    from branch_demo.world_hierarchy import prepare_global_structure

    if profile in {'A', 'fantasy_non_feudal'}:
        places = [
            {
                'id': stable_id('place', 'wf3a', 'a', digest=f'{seed:x}'),
                'name': 'Rive Assemblée',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'medium',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_EXISTING},
            },
            {
                'id': stable_id('place', 'wf3a', 'b', digest=f'{seed+1:x}'),
                'name': 'Gué des Contrats',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'medium',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_EXISTING},
            },
            {
                'id': stable_id('place', 'wf3a', 'c', digest=f'{seed+2:x}'),
                'name': 'Maisonnée des Berges',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'low',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_PROPOSED},
            },
        ]
        regimes = [REGIME_COLLECTIVE, REGIME_CONTRACTUAL, REGIME_KINSHIP]
        title = 'Banc WF3 A — fantasy non féodal'
        milieu = {'physicalEnvironment': 'terrestrial_breathable'}
    elif profile in {'B', 'kinship_line'}:
        places = [
            {
                'id': stable_id('place', 'wf3b', 'a', digest=f'{seed:x}'),
                'name': 'Foyer Amont',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'low',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_EXISTING},
            },
            {
                'id': stable_id('place', 'wf3b', 'b', digest=f'{seed+1:x}'),
                'name': 'Foyer Aval',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'low',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_EXISTING},
            },
        ]
        regimes = [REGIME_KINSHIP, REGIME_COLLECTIVE]
        title = 'Banc WF3 B — parentèle'
        milieu = {'physicalEnvironment': 'terrestrial_breathable'}
    elif profile in {'C', 'habitat_artificial'}:
        places = [
            {
                'id': stable_id('place', 'wf3c', 'h1', digest=f'{seed:x}'),
                'name': 'Module Clan',
                'kind': 'volume',
                'physicalEnvironment': 'pressurized_habitat',
                'pressureStatus': 'differential',
                'crossingInfrastructure': {'kind': 'airlock_or_dock', 'existence': INFRA_EXISTING},
            },
            {
                'id': stable_id('place', 'wf3c', 'h2', digest=f'{seed+1:x}'),
                'name': 'Sas Contractuel',
                'kind': 'volume',
                'physicalEnvironment': 'pressurized_habitat',
                'pressureStatus': 'differential',
                'crossingInfrastructure': {'kind': 'airlock_or_dock', 'existence': INFRA_EXISTING},
            },
            {
                'id': stable_id('place', 'wf3c', 'h3', digest=f'{seed+2:x}'),
                'name': 'Dock Collectif',
                'kind': 'volume',
                'physicalEnvironment': 'pressurized_habitat',
                'pressureStatus': 'nominal',
                'crossingInfrastructure': {'kind': 'airlock_or_dock', 'existence': INFRA_EXISTING},
            },
        ]
        regimes = [REGIME_KINSHIP, REGIME_CONTRACTUAL, REGIME_COLLECTIVE]
        title = 'Banc WF3 C — habitat artificiel'
        milieu = {'physicalEnvironment': 'orbital_habitat'}
    elif profile in {'E', 'mixed_compose'}:
        places = [
            {
                'id': stable_id('place', 'wf3e', 'a', digest=f'{seed:x}'),
                'name': 'Carrefour Mixte',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'medium',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_EXISTING},
            },
            {
                'id': stable_id('place', 'wf3e', 'b', digest=f'{seed+1:x}'),
                'name': 'Atelier Partagé',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'medium',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_EXISTING},
            },
            {
                'id': stable_id('place', 'wf3e', 'c', digest=f'{seed+2:x}'),
                'name': 'Cour Parentèle',
                'kind': 'settlement',
                'physicalEnvironment': 'terrestrial_breathable',
                'waterLevel': 'low',
                'hydrology': {'present': True},
                'crossingInfrastructure': {'kind': 'ford_or_ferry', 'existence': INFRA_PROPOSED},
            },
        ]
        regimes = [REGIME_CONTRACTUAL, REGIME_COLLECTIVE, REGIME_KINSHIP]
        title = 'Banc WF3 E — composition mixte'
        milieu = {'physicalEnvironment': 'terrestrial_breathable'}
    else:
        raise ValueError(f'unknown wf3 profile {profile}')

    world: dict[str, Any] = {
        'worldId': stable_id('world', 'wf3', profile, digest=f'{seed:x}'),
        'title': title,
        'places': places,
        'institutions': [],
        'characters': [],
        'constraints': {},
        'milieuFacts': milieu,
        'categories': {},
        'playableRegion': {
            'ready': True,
            'link': {'fromPlaceId': places[0]['id'], 'toPlaceId': places[1]['id']},
        },
    }
    world = prepare_global_structure(world, seed=seed, force=True)
    if len(places) >= 3:
        world = build_causal_geography_network(world, seed=seed, force=True)
        world = seed_baseline_geography_event(world, seed=seed)
    world = build_causal_societies(
        world, seed=seed, force=True, language=language, regimes=regimes,
    )
    world = seed_baseline_society_history(world, seed=seed, event_count=3)
    return world


def society_history_signature(world_doc: dict[str, Any]) -> dict[str, Any]:
    doc = causal_societies_document(world_doc) or {}
    events = [e for e in (doc.get('historicalEvents') or []) if isinstance(e, dict)]
    return {
        'ready': bool(doc.get('ready')),
        'regimes': [
            c.get('organizationRegime')
            for c in (doc.get('communities') or []) if isinstance(c, dict)
        ],
        'eventCount': len(events),
        'eventKinds': [e.get('kind') for e in events],
        'materialTraces': [
            (e.get('materialTrace') or {}).get('kind') for e in events
        ],
        'divergentInterpretations': any(
            len({bool(i.get('agreesWithCause')) for i in (e.get('interpretations') or []) if isinstance(i, dict)}) > 1
            for e in events
        ),
        'campaignIsolated': all(bool(e.get('campaignIsolated')) for e in events) if events else False,
    }


def attach_society_member_profiles(
    world_doc: dict[str, Any],
    *,
    seed: int = 0,
    language: str = 'fr',
) -> dict[str, Any]:
    """Minimal biography + practice-tied routines on society members (WF4)."""
    out = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    doc = causal_societies_document(out)
    if not isinstance(doc, dict) or not doc.get('ready'):
        return out
    french = str(language).lower().startswith('fr')
    for com in doc.get('communities') or []:
        if not isinstance(com, dict):
            continue
        practice = com.get('practice') or {}
        practice_id = str(practice.get('id') or '')
        regime = str(com.get('organizationRegime') or '')
        for m in com.get('members') or []:
            if not isinstance(m, dict) or m.get('routines'):
                continue
            position = str(m.get('position') or '')
            if french:
                bio = (
                    f"{m.get('name')} tient la charge « {position} » dans {com.get('label')} ; "
                    f"sa journée suit la pratique {practice.get('label') or practice_id}."
                )
            else:
                bio = (
                    f"{m.get('name')} holds « {position} » in {com.get('label')}; "
                    f"the day follows practice {practice.get('label') or practice_id}."
                )
            slots = (
                [
                    {'slot': 'dawn', 'verb': 'inspect_passage', 'practiceId': practice_id},
                    {'slot': 'day', 'verb': str((com.get('actionAffordances') or [{}])[0].get('verb') or 'deliberate'), 'practiceId': practice_id},
                    {'slot': 'dusk', 'verb': 'handoff_duty', 'practiceId': practice_id},
                ]
                if position != 'peripheral_member'
                else [
                    {'slot': 'day', 'verb': 'observe_and_relay', 'practiceId': practice_id},
                    {'slot': 'dusk', 'verb': 'listen_rumour', 'practiceId': practice_id},
                ]
            )
            m['biography'] = {
                'summary': bio[:400],
                'organizationRegime': regime,
                'placeId': m.get('placeId'),
                'localSeed': _local_seed(str(m.get('id') or ''), 'bio', base=seed),
            }
            m['routines'] = slots
            m['personalObjective'] = (
                f"Maintenir {practice.get('allocationRule') or 'la pratique'} selon {regime}."
                if french
                else f"Keep {practice.get('allocationRule') or 'the practice'} under {regime}."
            )
    # Mirror onto world characters when ids match.
    by_id = {
        str(m.get('id')): m
        for c in (doc.get('communities') or []) if isinstance(c, dict)
        for m in (c.get('members') or []) if isinstance(m, dict) and m.get('id')
    }
    for ch in out.get('characters') or []:
        if not isinstance(ch, dict):
            continue
        src = by_id.get(str(ch.get('id') or ''))
        if not src:
            continue
        ch.setdefault('biography', src.get('biography'))
        ch.setdefault('routines', src.get('routines'))
        ch.setdefault('personalObjective', src.get('personalObjective'))
    doc['memberProfilesAttached'] = True
    out['causalSocieties'] = doc
    return out


def find_society_member_for_place(
    world_doc: dict[str, Any],
    *,
    place_id: str = '',
    hint: str = '',
) -> dict[str, Any] | None:
    """Bridge aggregates → society members before inventing a new individualized sheet."""
    doc = causal_societies_document(world_doc) or {}
    if not doc.get('ready'):
        return None
    pid = str(place_id or '')
    low = _norm(hint)
    ranked: list[tuple[int, dict[str, Any], dict[str, Any]]] = []
    for com in doc.get('communities') or []:
        if not isinstance(com, dict):
            continue
        for m in com.get('members') or []:
            if not isinstance(m, dict) or not m.get('id'):
                continue
            score = 0
            if pid and str(m.get('placeId') or '') == pid:
                score += 5
            elif pid:
                continue
            if low:
                blob = ' '.join([
                    str(m.get('name') or ''),
                    str(m.get('position') or ''),
                    str(com.get('label') or ''),
                    str((com.get('practice') or {}).get('label') or ''),
                    str(m.get('personalObjective') or ''),
                ]).casefold()
                if any(tok and tok in blob for tok in low.split() if len(tok) > 3):
                    score += 3
                if str(m.get('position') or '') != 'peripheral_member':
                    score += 1
            ranked.append((score, m, com))
    if not ranked:
        return None
    ranked.sort(key=lambda row: (-row[0], str(row[1].get('id') or '')))
    best_score, member, com = ranked[0]
    if best_score <= 0 and hint:
        return None
    return {
        'outcome': 'society_member',
        'characterId': member.get('id'),
        'characterName': member.get('name'),
        'placeId': member.get('placeId'),
        'position': member.get('position'),
        'communityId': com.get('id'),
        'organizationRegime': com.get('organizationRegime'),
        'biography': deepcopy(member.get('biography') or {}),
        'routines': deepcopy(member.get('routines') or []),
        'personalObjective': member.get('personalObjective'),
        'fromSociety': True,
        'individualizedFromAggregate': False,
        'magnitudeUnchanged': True,
    }


def advance_causal_offscreen(
    state: dict[str, Any],
    world_doc: dict[str, Any],
    *,
    minutes: int = 0,
    reason: str = '',
    seed: int = 0,
    _hour_boundary: int | None = None,
) -> list[dict[str, Any]]:
    """Offscreen clock mutates access/practice/rumour — not GM summaries alone."""
    if not isinstance(state, dict) or minutes <= 0:
        return []
    clock = (state.get('worldContinuityRuntime') or {}).get('clock') or {}
    elapsed = clock.get('elapsedMinutes')
    # Advance exactly once at each crossed hour, independent of how players
    # split their waiting time. Standalone callers keep the legacy contract.
    if elapsed is not None and _hour_boundary is None:
        previous = max(0, int(elapsed) - int(minutes))
        return [
            event
            for hour in range(previous // 60 + 1, int(elapsed) // 60 + 1)
            for event in advance_causal_offscreen(
                state, world_doc, minutes=60, reason=reason, seed=seed,
                _hour_boundary=hour * 60,
            )
        ]
    if minutes < 60:
        return []
    doc = causal_societies_document(world_doc) or {}
    if not doc.get('ready'):
        return []
    communities = [c for c in (doc.get('communities') or []) if isinstance(c, dict)]
    if not communities:
        return []

    overlay = _campaign_societies_overlay(state)
    overlay.setdefault('offscreenCausal', [])
    overlay.setdefault('accessModifiers', [])
    # Idempotence per hour bucket.
    bucket = max(1, int(minutes) // 60)
    cmd = (f"offscreen-causal:minute:{_hour_boundary}"
           if _hour_boundary is not None else f"offscreen-causal:{bucket}:{reason or 'fiction_time'}")
    for prior in list(overlay.get('offscreenCausal') or []):
        if isinstance(prior, dict) and str(prior.get('commandId') or '') == cmd:
            return [deepcopy(prior)]

    tick = _local_seed(str(world_doc.get('worldId') or 'w'), cmd, base=seed or int(state.get('seed') or 0))
    com = communities[tick % len(communities)]
    practice = com.get('practice') or {}
    members = [m for m in (com.get('members') or []) if isinstance(m, dict)]
    steward = next((m for m in members if m.get('position') != 'peripheral_member'), members[0] if members else {})
    peripheral = next((m for m in members if m.get('position') == 'peripheral_member'), None)
    stamp = _utc()
    effect_spec = com.get('initiativeEffect') or {}
    after_status = {
        REGIME_COLLECTIVE: 'assembly_awaiting_rota',
        REGIME_CONTRACTUAL: 'terms_softening',
        REGIME_KINSHIP: 'duty_share_drift',
    }.get(str(com.get('organizationRegime') or ''), 'offscreen_drift')
    access_mod = effect_spec.get('accessModifier') or f"offscreen:{com.get('organizationRegime')}"

    shift = {
        'id': stable_id('cshift', 'offscreen', practice.get('id') or 'p', digest=f'{tick:x}'),
        'layer': LAYER_INSTITUTION,
        'kind': 'offscreen_causal',
        'practiceId': practice.get('id'),
        'institutionId': (com.get('institution') or {}).get('id'),
        'communityId': com.get('id'),
        'before': {'allocationRule': practice.get('allocationRule'), 'status': 'active'},
        'after': {
            'allocationRule': practice.get('allocationRule'),
            'status': after_status,
            'accessModifier': access_mod,
        },
        'minutes': minutes,
        'reason': reason or 'fiction_time',
        'commandId': cmd,
        'validFrom': stamp,
        'validTo': None,
        'replaced': False,
        'dependsOn': [practice.get('id') or '', com.get('id') or ''],
        'producerVersion': CAUSAL_SOCIETIES_VERSION,
        'provenance': 'offscreen_clock',
        'validationStatus': 'accepted',
        'provider': SIMULATED_PROVIDER,
    }
    shifts = list(overlay.get('practiceShifts') or [])
    shifts.append(shift)
    overlay['practiceShifts'] = shifts
    access_rows = list(overlay.get('accessModifiers') or [])
    access_rows.append({
        'id': stable_id('cacc', 'offscreen', access_mod, digest=f'{tick:x}'),
        'communityId': com.get('id'),
        'modifier': access_mod,
        'practiceShiftId': shift['id'],
        'minutes': minutes,
        'validFrom': stamp,
        'validTo': None,
        'provenance': 'offscreen_clock',
    })
    overlay['accessModifiers'] = access_rows

    rumour_packet = None
    if peripheral and steward and steward.get('id') and peripheral.get('id'):
        rumour_packet = transmit_rumour(
            state,
            event_id=shift['id'],
            from_actor_id=str(steward['id']),
            to_actor_id=str(peripheral['id']),
            channel=str(com.get('knowledgeChannel') or 'oral_neighbour'),
            summary=(
                f"Pendant l’absence des voyageurs, la pratique "
                f"« {practice.get('label') or practice.get('allocationRule')} » a dérivé ({after_status})."
            ),
            transmitted_at=stamp,
            deformation='offscreen_generalised',
            uncertainty=0.4,
            seed=tick,
            knows_cause=False,
            knows_effects=True,
            command_id=f'{cmd}:rumour',
        )

    event = {
        'id': stable_id('coff', com.get('id') or 'c', digest=f'{tick:x}'),
        'kind': 'offscreen_causal_mutation',
        'commandId': cmd,
        'communityId': com.get('id'),
        'organizationRegime': com.get('organizationRegime'),
        'practiceShiftId': shift['id'],
        'accessModifier': access_mod,
        'afterStatus': after_status,
        'minutes': minutes,
        'reason': reason or 'fiction_time',
        'rumourTransmissionId': (rumour_packet or {}).get('transmission', {}).get('id') if rumour_packet else None,
        'visibility': 'gm_and_related',
        'occurredAt': stamp,
        'provider': SIMULATED_PROVIDER,
    }
    rows = list(overlay.get('offscreenCausal') or [])
    rows.append(event)
    overlay['offscreenCausal'] = rows

    try:
        from branch_demo.temporal_memory import append_canonical_event
        append_canonical_event(
            state,
            kind='offscreen_causal_mutation',
            summary=str(event.get('afterStatus') or 'offscreen drift')[:400],
            actor_id=str(steward.get('id') or ''),
            visibility='gm_only',
            source='wf4_offscreen_clock',
            canonicality='world_clock',
            details={
                'communityId': com.get('id'),
                'practiceShiftId': shift['id'],
                'accessModifier': access_mod,
                'minutes': minutes,
            },
        )
    except Exception:
        pass

    return [event]


def unify_society_ask_into_temporal_memory(
    state: dict[str, Any],
    *,
    character_id: str,
    knowledge: dict[str, Any],
    command_id: str = '',
) -> dict[str, Any] | None:
    """Partial stack unify: society ask memories also land on temporal timeline."""
    if not isinstance(state, dict) or not knowledge:
        return None
    try:
        from branch_demo.temporal_memory import append_canonical_event
        return append_canonical_event(
            state,
            kind='society_knowledge_ask',
            summary=str(knowledge.get('summary') or '')[:400],
            actor_id=str(character_id or ''),
            visibility='gm_and_related',
            source='wf4_society_ask',
            canonicality='belief',
            details={
                'currency': knowledge.get('currency'),
                'knowsCause': knowledge.get('knowsCause'),
                'knowsEffects': knowledge.get('knowsEffects'),
                'commandId': command_id,
                'memoryId': knowledge.get('id'),
            },
        )
    except Exception:
        return None


def build_wf4_bench(*, profile: str = 'A', seed: int = 94001, language: str = 'fr') -> dict[str, Any]:
    """WF4 bench: WF3 world + member profiles attached."""
    world = build_wf3_bench(profile=profile, seed=seed, language=language)
    return attach_society_member_profiles(world, seed=seed, language=language)


def offscreen_causal_signature(state: dict[str, Any]) -> dict[str, Any]:
    overlay = ((state.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalSocieties') or {}
    causal = [e for e in (overlay.get('offscreenCausal') or []) if isinstance(e, dict)]
    shifts = [
        s for s in (overlay.get('practiceShifts') or [])
        if isinstance(s, dict) and s.get('kind') == 'offscreen_causal'
    ]
    return {
        'offscreenCausalCount': len(causal),
        'offscreenShiftCount': len(shifts),
        'accessModifiers': len(overlay.get('accessModifiers') or []),
        'statuses': [e.get('afterStatus') for e in causal],
    }
