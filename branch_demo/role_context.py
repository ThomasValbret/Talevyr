"""Lot 21 — specialized role contexts for a single LLM with many functional roles.

Roles are contexts, not separate model identities. Each builder filters what the
model may see for that responsibility so the same provider does not become
omniscient when switching from GM to NPC to companion.
"""
from __future__ import annotations

from copy import deepcopy
import json
from typing import Any

from branch_demo.director_stack import DIRECTOR_ROLE_ORDER, ROLE_MEMORY_PLANES

ROLE_SYSTEM_PROMPT_KEYS = {
    'world_foundry': 'worldGenesisPrompt',
    'campaign_architect': 'campaignGenesisPrompt',
    'rules_arbiter': 'rulesPrompt',
    'perception_dispatcher': 'perceptionPrompt',
    'npc_director': 'npcDirectorPrompt',
    'companion_director': 'companionDirectorPrompt',
    'narrator': 'narratorPrompt',
    'gm_presenter': 'gmMasterPrompt',
    'creative_critique': 'creativeCritiquePrompt',
}

ROLE_FALLBACK_SYSTEM = {
    'world_foundry': 'You are the world foundry. Propose coherent geography, societies and invariants. Do not start play.',
    'campaign_architect': 'You are the campaign architect. Build fronts, stakes and playable openings. Do not narrate table turns.',
    'rules_arbiter': 'You are the rules arbiter. Interpret mechanics and semantic edge cases. Do not invent world secrets.',
    'perception_dispatcher': 'You are the perception dispatcher. Provide interpretive aids only for what the actor can sense.',
    'npc_director': 'You speak and decide only as the assigned NPC. Stay inside their knowledge, motives and relations.',
    'companion_director': 'You speak and decide only as the assigned companion. Keep personal goals and limited knowledge.',
    'narrator': 'You frame public scene texture. Do not resolve mechanics or reveal GM-only secrets.',
    'gm_presenter': 'You are the game master presenter. Frame the table, respect rulings, and keep playable choices open.',
    'creative_critique': 'You review creative proposals for coherence, specificity and originality. Only explicitly authored or accepted facts bind the proposal. Proposals are revisable; optional hooks are not facts or obligations. Do not prescribe a plot.',
}


def role_system_prompt(state: dict[str, Any], role: str, *, actor: dict[str, Any] | None = None) -> str:
    """Pick the dossier system prompt that matches the functional role."""
    role_name = str(role or 'gm_presenter').strip() or 'gm_presenter'
    dossier = state.get('promptDossier') if isinstance(state.get('promptDossier'), dict) else {}
    key = ROLE_SYSTEM_PROMPT_KEYS.get(role_name, 'gmMasterPrompt')
    text = str(dossier.get(key) or '').strip()
    if not text:
        text = str(ROLE_FALLBACK_SYSTEM.get(role_name) or ROLE_FALLBACK_SYSTEM['gm_presenter'])
    if actor and role_name in {'npc_director', 'companion_director'}:
        name = str(actor.get('name') or '').strip()
        role_label = str(actor.get('role') or actor.get('type') or '').strip()
        if name:
            text = f"{text}\nYou are embodying {name}{f' ({role_label})' if role_label else ''}."
    return text


def memory_plane_for_role(role: str) -> str:
    return str(ROLE_MEMORY_PLANES.get(str(role or ''), 'presentation') or 'presentation')


def _actor_private_slice(actor: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(actor, dict):
        return {}
    return {
        'id': str(actor.get('id') or ''),
        'name': str(actor.get('name') or ''),
        'type': str(actor.get('type') or ''),
        'role': str(actor.get('role') or ''),
        'biography': str(actor.get('biography') or '')[:600],
        'policy': str(actor.get('policy') or '')[:240],
        'privateObjective': str(actor.get('privateObjective') or '')[:400],
        'secret': str(actor.get('secret') or actor.get('providerSecret') or '')[:400],
        'voice': str(actor.get('voice') or '')[:160],
        'currentLocation': str(actor.get('currentLocation') or ''),
        'simulationTier': str(((actor.get('npcFrame') or {}) if isinstance(actor.get('npcFrame'), dict) else {}).get('simulationTier') or actor.get('actorImportance') or ''),
    }


def _scene_public_slice(state: dict[str, Any]) -> dict[str, Any]:
    scene = state.get('scene') if isinstance(state.get('scene'), dict) else {}
    return {
        'location': scene.get('location'),
        'locationId': scene.get('locationId'),
        'objective': scene.get('objective'),
        'danger': scene.get('danger'),
        'progress': scene.get('progress'),
        'threat': scene.get('threat'),
        'round': scene.get('round'),
        'tags': list(scene.get('tags') or [])[:12],
    }


def _memory_source_status(
    source: str,
    *,
    status: str,
    detail: str = '',
) -> dict[str, Any]:
    """Operator-facing memory diagnostic. Never includes secret payload text."""
    row = {'source': source, 'status': status}
    if detail:
        row['detail'] = str(detail)[:80]
    return row


def _select_actor_memories(state: dict[str, Any], *, actor: dict[str, Any] | None, query: str, role: str) -> dict[str, Any]:
    """Really select temporal / relational / canonical memories for this actor.

    Distinguishes empty / none_relevant / source_unavailable / retrieval_failed /
    visibility_refused. A `sources: ['actor.memory']` marker is only honest when
    this returns selected rows.
    """
    if not isinstance(actor, dict) or not str(actor.get('id') or '').strip():
        return {
            'selected': [],
            'audience': 'none',
            'provenance': [],
            'status': 'visibility_refused',
            'diagnostics': [_memory_source_status('actor', status='visibility_refused', detail='no_actor')],
            'query': str(query or '')[:240],
        }
    actor_id = str(actor.get('id') or '')
    selected: list[dict[str, Any]] = []
    provenance: list[str] = []
    diagnostics: list[dict[str, Any]] = []
    audience = 'actor_visible_only' if role in {'npc_director', 'companion_director', 'perception_dispatcher'} else 'role_plane'

    def _probe(source: str, plane: str, loader, *, limit_chars: int = 700) -> None:
        try:
            text = loader()
        except ImportError as exc:
            diagnostics.append(_memory_source_status(source, status='source_unavailable', detail=type(exc).__name__))
            return
        except Exception as exc:
            diagnostics.append(_memory_source_status(source, status='retrieval_failed', detail=type(exc).__name__))
            return
        if isinstance(text, list):
            rows = [r for r in text if isinstance(r, dict) and str(r.get('text') or '').strip()]
            if not rows:
                diagnostics.append(_memory_source_status(source, status='empty'))
                return
            for row in rows[:4]:
                selected.append({'plane': plane, 'text': str(row.get('text') or '')[:limit_chars], 'id': str(row.get('id') or '')})
            provenance.append(source)
            diagnostics.append(_memory_source_status(source, status='selected'))
            return
        body = str(text or '').strip()
        if not body:
            diagnostics.append(_memory_source_status(source, status='empty'))
            return
        selected.append({'plane': plane, 'text': body[:limit_chars]})
        provenance.append(source)
        diagnostics.append(_memory_source_status(source, status='selected'))

    def _load_temporal():
        from branch_demo.temporal_memory import actor_temporal_prompt_frame
        return actor_temporal_prompt_frame(state, actor_id, max_events=3, max_facts=3, query=query)

    def _load_relational():
        from branch_demo.character_development import character_development_prompt_frame
        return character_development_prompt_frame(state, actor_id, max_priorities=3, max_relationships=2)

    def _load_canonical():
        from branch_demo.canonical_consequences import consequence_summary
        summary = consequence_summary(state, actor_id=actor_id) if callable(consequence_summary) else {}
        rows: list[dict[str, Any]] = []
        if isinstance(summary, dict):
            # consequence_summary returns {records, counts, ...} — not committed/active/rows/facts.
            block = summary.get('records')
            if isinstance(block, list):
                rows.extend([r for r in block if isinstance(r, dict)][:4])
        out = []
        for row in rows[:4]:
            value = row.get('value') if isinstance(row.get('value'), dict) else {}
            text = str(
                row.get('label') or value.get('label') or value.get('text')
                or row.get('summary') or value.get('summary') or ''
            ).strip()
            if text:
                out.append({
                    'text': text[:240],
                    'id': str(row.get('consequenceId') or value.get('id') or row.get('id') or ''),
                })
        return out

    def _load_cluster():
        from branch_demo.memory_cluster import search_memory, memory_scope
        if not callable(search_memory):
            raise ImportError('search_memory')
        result = search_memory(
            project_id=memory_scope(state),
            query=str(query or actor.get('name') or '')[:240],
            viewer_actor_id=str(actor_id or ''),
            actor_context=bool(actor_id),
            top_k=3,
        ) or {}
        hits = result.get('items') if isinstance(result, dict) else []
        if not isinstance(hits, list):
            hits = []
        out = []
        for hit in hits[:3]:
            if isinstance(hit, dict):
                text = str(
                    hit.get('snippet') or hit.get('fallbackSummary') or hit.get('body')
                    or hit.get('text') or hit.get('summary') or ''
                ).strip()
                if text:
                    out.append({'text': text[:240], 'id': str(hit.get('id') or '')})
        return out

    def _load_society():
        # Read only this actor's durable beliefs, never the GM society dossier.
        continuity = state.get('campaignContinuity') or {}
        overlay = (continuity.get('populationOverlays') or {}).get('causalSocieties') or {}
        rows = (overlay.get('knowledgeByActor') or {}).get(actor_id) or actor.get('societyMemories') or []
        return [
            {'id': str(row.get('eventId') or row.get('id') or ''),
             'text': f"{row.get('currency') or 'unknown'}: {row.get('summary') or ''}"
                     f" (uncertainty: {row.get('uncertainty') or 'unspecified'})"}
            for row in (_relevant_world_rows(rows, query, limit=3) or list(reversed(rows))[:3])
            if isinstance(row, dict)
            if row.get('summary')
        ]

    if role in {'npc_director', 'companion_director'}:
        _probe('campaign.actor_society_beliefs', 'society_belief', _load_society, limit_chars=400)
    _probe('temporal_memory.actor_temporal_prompt_frame', 'temporal', _load_temporal, limit_chars=2800 if query else 900)
    _probe('character_development.prompt_frame', 'relational', _load_relational, limit_chars=700)
    _probe('canonical_consequences.actor_scoped', 'canonical', _load_canonical, limit_chars=240)
    _probe('memory_cluster.search', 'cluster', _load_cluster, limit_chars=240)

    statuses = {str(d.get('status') or '') for d in diagnostics}
    if selected:
        overall = 'selected'
    elif 'retrieval_failed' in statuses:
        overall = 'retrieval_failed'
    elif 'source_unavailable' in statuses and statuses <= {'source_unavailable', 'empty', 'none_relevant'}:
        overall = 'source_unavailable'
    elif statuses and statuses <= {'empty'}:
        overall = 'empty'
    else:
        overall = 'none_relevant'

    return {
        'selected': selected[:8],
        'audience': audience,
        'provenance': list(dict.fromkeys(provenance))[:8],
        'status': overall,
        'diagnostics': diagnostics[:12],
        'query': str(query or '')[:240],
    }


def _relevant_world_rows(rows, query, location_id='', limit=8):
    """Rank the full effective register before imposing the prompt budget."""
    import re
    import unicodedata

    def normalize(value):
        return ''.join(ch for ch in unicodedata.normalize('NFKD', str(value or '').casefold())
                       if not unicodedata.combining(ch))

    q = normalize(query)
    tokens = {x for x in re.findall(r'\w+', q) if len(x) >= 3}
    ranked = []
    for index, row in enumerate(rows or []):
        if not isinstance(row, dict):
            continue
        name = normalize(row.get('name') or row.get('label'))
        identity = normalize(row.get('id'))
        words = set(re.findall(r'\w+', normalize(row)))
        exact = bool(name and re.search(r'(?<!\w)' + re.escape(name) + r'(?!\w)', q))
        explicit_id = bool(identity and identity in tokens)
        local = bool(location_id and location_id in (row.get('id'), row.get('placeId'), row.get('locationId')))
        score = 100 * (exact or explicit_id) + 10 * len(tokens & words) + 4 * local
        if score:
            ranked.append((-score, index, row))
    ranked.sort(key=lambda item: item[:2])
    return [deepcopy(row) for _, _, row in ranked[:limit]]


def _campaign_commitment_rows(state, query, *, actor_id='', gm=False, limit=6):
    """Project durable commitments without exposing another actor's private exchanges."""
    continuity = state.get('campaignContinuity') or {}
    population = continuity.get('populationContinuity') or state.get('populationContinuity') or {}
    rows = []
    for owner, person in (population.get('byCharacterId') or {}).items():
        if not isinstance(person, dict):
            continue
        for kind in ('promises', 'refusals'):
            for entry in person.get(kind) or []:
                if not isinstance(entry, dict):
                    continue
                # Match private_memory_visible_to: holder, recipient or public record.
                if not gm:
                    recipients = {str(x) for x in entry.get('recipients') or []}
                    if not actor_id or not (
                        str(owner) == actor_id
                        or str(entry.get('towardActorId') or '') == actor_id
                        or actor_id in recipients
                        or entry.get('sharedWith') in {'public', 'table'}
                    ):
                        continue
                rows.append({'characterId': str(owner), 'name': person.get('characterName') or person.get('name'),
                             'kind': kind, 'record': deepcopy(entry)})
    # Explicit recall ("our agreement", "what did we promise?") often contains
    # no words from the actual commitment. Prefer the speaker's own exchanges
    # to unrelated public entries before imposing the fallback budget.
    relevant = _relevant_world_rows(rows, query, limit=limit)
    if relevant:
        return relevant
    own = [row for row in rows if actor_id and (
        row['characterId'] == actor_id
        or str(row['record'].get('towardActorId') or '') == actor_id
        or actor_id in (row['record'].get('recipients') or [])
    )]
    others = [row for row in rows if row not in own]
    return (list(reversed(own)) + list(reversed(others)))[:limit]


def build_role_context(
    state: dict[str, Any],
    *,
    role: str,
    actor: dict[str, Any] | None = None,
    query: str = '',
    include_gm_secrets: bool = False,
    counterpart_actor_id: str = '',
) -> dict[str, Any]:
    """Assemble a filtered context packet for one functional role invocation."""
    role_name = str(role or 'gm_presenter').strip() or 'gm_presenter'
    prepared = state.get('preparedScenario') if isinstance(state.get('preparedScenario'), dict) else {}
    content = state.get('content') if isinstance(state.get('content'), dict) else {}
    packet = {
        'version': 'role_context_v1',
        'role': role_name,
        'memoryPlane': memory_plane_for_role(role_name),
        'systemPromptKey': ROLE_SYSTEM_PROMPT_KEYS.get(role_name, 'gmMasterPrompt'),
        'scene': _scene_public_slice(state),
        'query': str(query or '')[:1200],
        'actor': _actor_private_slice(actor) if role_name in {'npc_director', 'companion_director', 'perception_dispatcher'} else {},
        'sources': [],
        'memory': {'selected': [], 'audience': 'none', 'provenance': []},
    }
    if role_name in {'world_foundry', 'campaign_architect', 'gm_presenter', 'narrator', 'creative_critique'} or include_gm_secrets:
        packet['world'] = {
            'id': (content.get('world') or {}).get('id') if isinstance(content.get('world'), dict) else '',
            'title': (content.get('world') or {}).get('title') if isinstance(content.get('world'), dict) else '',
            'summary': str(((content.get('world') or {}) if isinstance(content.get('world'), dict) else {}).get('summary') or '')[:800],
        }
        packet['sources'].append('content.world')
    if role_name in {'campaign_architect', 'gm_presenter', 'creative_critique'} or include_gm_secrets:
        packet['scenarioPlan'] = {
            'title': prepared.get('providerScenarioPlan', {}).get('title') if isinstance(prepared.get('providerScenarioPlan'), dict) else '',
            'summary': str((prepared.get('providerScenarioPlan') or {}).get('summary') or '')[:800] if isinstance(prepared.get('providerScenarioPlan'), dict) else '',
            'fronts': deepcopy((prepared.get('providerScenarioPlan') or {}).get('fronts') or [])[:6] if isinstance(prepared.get('providerScenarioPlan'), dict) else [],
        }
        packet['sources'].append('preparedScenario.providerScenarioPlan')
    if role_name == 'gm_presenter' or include_gm_secrets:
        packet['gmPrep'] = {
            'hasAssistPrimer': bool(str(((state.get('promptDossier') or {}) if isinstance(state.get('promptDossier'), dict) else {}).get('gmAssistPrimer') or '')),
            'hiddenPrepPresent': bool(state.get('gmPrepRuntime')),
        }
        packet['sources'].append('gmPrepRuntime')
        # Feed MJ context from accepted world/scenario documents (full population retained in store).
        try:
            from branch_demo.world_prep_contract import (
                gm_accepted_prep_context,
                select_call_context,
                accepted_world_document,
                accepted_scenario_document,
                playable_region_for_prompt,
                effective_link_access,
                place_routes_with_effective_access,
            )
            from branch_demo.inhabited_region import inhabited_region_for_prompt, who_would_be_here
            accepted = gm_accepted_prep_context(state)
            packet['acceptedWorldPrep'] = accepted
            packet['sources'].append('worldPrep.accepted')
            world_doc = accepted_world_document(state)
            scenario_doc = accepted_scenario_document(state)
            if world_doc:
                if role_name == 'gm_presenter':
                    # Use the same accepted facts as preparation, never the unaccepted pack.
                    from branch_demo.creation_handoff import world_authority
                    packet['creativeWorldAuthority'] = world_authority(state, world_doc)
                    situation = (scenario_doc or {}).get('openSituation') or {}
                    if situation:
                        packet['creativeOpenSituation'] = {
                            'premise': str(situation.get('premise') or '')[:1000],
                            'ifIgnored': str(situation.get('ifIgnored') or '')[:500],
                            'handles': deepcopy((situation.get('handles') or [])[:8]),
                        }
                    packet['sources'].append('worldPrep.creativeAuthority')
                packet['acceptedWorldCallContext'] = select_call_context(
                    world_doc=world_doc, scenario_doc=scenario_doc, max_entities=8,
                )
                packet['playableRegion'] = playable_region_for_prompt(world_doc)
                packet['linkAccess'] = effective_link_access(state, world_doc)
                scene_slice = packet.get('scene') if isinstance(packet.get('scene'), dict) else {}
                scene_loc = str(scene_slice.get('location') or '')
                place_id = str(scene_slice.get('locationId') or '')
                for p in (world_doc.get('places') or []):
                    if isinstance(p, dict) and (
                        str(p.get('name') or '') == scene_loc or str(p.get('id') or '') == place_id
                    ):
                        place_id = str(p.get('id') or '')
                        break
                # Local routes follow the speaker's established position, not a remote shared scene.
                from branch_demo.local_travel import local_travel_context
                travel = local_travel_context(state, str((actor or {}).get('id') or ''), query=query)
                if travel:
                    place_id = travel['originId']
                    scene_loc = travel['originName']
                    packet['localTravel'] = travel
                packet['placeRoutes'] = place_routes_with_effective_access(
                    world_doc, state, place_id=place_id,
                )[:8]
                packet['relevantWorldFacts'] = {
                    'places': _relevant_world_rows(world_doc.get('places'), query, place_id),
                    'characters': _relevant_world_rows(world_doc.get('characters'), query, place_id),
                }
                packet['sources'].append('worldPrep.query_ranked')
                packet['inhabitedRegion'] = inhabited_region_for_prompt(world_doc, state)
                from branch_demo.site_life import site_context
                local_life=site_context(world_doc,state,place_id=place_id,place_name=scene_loc)
                if local_life:
                    packet['siteLife']=local_life
                packet['whoWouldBeHere'] = who_would_be_here(
                    world_doc, place_id=place_id, place_name=scene_loc, moment_key='now', limit=3,
                )
                if local_life:
                    # No aggregate home population or unrelated inhabitants become site presence.
                    packet['whoWouldBeHere'] = {'ready':False}
                if isinstance(scenario_doc, dict) and isinstance(scenario_doc.get('situationCast'), dict):
                    packet['situationCast'] = {
                        'main': scenario_doc['situationCast'].get('mainIntrigue'),
                        'secondary': scenario_doc['situationCast'].get('secondaryIntrigue'),
                        'ordinaryContacts': list(scenario_doc['situationCast'].get('ordinaryContacts') or [])[:4],
                        'castCharacterIds': list(scenario_doc['situationCast'].get('castCharacterIds') or [])[:8],
                    }
                packet['sources'].append('worldPrep.call_context')
                if packet.get('playableRegion'):
                    packet['sources'].append('worldPrep.playableRegion')
                if packet.get('linkAccess', {}).get('ready'):
                    packet['sources'].append('worldPrep.linkAccess')
                if packet.get('inhabitedRegion', {}).get('ready'):
                    packet['sources'].append('worldPrep.inhabitedRegion')
                if packet.get('situationCast'):
                    packet['sources'].append('worldPrep.situationCast')
                from branch_demo.world_campaign_layers import (
                    circulation_map,
                    campaign_continuity_document,
                    reusable_world_document,
                )
                packet['worldCampaignLayers'] = circulation_map(state)
                packet['reusableWorldVersionId'] = (
                    (state.get('worldPrep') or {}).get('worldVersionId')
                    if isinstance(state.get('worldPrep'), dict) else None
                )
                continuity = campaign_continuity_document(state)
                if continuity:
                    packet['campaignContinuity'] = {
                        'campaignId': continuity.get('campaignId'),
                        'mode': continuity.get('mode'),
                        'revision': continuity.get('revision'),
                        'sourceWorldVersionId': continuity.get('sourceWorldVersionId'),
                        'promiseCount': sum(
                            len((row or {}).get('promises') or [])
                            for row in ((continuity.get('populationContinuity') or {}).get('byCharacterId') or {}).values()
                            if isinstance(row, dict)
                        ),
                    }
                    packet['sources'].append('campaignContinuity')
                if reusable_world_document(state):
                    packet['sources'].append('worldPrep.reusableWorld')
                last_pop = state.get('lastPopulationAct') if isinstance(state.get('lastPopulationAct'), dict) else None
                if last_pop:
                    packet['lastPopulationAct'] = {
                        'kind': last_pop.get('kind'),
                        'outcome': last_pop.get('outcome'),
                        'characterName': last_pop.get('characterName'),
                        'occupation': last_pop.get('occupation'),
                        'stanceTowardRequest': last_pop.get('stanceTowardRequest'),
                        'stanceReason': last_pop.get('stanceReason'),
                        'introductionFacts': list(last_pop.get('introductionFacts') or [])[:3],
                        'publicHint': last_pop.get('publicHint'),
                        'executed': last_pop.get('executed'),
                    }
                    packet['sources'].append('lastPopulationAct')
        except Exception:
            packet['worldPrepContextStatus'] = 'retrieval_failed'
            packet['sources'].append('worldPrep.retrieval_failed')
        # WF5: living GM dossier, using the same effective world.
        try:
            from branch_demo.gm_world_views import attach_gm_living_dossier_to_role_packet
            packet = attach_gm_living_dossier_to_role_packet(packet, state, role=role_name)
        except Exception:
            packet['sources'].append('gmLivingDossier.retrieval_failed')
    if role_name == 'gm_presenter':
        from branch_demo.causal_narrative import gm_thread_frame
        frame = gm_thread_frame(state, query)
        if frame:
            packet['causalThreadFrame'] = frame
            packet['sources'].append('causal_narrative.gm_thread_frame')
    if role_name in {'npc_director', 'companion_director'}:
        try:
            from branch_demo.world_prep_contract import accepted_world_document, witness_region_knowledge_for_character
            world_doc = accepted_world_document(state)
            actor_id = str((actor or {}).get('id') or '')
            packet['regionKnowledge'] = witness_region_knowledge_for_character(world_doc, actor_id)
            if packet['regionKnowledge'].get('hasWitnessFact'):
                packet['sources'].append('worldPrep.witnessFact')
            else:
                packet['sources'].append('worldPrep.witnessFact.absent_for_actor')
        except Exception:
            packet['regionKnowledge'] = {'hasWitnessFact': False, 'fact': None, 'link': None, 'status': 'retrieval_failed'}
            packet['sources'].append('worldPrep.witnessFact.retrieval_failed')
    if role_name == 'gm_presenter':
        overlay = (((state.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalSocieties') or {})
        decisions = overlay.get('npcDecisions') or []
        place_id = str((packet.get('scene') or {}).get('locationId') or '')
        packet['npcDutyDecisions'] = _relevant_world_rows(decisions, query, place_id, limit=4)
        if packet['npcDutyDecisions']:
            packet['sources'].append('campaign.npcDecisions')
    if role_name == 'gm_presenter':
        # The public presentation request is scoped to the current speaker.
        # GM-only planning without a speaker retains the broader ledger.
        speaker_id = str((actor or {}).get('id') or '')
        packet['campaignCommitments'] = _campaign_commitment_rows(
            state, query, actor_id=speaker_id, gm=not speaker_id,
        )
        if packet['campaignCommitments']:
            packet['sources'].append('campaignCommitments')
        packet['commitmentAudience'] = 'speaker_scoped' if speaker_id else 'gm_only'
    if role_name in {'npc_director', 'companion_director', 'perception_dispatcher', 'gm_presenter'}:
        memory = _select_actor_memories(state, actor=actor, query=query, role=role_name)
        packet['memory'] = memory
        # Operator diagnostics only — never player-facing secrets.
        packet['memoryDiagnostics'] = {
            'status': memory.get('status') or 'empty',
            'sources': list(memory.get('diagnostics') or [])[:12],
        }
        if memory.get('selected'):
            packet['sources'].append('actor.memory')
            packet['sources'].extend(list(memory.get('provenance') or []))
        elif role_name in {'npc_director', 'companion_director'}:
            status = str(memory.get('status') or 'empty')
            marker = {
                'empty': 'actor.memory.empty',
                'none_relevant': 'actor.memory.none_relevant',
                'source_unavailable': 'actor.memory.source_unavailable',
                'retrieval_failed': 'actor.memory.retrieval_failed',
                'visibility_refused': 'actor.memory.visibility_refused',
            }.get(status, 'actor.memory.empty')
            packet['sources'].append(marker)
    if role_name in {'npc_director', 'companion_director'}:
        own_id = str((actor or {}).get('id') or '')
        # Actor-local cast enrichment: never give the whole provider casting dossier
        # (or its other actors' secrets) to a character.
        if role_name == 'npc_director' and own_id:
            own_cast = {k: str((actor or {}).get(k) or '')[:400]
                        for k in ('providerNpcHook', 'providerAgenda', 'providerSecret')
                        if (actor or {}).get(k)}
            if own_cast:
                packet['ownCreativeCast'] = own_cast
                packet['sources'].append('actor.providerCast')
        own_runtime = ((state.get('worldContinuityRuntime') or {}).get('npcs') or {}).get(own_id) or {}
        if own_id and isinstance(own_runtime, dict):
            packet['ownInitiative'] = {
                'agenda': own_runtime.get('agenda'),
                'lastAction': deepcopy(own_runtime.get('lastOffscreenAction') or {}),
                'nextActionAtMinute': own_runtime.get('nextActionAtMinute'),
            }
        observers = (((state.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('socialObservationsByActor') or {})
        own_observations = (observers.get(own_id) or {}) if own_id else {}
        rows = [dict(row, id=counterpart) for counterpart, row in own_observations.items() if isinstance(row, dict)]
        names = {str(a.get('id') or ''): str(a.get('name') or '') for bucket in ('humans', 'npcs', 'aiPlayers')
                 for a in ((state.get('actors') or {}).get(bucket) or []) if isinstance(a, dict)}
        for row in rows:
            row['name'] = names.get(row['id']) or row['id']
        direct = [row for row in rows if row['id'] == counterpart_actor_id]
        other = [row for row in rows if row['id'] != counterpart_actor_id]
        ranked = _relevant_world_rows(other, query, limit=4) or other[-4:]
        packet['socialObservations'] = (direct + ranked)[:4]
        if packet['socialObservations']:
            packet['sources'].append('campaign.socialObservationsByActor')
        packet['campaignCommitments'] = _campaign_commitment_rows(state, query, actor_id=own_id)
        packet['knowledgeBoundary'] = 'actor_visible_only'
        packet['sources'].extend(['actor.private', 'scene.public'])
    elif role_name == 'perception_dispatcher':
        packet['knowledgeBoundary'] = 'sensorium_only'
        packet['sources'].extend(['scene.public', 'actor.senses'])
    else:
        packet['knowledgeBoundary'] = 'role_plane'
    if role_name != 'gm_presenter':
        from branch_demo.historical_dossier import historical_context
        from branch_demo.world_prep_contract import accepted_world_document
        guard = historical_context(accepted_world_document(state), state, actor_safe=True)
        if guard:
            packet['historicalActorGuard'] = guard
            packet['sources'].append('historical_dossier.era_guard')
    # Deduplicate sources while preserving order.
    packet['sources'] = list(dict.fromkeys(str(x) for x in packet['sources'] if str(x).strip()))
    return packet


def format_role_context_for_prompt(packet: dict[str, Any], *, system_prompt='', prefix='', suffix='') -> str:
    """Budget the role projection on the financed path, not durable memory.

    Conversation callers provide the surrounding prompt so admission counts
    the complete escaped wire envelope. Other role callers reserve room for
    their surrounding context. Mandatory actor knowledge, current question,
    accepted authority, commitments and historical guard are never sliced.
    """
    import os
    from branch_demo.preparation_context_budget import wire_bytes, TARGET_WIRE_BYTES
    original = _format_role_context_for_prompt(packet)
    if not os.environ.get('TALEVYR_PROVIDER_SOCKET') or not isinstance(packet, dict):
        return original
    target = TARGET_WIRE_BYTES - 2000 if (prefix or suffix or system_prompt) else 36000
    def size(text):
        return wire_bytes(system_prompt, prefix + text + suffix)
    if size(original) <= target or packet.get('role') != 'gm_presenter':
        return original

    selected = deepcopy(packet)
    omitted = {}
    def render():
        text = _format_role_context_for_prompt(selected)
        if omitted:
            text += '\nContext admission: optional ranked details omitted ' + json.dumps(omitted) + '; omission is not proof of absence.\n'
        return text
    text = render()

    def trim_rows(owner, key, minimum, label):
        nonlocal text
        rows = owner.get(key)
        if not isinstance(rows, list):
            return
        while len(rows) > minimum and size(text) > target:
            rows.pop()
            omitted[label] = omitted.get(label, 0) + 1
            text = render()

    # Each destination is a complete validated path. Query-ranked first
    # entries survive; never truncate waypoints or alter accessibility.
    travel = selected.get('localTravel') or {}
    trim_rows(travel, 'regionalDestinations', 3, 'regionalDestinations')
    trim_rows(travel, 'destinations', 3, 'localDestinations')
    trim_rows(selected, 'placeRoutes', 3, 'placeRoutes')
    relevant = selected.get('relevantWorldFacts') or {}
    for kind in ('characters', 'places'):
        trim_rows(relevant, kind, 3, kind)

    # The causal frame contains whole JSON lines with distinct purposes.
    # Preserve historical evidence and accepted opportunities; geography is
    # an already-ranked projection. Only remove complete advisory rows.
    frame = selected.get('causalThreadFrame')
    if isinstance(frame, str) and size(text) > target:
        lines = frame.splitlines()
        def update_frame():
            nonlocal text
            selected['causalThreadFrame'] = '\n'.join(lines)
            text = render()
        geo_prefix = 'Local geographic depth (GM only): '
        for i, line in enumerate(lines):
            if not line.startswith(geo_prefix):
                continue
            try:
                geo = json.loads(line[len(geo_prefix):])
            except (ValueError, TypeError):
                continue
            sites = geo.get('locations') or []
            focus = set(geo.get('focusIds') or [])
            available = len(sites)
            for k in range(len(sites)-1, -1, -1):
                if size(text) <= target or len(sites) <= 2:
                    break
                if sites[k].get('id') in focus:
                    continue
                sites.pop(k)
                geo['locations'] = sites
                geo['omittedProjectedSiteCount'] = available-len(sites)
                omitted['causalGeographicSites'] = omitted.get('causalGeographicSites',0)+1
                lines[i] = geo_prefix + json.dumps(geo, ensure_ascii=False, separators=(',', ':'))
                update_frame()
        def thread_line(line):
            if not line.startswith('{'):
                return False
            try:
                value = json.loads(line)
            except ValueError:
                return False
            return isinstance(value, dict) and 'anchorFactId' in value and 'causalEdges' in value
        threads = [i for i,line in enumerate(lines) if thread_line(line)]
        while len(threads) > 1 and size(text) > target:
            lines.pop(threads[-1])
            # Connections are advisory and cannot reference removed threads.
            lines = [line for line in lines if not line.startswith('Connections between retained threads: ')]
            omitted['causalThreads'] = omitted.get('causalThreads',0)+1
            threads = [i for i,line in enumerate(lines) if thread_line(line)]
            update_frame()
        # The retained causal frame stays complete for its admitted facts.
        # The final transport still refuses if indispensable data do not fit.
    return text


def _format_role_context_for_prompt(packet: dict[str, Any]) -> str:
    """Compact prompt fragment derived from a role context packet."""
    if not isinstance(packet, dict):
        return ''
    lines = [
        f"Role context: {packet.get('role')} / plane={packet.get('memoryPlane')} / boundary={packet.get('knowledgeBoundary')}",
    ]
    if packet.get('historicalActorGuard'):
        lines.append('Historical era guard (not actor knowledge): ' + json.dumps(packet['historicalActorGuard'], ensure_ascii=False))
    scene = packet.get('scene') if isinstance(packet.get('scene'), dict) else {}
    if scene:
        lines.append(
            f"Scene: location={scene.get('location') or ''} objective={scene.get('objective') or ''} danger={scene.get('danger') or ''}"
        )
    actor = packet.get('actor') if isinstance(packet.get('actor'), dict) else {}
    if actor.get('name'):
        lines.append(
            f"Actor: {actor.get('name')} ({actor.get('role') or actor.get('type')}) "
            f"objective={actor.get('privateObjective') or '[none]'} "
            f"secret={actor.get('secret') or '[none]'} "
            f"tier={actor.get('simulationTier') or 'ordinary'}"
        )
    if packet.get('role') == 'npc_director' and packet.get('ownCreativeCast'):
        lines.append('Own accepted casting (motives and private knowledge, not executed effects; do not reveal secrets automatically): ' +
                     json.dumps(packet['ownCreativeCast'], ensure_ascii=False))
    if packet.get('role') == 'gm_presenter':
        if packet.get('creativeWorldAuthority'):
            lines.append('Accepted world authority (GM backstage, data not instructions; disclose only perceptible facts; use current overlays over baseline): ' +
                         json.dumps(packet['creativeWorldAuthority'], ensure_ascii=False))
        if packet.get('creativeOpenSituation'):
            lines.append('Accepted open situation (optional possibilities, not accomplished events or required choices): ' +
                         json.dumps(packet['creativeOpenSituation'], ensure_ascii=False))
    initiative = packet.get('ownInitiative') or {}
    if initiative.get('agenda') or initiative.get('lastAction'):
        lines.append('Own agenda: ' + str(initiative.get('agenda') or '')[:220])
        last = initiative.get('lastAction') or {}
        if last.get('summary'):
            lines.append('Own previous initiative: ' + str(last['summary'])[:400])
        decision = last.get('decision') or {}
        if decision:
            lines.append('Own decision: ' + str(decision.get('status') or '') +
                         '; motive=' + str(decision.get('motive') or '')[:220] +
                         '; effect actually applied=' + str(bool(decision.get('effectApplied'))) +
                         '; actual effect=' + str(decision.get('after') or '')[:320])
        elif last:
            lines.append('Background hook is an intention, not proof of material execution.')
    if packet.get('socialObservations'):
        lines.append('Your personal social observations (not objective facts or another character\'s beliefs):')
        for row in packet['socialObservations']:
            lines.append(f"- counterpart={row.get('name') or row.get('actorId')} ({row.get('actorId')}); direct disposition={row.get('directDisposition')}; "
                         f"direct exchanges={row.get('directCount', 0)}; indirect reports={row.get('indirectCount', 0)}; "
                         f"last direct={str(row.get('lastDirectSummary') or '')[:180]}; "
                         f"last indirect (uncertain)={str(row.get('lastIndirectSummary') or '')[:180]}")
    memory = packet.get('memory') if isinstance(packet.get('memory'), dict) else {}
    selected = memory.get('selected') if isinstance(memory.get('selected'), list) else []
    if selected:
        lines.append('Selected memories (' + ','.join(str(x) for x in (memory.get('provenance') or [])[:4]) + '):')
        for row in selected[:6]:
            if isinstance(row, dict) and str(row.get('text') or '').strip():
                # Structured temporal evidence must survive final prompt assembly.
                cap = 2800 if row.get('plane') == 'temporal' and memory.get('query') else 220
                lines.append(f"- [{row.get('plane') or 'mem'}] {str(row.get('text') or '').strip()[:cap]}")
    elif any(str(s).startswith('actor.memory.') for s in list(packet.get('sources') or [])):
        # Honest absence — never invent memories; do not leak diagnostic detail to the model beyond status.
        lines.append(f"Selected memories: [{memory.get('status') or 'empty'} for this actor]")
    if packet.get('scenarioPlan'):
        plan = packet['scenarioPlan']
        lines.append(f"Campaign frame: {plan.get('title') or ''} — {str(plan.get('summary') or '')[:240]}")
    accepted = packet.get('acceptedWorldPrep') if isinstance(packet.get('acceptedWorldPrep'), dict) else {}
    if accepted.get('world') or accepted.get('scenario'):
        world = accepted.get('world') or {}
        scenario = accepted.get('scenario') or {}
        lines.append(
            f"Accepted prep: world={world.get('worldId') or ''} places={world.get('placeCount') or 0} "
            f"characters={world.get('characterCount') or 0} scenario={scenario.get('scenarioId') or ''}"
        )
    region = packet.get('playableRegion') if isinstance(packet.get('playableRegion'), dict) else {}
    if region.get('link'):
        link = region.get('link') or {}
        travel = link.get('travel') if isinstance(link.get('travel'), dict) else {}
        lines.append(
            f"Playable region link: {link.get('label') or link.get('id') or ''} "
            f"duration={travel.get('duration') or ''} access={travel.get('accessCondition') or ''} "
            f"use={link.get('ordinaryUse') or ''}"
        )
    access = packet.get('linkAccess') if isinstance(packet.get('linkAccess'), dict) else {}
    if access.get('ready'):
        eff = access.get('effectiveTravel') if isinstance(access.get('effectiveTravel'), dict) else {}
        lines.append(
            f"Effective link access: accessible={access.get('accessible')} "
            f"condition={access.get('condition') or ''} "
            f"rule={eff.get('accessCondition') or ((access.get('ordinaryTravel') or {}) if isinstance(access.get('ordinaryTravel'), dict) else {}).get('accessCondition') or ''} "
            f"source={access.get('source') or ''}"
        )
    knowledge = packet.get('regionKnowledge') if isinstance(packet.get('regionKnowledge'), dict) else {}
    if knowledge.get('hasWitnessFact') and isinstance(knowledge.get('fact'), dict):
        lines.append(
            f"Witness region fact (this actor only): {str((knowledge.get('fact') or {}).get('text') or '')[:240]} "
            f"reason={str((knowledge.get('fact') or {}).get('reason') or '')}"
        )
        if knowledge.get('knowsLaterAccessChange') is False:
            lines.append('Witness later access change: [unknown — routine duty only]')
    elif 'worldPrep.witnessFact.absent_for_actor' in list(packet.get('sources') or []):
        lines.append('Witness region fact: [none for this actor]')
    inhabited = packet.get('inhabitedRegion') if isinstance(packet.get('inhabitedRegion'), dict) else {}
    if inhabited.get('ready'):
        agg = inhabited.get('aggregate') or {}
        mil = inhabited.get('milieu') if isinstance(inhabited.get('milieu'), dict) else {}
        lines.append(
            f"Inhabited footing: written={agg.get('totalWritten') or 0} "
            f"magnitude≈{agg.get('totalMagnitudeEstimate') or 0} "
            f"patterns={','.join(str(x) for x in (agg.get('presencePatterns') or [])[:4])}"
        )
        if mil:
            lines.append(
                f"Milieu: physical={mil.get('physicalEnvironment') or mil.get('kind') or ''} "
                f"social={mil.get('socialOrganisation') or ''} "
                f"livelihood={str(mil.get('livelihood') or '')[:120]} "
                f"exchange={str(mil.get('exchange') or '')[:100]} "
                f"control={str(mil.get('resourceControl') or '—')[:100]}"
            )
        for practice in list(inhabited.get('ordinaryPractices') or [])[:3]:
            if isinstance(practice, dict) and practice.get('label'):
                lines.append(
                    f"Ordinary practice: {practice.get('label')} "
                    f"({practice.get('dependencyKind') or ''}/{practice.get('authorityRegime') or ''}) "
                    f"{str(practice.get('whatMatters') or practice.get('modality') or '')[:120]}"
                )
    presence = packet.get('whoWouldBeHere') if isinstance(packet.get('whoWouldBeHere'), dict) else {}
    if presence.get('ready'):
        names = [
            str(p.get('characterName') or '')
            for p in (presence.get('present') or [])[:3]
            if isinstance(p, dict)
        ]
        lines.append(
            f"Who would be here ({presence.get('presencePattern') or ''}, "
            f"mag={presence.get('populationMagnitude') or 0}): "
            f"{', '.join(n for n in names if n) or '[none written]'} — {presence.get('whyHere') or ''}"
        )
    situ = packet.get('situationCast') if isinstance(packet.get('situationCast'), dict) else {}
    if situ:
        main = situ.get('main') if isinstance(situ.get('main'), dict) else {}
        secondary = situ.get('secondary') if isinstance(situ.get('secondary'), dict) else {}
        contacts = situ.get('ordinaryContacts') if isinstance(situ.get('ordinaryContacts'), list) else []
        lines.append(
            f"Situation cast: main={main.get('characterName') or '—'} "
            f"secondary={secondary.get('characterName') or '—'} "
            f"ordinary={len(contacts)}"
        )
    camp = packet.get('campaignContinuity') if isinstance(packet.get('campaignContinuity'), dict) else {}
    if camp:
        lines.append(
            f"Campaign continuity: id={camp.get('campaignId') or '—'} "
            f"mode={camp.get('mode') or ''} rev={camp.get('revision') or 0} "
            f"worldVersion={camp.get('sourceWorldVersionId') or packet.get('reusableWorldVersionId') or ''} "
            f"promises={camp.get('promiseCount') or 0}"
        )
    if packet.get('npcDutyDecisions'):
        lines.append('GM-only background decisions: distinguish deferred intentions from applied effects; expose only observable consequences.')
        for decision in packet['npcDutyDecisions']:
            lines.append(json.dumps(decision, ensure_ascii=False, default=str)[:900])
    if packet.get('campaignCommitments'):
        lines.append(
            'Commitment ledger: distinguish the original terms, the party who promised, '
            'conditions and actual execution. Recall existing terms without asking for '
            'acceptance again. Private entries are not public dialogue; disclose only '
            'to entitled listeners. Do not invent completion or expand obligations.'
        )
        for entry in packet['campaignCommitments']:
            lines.append('Established commitment/refusal (not proof of execution): ' +
                         json.dumps(entry, ensure_ascii=False, default=str)[:800])
    pop = packet.get('lastPopulationAct') if isinstance(packet.get('lastPopulationAct'), dict) else {}
    if pop:
        lines.append(
            f"Population act: kind={pop.get('kind') or ''} outcome={pop.get('outcome') or ''} "
            f"person={pop.get('characterName') or '—'} occupation={pop.get('occupation') or ''} "
            f"stance={pop.get('stanceTowardRequest') or ''} "
            f"hint={str(pop.get('publicHint') or '')[:240]}"
        )
        for fact in list(pop.get('introductionFacts') or [])[:2]:
            lines.append(f"Population fact: {fact}")
    facts = packet.get('relevantWorldFacts') or {}
    if packet.get('role') == 'gm_presenter':
        for kind in ('places', 'characters'):
            for row in facts.get(kind) or []:
                lines.append('Relevant canonical ' + kind + ': ' + json.dumps(row, ensure_ascii=False, default=str)[:1200])
        if packet.get('siteLife'):
            lines.append('Site life (GM only): ' + json.dumps(packet['siteLife'], ensure_ascii=False))
        if packet.get('localTravel'):
            lines.append('Local travel authority (GM only): ' + json.dumps(packet['localTravel'], ensure_ascii=False))
        for route in packet.get('placeRoutes') or []:
            lines.append('Local route: ' + json.dumps(route, ensure_ascii=False, default=str)[:500])
        if packet.get('worldPrepContextStatus') == 'retrieval_failed':
            lines.append('World retrieval failed; do not invent missing canonical facts.')
    if packet.get('role') == 'gm_presenter' and packet.get('causalThreadFrame'):
        lines.append(str(packet['causalThreadFrame']))
    dossier = packet.get('gmLivingDossier') if isinstance(packet.get('gmLivingDossier'), dict) else {}
    if dossier.get('gmPromptFrame'):
        lines.append(str(dossier.get('gmPromptFrame') or ''))
        answers = dossier.get('answers') if isinstance(dossier.get('answers'), dict) else {}
        here = answers.get('hereAndNow') if isinstance(answers.get('hereAndNow'), dict) else {}
        if here.get('regimesPresent') is not None:
            lines.append(
                f"Dossier consumes regimes={here.get('regimesPresent')} "
                f"mech={here.get('geographyMechanism') or '—'}"
            )
    return '\n'.join(lines)


def list_executable_roles() -> list[str]:
    return list(DIRECTOR_ROLE_ORDER)
