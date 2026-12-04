"""WorldForge WF5 — living GM dossier views from persistent world/campaign facts.

Answers five mandate questions without inventing LLM content:
1. What is true here and now?
2. Who knows what?
3. What changed recently (on/off screen)?
4. Why is the present situation as it is?
5. What can unfold without the PCs?

Player/NPC viewers never receive GM-secret slices.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any


GM_VIEWS_VERSION = 'gm_world_views_v1'
SIMULATED_PROVIDER = 'simulated_local_v1'


def _effective_world(state: dict[str, Any] | None, world_doc: dict[str, Any] | None) -> dict[str, Any]:
    if isinstance(world_doc, dict) and world_doc:
        return world_doc
    if not isinstance(state, dict):
        return {}
    try:
        from branch_demo.world_campaign_layers import effective_world_document
        doc = effective_world_document(state)
        if isinstance(doc, dict) and doc:
            return doc
    except Exception:
        pass
    try:
        from branch_demo.world_prep_contract import accepted_world_document
        doc = accepted_world_document(state)
        if isinstance(doc, dict):
            return doc
    except Exception:
        pass
    return {}


def _overlay(state: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(state, dict):
        return {}
    return (
        ((state.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalSocieties')
        or {}
    )


def _is_gm(viewer_role: str) -> bool:
    return str(viewer_role or '').casefold() in {'gm', 'gm_presenter', 'mj', 'referee'}


def gm_world_view(
    state: dict[str, Any] | None = None,
    world_doc: dict[str, Any] | None = None,
    *,
    viewer_role: str = 'gm',
) -> dict[str, Any]:
    """World-scale living dossier: geography network, societies, baseline history."""
    world = _effective_world(state, world_doc)
    gm = _is_gm(viewer_role)
    from branch_demo.causal_geography import causal_geography_document, network_mechanical_signature
    from branch_demo.causal_societies import causal_societies_document, mechanical_society_signature, society_history_signature

    geo = causal_geography_document(world) or {}
    soc = causal_societies_document(world) or {}
    net = world.get('causalGeographyNetwork') if isinstance(world.get('causalGeographyNetwork'), dict) else {}
    foundations = world.get('settlementFoundations') or []
    packet = {
        'version': GM_VIEWS_VERSION,
        'ok': True,
        'scope': 'world',
        'viewerRole': viewer_role,
        'provider': SIMULATED_PROVIDER,
        'worldId': world.get('worldId'),
        'title': world.get('title'),
        'geography': {
            'ready': bool(geo.get('ready')),
            'mechanism': geo.get('mechanism'),
            'networkReady': bool(net.get('ready')),
            'routeCount': len(net.get('routes') or []),
            'foundationCount': len(foundations),
            'signature': network_mechanical_signature(world) if net.get('ready') or geo.get('ready') else {},
        },
        'societies': {
            'ready': bool(soc.get('ready')),
            'regimes': [
                c.get('organizationRegime')
                for c in (soc.get('communities') or []) if isinstance(c, dict)
            ],
            'communityCount': len(soc.get('communities') or []),
            'baselineEvents': len(soc.get('historicalEvents') or []),
            'signature': mechanical_society_signature(world) if soc.get('ready') else {},
            'history': society_history_signature(world) if soc.get('ready') else {},
        },
        'places': [
            {'id': p.get('id'), 'name': p.get('name'), 'kind': p.get('kind')}
            for p in (world.get('places') or [])[:12] if isinstance(p, dict)
        ],
    }
    if gm:
        packet['secrets'] = {
            'baselineInterpretations': [
                {
                    'eventId': e.get('id'),
                    'interpretations': deepcopy(e.get('interpretations') or []),
                }
                for e in (soc.get('historicalEvents') or [])[:4] if isinstance(e, dict)
            ],
            'composedRegimes': list(soc.get('composedRegimes') or []),
        }
    else:
        packet['secrets'] = None
    return packet


def gm_region_view(
    state: dict[str, Any] | None = None,
    world_doc: dict[str, Any] | None = None,
    *,
    place_id: str = '',
    viewer_role: str = 'gm',
) -> dict[str, Any]:
    """Region/place slice: who lives here, practices, foundations, local access."""
    world = _effective_world(state, world_doc)
    gm = _is_gm(viewer_role)
    from branch_demo.causal_societies import causal_societies_document

    soc = causal_societies_document(world) or {}
    pid = str(place_id or '')
    if not pid and isinstance(state, dict):
        scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
        pid = str(scene.get('locationId') or scene.get('location') or '')

    communities = []
    for com in soc.get('communities') or []:
        if not isinstance(com, dict):
            continue
        if pid and str(com.get('placeId') or '') not in {pid, ''} and pid not in str(com.get('placeId') or ''):
            # Include if any member is at place.
            if not any(str(m.get('placeId') or '') == pid for m in (com.get('members') or []) if isinstance(m, dict)):
                continue
        communities.append({
            'id': com.get('id'),
            'label': com.get('label'),
            'organizationRegime': com.get('organizationRegime'),
            'placeId': com.get('placeId'),
            'allocationRule': (com.get('practice') or {}).get('allocationRule'),
            'members': [
                {
                    'id': m.get('id'),
                    'name': m.get('name'),
                    'position': m.get('position'),
                    'objective': m.get('personalObjective') if gm else None,
                    'routineSlots': [r.get('slot') for r in (m.get('routines') or []) if isinstance(r, dict)],
                }
                for m in (com.get('members') or []) if isinstance(m, dict)
            ],
        })

    foundations = [
        row for row in (world.get('settlementFoundations') or [])
        if isinstance(row, dict) and (not pid or str(row.get('placeId') or '') == pid)
    ]
    overlay = _overlay(state)
    access = [
        a for a in (overlay.get('accessModifiers') or [])
        if isinstance(a, dict) and (
            not pid or any(c.get('placeId') == pid for c in communities)
            or a.get('communityId') in {c.get('id') for c in communities}
        )
    ]
    return {
        'version': GM_VIEWS_VERSION,
        'ok': True,
        'scope': 'region',
        'viewerRole': viewer_role,
        'placeId': pid,
        'communities': communities,
        'foundations': foundations[:6],
        'accessModifiers': access if gm else [
            {'modifier': a.get('modifier'), 'communityId': a.get('communityId')} for a in access
        ],
        'secrets': {
            'offscreenCausal': list(overlay.get('offscreenCausal') or [])[-4:],
            'practiceShifts': list(overlay.get('practiceShifts') or [])[-6:],
        } if gm else None,
        'provider': SIMULATED_PROVIDER,
    }


def gm_scene_view(
    state: dict[str, Any] | None = None,
    world_doc: dict[str, Any] | None = None,
    *,
    viewer_role: str = 'gm',
) -> dict[str, Any]:
    """Here-and-now scene: location, present knowledge, open initiatives."""
    world = _effective_world(state, world_doc)
    gm = _is_gm(viewer_role)
    scene = (state or {}).get('scene') if isinstance(state, dict) else {}
    if not isinstance(scene, dict):
        scene = {}
    overlay = _overlay(state)
    from branch_demo.causal_societies import (
        present_situation_trace,
        project_society_knowledge_for_reader,
    )

    proj = project_society_knowledge_for_reader(
        state or {}, world,
        viewer_role='gm' if gm else 'player',
        include_gm_secrets=gm,
    )
    trace = present_situation_trace(state or {}, world, viewer_role='gm' if gm else 'player')
    return {
        'version': GM_VIEWS_VERSION,
        'ok': True,
        'scope': 'scene',
        'viewerRole': viewer_role,
        'locationId': scene.get('locationId') or scene.get('location'),
        'scenePublic': {
            'objective': scene.get('objective'),
            'danger': scene.get('danger'),
            'progress': scene.get('progress'),
            'threat': scene.get('threat'),
        },
        'knowledgeProjection': {
            'authorization': proj.get('authorization'),
            'eventCount': len(proj.get('events') or []),
            'actorCount': len(proj.get('knowledgeByActor') or {}),
        },
        'openInitiatives': list(overlay.get('initiatives') or [])[-6:] if gm else [
            {
                'id': i.get('id'),
                'text': i.get('text'),
                'effectApplied': i.get('effectApplied'),
            }
            for i in (overlay.get('initiatives') or [])[-3:] if isinstance(i, dict)
        ],
        'situationTraceOk': bool(trace.get('ok')),
        'gmPromptFrame': trace.get('gmPromptFrame') if gm else None,
        'secrets': {
            'rumourTransmissions': list(overlay.get('rumourTransmissions') or [])[-4:],
            'knowledgeByActor': deepcopy(overlay.get('knowledgeByActor') or {}) if gm else {},
        } if gm else None,
        'provider': SIMULATED_PROVIDER,
    }


def gm_mandate_answers(
    state: dict[str, Any] | None = None,
    world_doc: dict[str, Any] | None = None,
    *,
    viewer_role: str = 'gm',
) -> dict[str, Any]:
    """Structured answers to the five WorldForge GM mandate questions."""
    world = _effective_world(state, world_doc)
    world_v = gm_world_view(state, world, viewer_role=viewer_role)
    region_v = gm_region_view(state, world, viewer_role=viewer_role)
    scene_v = gm_scene_view(state, world, viewer_role=viewer_role)
    overlay = _overlay(state)
    from branch_demo.causal_societies import causal_societies_document, explain_society_chain

    soc = causal_societies_document(world) or {}
    chain = explain_society_chain(world) if soc.get('ready') else {'ok': False}
    here_now = {
        'question': 'what_is_true_here_and_now',
        'geographyMechanism': (world_v.get('geography') or {}).get('mechanism'),
        'networkRoutes': (world_v.get('geography') or {}).get('routeCount'),
        'regimesPresent': (world_v.get('societies') or {}).get('regimes'),
        'accessModifiers': [
            a.get('modifier') for a in (region_v.get('accessModifiers') or []) if isinstance(a, dict)
        ],
        'locationId': scene_v.get('locationId'),
    }
    who_knows = {
        'question': 'who_knows_what',
        'actorsWithMemories': sorted({
            str(aid)
            for aid, rows in (_overlay(state).get('knowledgeByActor') or {}).items()
            if rows
        }),
        'rumourCount': len(overlay.get('rumourTransmissions') or []),
        'authorization': (scene_v.get('knowledgeProjection') or {}).get('authorization'),
    }
    changes = {
        'question': 'what_changed_recently',
        'campaignEvents': len(overlay.get('historicalJournal') or []),
        'practiceShifts': len(overlay.get('practiceShifts') or []),
        'offscreenCausal': len(overlay.get('offscreenCausal') or []),
        'initiatives': len(overlay.get('initiatives') or []),
        'recentShiftKinds': [
            s.get('kind') or s.get('after', {}).get('status')
            for s in (overlay.get('practiceShifts') or [])[-4:] if isinstance(s, dict)
        ],
    }
    why = {
        'question': 'why_present_situation',
        'baselineChainOk': bool(chain.get('ok')),
        'chainSteps': [
            {'step': s.get('step'), 'layer': s.get('layer')}
            for s in (chain.get('steps') or []) if isinstance(s, dict)
        ],
        'baselineHistoryEvents': (world_v.get('societies') or {}).get('baselineEvents'),
        'divergentHistory': ((world_v.get('societies') or {}).get('history') or {}).get('divergentInterpretations'),
    }
    without_pcs = {
        'question': 'what_unfolds_without_pcs',
        'offscreenStatuses': [
            e.get('afterStatus') for e in (overlay.get('offscreenCausal') or []) if isinstance(e, dict)
        ],
        'openAccessModifiers': [
            a.get('modifier') for a in (overlay.get('accessModifiers') or []) if isinstance(a, dict)
        ],
        'unappliedInitiatives': [
            i.get('id') for i in (overlay.get('initiatives') or [])
            if isinstance(i, dict) and not i.get('effectApplied')
        ],
    }
    answers = {
        'hereAndNow': here_now,
        'whoKnowsWhat': who_knows,
        'whatChanged': changes,
        'whyPresent': why,
        'withoutPcs': without_pcs,
    }
    frame_lines = [
        f"GM LIVING DOSSIER ({GM_VIEWS_VERSION})",
        f"HERE/NOW: mech={here_now.get('geographyMechanism')} regimes={here_now.get('regimesPresent')} access={here_now.get('accessModifiers')}",
        f"WHO KNOWS: actors={who_knows.get('actorsWithMemories')} rumours={who_knows.get('rumourCount')}",
        f"CHANGED: journal={changes.get('campaignEvents')} shifts={changes.get('practiceShifts')} offscreen={changes.get('offscreenCausal')} kinds={changes.get('recentShiftKinds')}",
        f"WHY: chain={why.get('baselineChainOk')} baselineEvents={why.get('baselineHistoryEvents')} divergent={why.get('divergentHistory')}",
        f"WITHOUT PCS: offscreen={without_pcs.get('offscreenStatuses')} access={without_pcs.get('openAccessModifiers')}",
    ]
    return {
        'version': GM_VIEWS_VERSION,
        'ok': True,
        'viewerRole': viewer_role,
        'answers': answers,
        'views': {
            'world': world_v if _is_gm(viewer_role) else {k: world_v[k] for k in world_v if k != 'secrets'},
            'region': region_v if _is_gm(viewer_role) else {k: region_v[k] for k in region_v if k != 'secrets'},
            'scene': scene_v if _is_gm(viewer_role) else {k: scene_v[k] for k in scene_v if k != 'secrets'},
        },
        'gmPromptFrame': '\n'.join(frame_lines),
        'provider': SIMULATED_PROVIDER,
    }


def attach_gm_living_dossier_to_role_packet(
    packet: dict[str, Any],
    state: dict[str, Any],
    *,
    role: str,
) -> dict[str, Any]:
    """Inject living dossier into a role_context packet when GM-facing."""
    if not isinstance(packet, dict):
        return packet
    role_name = str(role or '')
    if role_name not in {'gm_presenter', 'creative_critique', 'campaign_architect'}:
        return packet
    try:
        dossier = gm_mandate_answers(state, viewer_role='gm')
    except Exception:
        packet['gmLivingDossierStatus'] = 'retrieval_failed'
        packet.setdefault('sources', []).append('gmLivingDossier.retrieval_failed')
        return packet
    packet['gmLivingDossier'] = {
        'version': dossier.get('version'),
        'answers': dossier.get('answers'),
        'gmPromptFrame': dossier.get('gmPromptFrame'),
        'worldReady': bool(((dossier.get('views') or {}).get('world') or {}).get('geography', {}).get('ready')
                           or ((dossier.get('views') or {}).get('world') or {}).get('societies', {}).get('ready')),
    }
    sources = list(packet.get('sources') or [])
    sources.append('gmLivingDossier')
    packet['sources'] = list(dict.fromkeys(sources))
    return packet
