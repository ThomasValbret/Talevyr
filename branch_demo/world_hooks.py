"""WorldForge WF6 — play hooks (amorces) derived from accepted world facts.

Hooks are ignorable invitations: discarding a hook never deletes the underlying
fact. The same fact can surface under multiple play-genre facets without
changing canon.
"""
from __future__ import annotations

import hashlib
import re
from copy import deepcopy
from typing import Any

from branch_demo.world_prep_contract import stable_id


HOOKS_VERSION = 'world_hooks_v1'
SIMULATED_PROVIDER = 'simulated_local_v1'

PLAY_FACETS = (
    'investigation',
    'romance',
    'politics',
    'exploration',
)

FACET_FRAMES = {
    'investigation': {
        'fr': 'Qui a laissé cette trace, et que prouve-t-elle vraiment ?',
        'en': 'Who left this trace, and what does it actually prove?',
    },
    'romance': {
        'fr': 'Quel lien personnel se noue autour de cette contrainte partagée ?',
        'en': 'What personal bond forms around this shared constraint?',
    },
    'politics': {
        'fr': 'Qui gagne ou perd si cette règle locale bascule ?',
        'en': 'Who gains or loses if this local rule shifts?',
    },
    'exploration': {
        'fr': 'Où mène ce passage si l’on teste la contrainte plutôt que de l’éviter ?',
        'en': 'Where does this passage lead if you test the constraint instead of avoiding it?',
    },
}


def _norm(value: Any) -> str:
    return str(value or '').casefold().strip()


def _local_seed(*parts: str, base: int = 0) -> int:
    material = '|'.join([*(str(p) for p in parts), str(base), HOOKS_VERSION])
    return int(hashlib.sha256(material.encode('utf-8')).hexdigest()[:8], 16)


def collect_accepted_facts(
    world_doc: dict[str, Any],
    state: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Gather durable accepted facts that may seed ignorable hooks."""
    facts: list[dict[str, Any]] = []
    if not isinstance(world_doc, dict):
        return facts

    from branch_demo.causal_geography import causal_geography_document
    from branch_demo.causal_societies import causal_societies_document

    geo = causal_geography_document(world_doc) or {}
    if geo.get('ready'):
        for c in geo.get('constraints') or []:
            if isinstance(c, dict) and c.get('id'):
                facts.append({
                    'id': c['id'],
                    'kind': 'material_constraint',
                    'layer': 'material',
                    'summary': f"constraint:{c.get('kind') or c.get('id')}={c.get('level') or c.get('value') or ''}",
                    'placeIds': list(c.get('placeIds') or []),
                })
        for a in geo.get('accessRules') or []:
            if isinstance(a, dict) and a.get('id'):
                facts.append({
                    'id': a['id'],
                    'kind': 'access_rule',
                    'layer': 'material',
                    'summary': f"access practicable={a.get('practicable')} via {a.get('dependsOn') or []}",
                    'placeIds': list(a.get('placeIds') or []),
                })
    for row in world_doc.get('settlementFoundations') or []:
        if not isinstance(row, dict):
            continue
        for why in row.get('whyHere') or []:
            if not isinstance(why, dict):
                continue
            fid = stable_id('fact', str(row.get('placeId') or ''), str(why.get('kind') or ''), digest='found')
            facts.append({
                'id': fid,
                'kind': 'settlement_foundation',
                'layer': 'material',
                'summary': f"whyHere:{why.get('kind')}:{why.get('detail') or why.get('ref') or ''}",
                'placeIds': [row.get('placeId')],
            })

    soc = causal_societies_document(world_doc) or {}
    if soc.get('ready'):
        for com in soc.get('communities') or []:
            if not isinstance(com, dict):
                continue
            facts.append({
                'id': str(com.get('id') or ''),
                'kind': 'community_regime',
                'layer': 'institution',
                'summary': f"regime:{com.get('organizationRegime')} practice:{(com.get('practice') or {}).get('allocationRule')}",
                'placeIds': [com.get('placeId')],
                'communityId': com.get('id'),
            })
            for m in com.get('members') or []:
                if isinstance(m, dict) and m.get('id') and m.get('position') != 'peripheral_member':
                    facts.append({
                        'id': str(m['id']),
                        'kind': 'relation_holder',
                        'layer': 'institution',
                        'summary': f"{m.get('name')} as {m.get('position')} ({com.get('organizationRegime')})",
                        'placeIds': [m.get('placeId')],
                        'communityId': com.get('id'),
                    })
        for e in (soc.get('historicalEvents') or [])[:4]:
            if isinstance(e, dict) and e.get('id'):
                facts.append({
                    'id': e['id'],
                    'kind': 'baseline_history',
                    'layer': 'history',
                    'summary': f"{e.get('kind')} @ {e.get('dated')} trace={(e.get('materialTrace') or {}).get('kind')}",
                    'placeIds': [(e.get('materialTrace') or {}).get('placeId')],
                })

    if isinstance(state, dict):
        overlay = ((state.get('campaignContinuity') or {}).get('populationOverlays') or {}).get('causalSocieties') or {}
        for a in (overlay.get('accessModifiers') or [])[-4:]:
            if isinstance(a, dict) and a.get('id'):
                facts.append({
                    'id': a['id'],
                    'kind': 'access_modifier',
                    'layer': 'campaign',
                    'summary': f"accessModifier:{a.get('modifier')}",
                    'placeIds': [],
                    'communityId': a.get('communityId'),
                })
        for r in (overlay.get('rumourTransmissions') or [])[-3:]:
            if isinstance(r, dict) and r.get('id'):
                facts.append({
                    'id': r['id'],
                    'kind': 'rumour',
                    'layer': 'belief',
                    'summary': str(r.get('summary') or 'rumour')[:200],
                    'placeIds': [],
                })
    ecology = world_doc.get('localEcology') or {}
    for row in list(ecology.get('facts') or []) + list(ecology.get('routeFactors') or []):
        if isinstance(row, dict) and row.get('id'):
            facts.append({**deepcopy(row), 'layer': 'material'})
    from branch_demo.material_economy import economic_facts
    facts.extend(economic_facts(world_doc, state))
    from branch_demo.historical_dossier import historical_facts
    facts.extend(historical_facts(world_doc, state))
    # Deduplicate by id.
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for f in facts:
        fid = str(f.get('id') or '')
        if not fid or fid in seen:
            continue
        seen.add(fid)
        out.append(f)
    return out


def _hook_kind_for_fact(fact: dict[str, Any]) -> str:
    kind = str(fact.get('kind') or '')
    return {
        'material_constraint': 'material_difficulty',
        'access_rule': 'material_difficulty',
        'access_modifier': 'material_difficulty',
        'settlement_foundation': 'opportunity',
        'community_regime': 'relation',
        'relation_holder': 'relation',
        'baseline_history': 'rumour',
        'rumour': 'rumour',
    }.get(kind, 'opportunity')


def facet_hook_for_fact(
    fact: dict[str, Any],
    *,
    facet: str,
    language: str = 'fr',
) -> dict[str, Any]:
    """Same fact, different play-genre framing — canon unchanged."""
    facet_key = facet if facet in PLAY_FACETS else 'exploration'
    french = str(language).lower().startswith('fr')
    frame = FACET_FRAMES[facet_key]['fr' if french else 'en']
    return {
        'facet': facet_key,
        'playerFacing': frame,
        'factId': fact.get('id'),
        'factKind': fact.get('kind'),
        'factSummary': fact.get('summary'),
        'canonUnchanged': True,
    }


def generate_play_hooks_from_facts(
    world_doc: dict[str, Any],
    state: dict[str, Any] | None = None,
    *,
    seed: int = 0,
    language: str = 'fr',
    limit: int = 8,
    facets: list[str] | None = None,
) -> dict[str, Any]:
    """Build ignorable hooks from accepted facts; optional multi-facet expansion."""
    all_facts = collect_accepted_facts(world_doc, state)
    from branch_demo.material_economy import KINDS, economic_hook_rows
    from branch_demo.historical_dossier import HISTORICAL_KINDS, historical_hook_rows
    economic = [f for f in all_facts if f.get('kind') in KINDS]
    historical = [f for f in all_facts if f.get('kind') in HISTORICAL_KINDS]
    facts = [f for f in all_facts if f.get('kind') not in KINDS | HISTORICAL_KINDS]
    world_id = str((world_doc or {}).get('worldId') or 'world')
    french = str(language).lower().startswith('fr')
    chosen_facets = [f for f in (facets or list(PLAY_FACETS)) if f in PLAY_FACETS] or list(PLAY_FACETS)
    hooks: list[dict[str, Any]] = []
    # Reserve room for ecological openings before a long list of institutional details.
    ecological = [f for f in facts if f.get('kind') in {'water_management_need', 'ecological_potential', 'route_relief_cost'}]
    ecological.sort(key=lambda f: {'route_relief_cost': 0, 'water_management_need': 1,
                                   'ecological_potential': 2}[f['kind']])
    capacity = max(1, int(limit))
    if ecological and capacity >= 3:
        # Distinct kinds before duplicate relief factors: never lose the
        # material water-management opening to two routes on the same terrain.
        diverse = []
        for kind in ('route_relief_cost', 'water_management_need', 'ecological_potential'):
            candidate = next((f for f in ecological if f['kind'] == kind), None)
            if candidate:
                diverse.append(candidate)
        reserved = (diverse + [f for f in ecological if f not in diverse])[:min(2, capacity - 2)]
        reserved_ids = {f['id'] for f in reserved}
        ordinary = [f for f in facts if f['id'] not in reserved_ids]
        chosen = ordinary[:capacity - len(reserved)] + reserved
    else:
        chosen = facts[:capacity]
    for i, fact in enumerate(chosen):
        hook_kind = _hook_kind_for_fact(fact)
        hid = stable_id('hook', world_id, str(fact.get('id') or i), digest=f'{seed:x}-{i}')
        if french:
            title = {
                'opportunity': 'Une ouverture locale',
                'rumour': 'Un écho qui circule',
                'material_difficulty': 'Une difficulté matérielle',
                'relation': 'Une relation qui compte',
            }.get(hook_kind, 'Une amorce')
            body = f"{title} : {fact.get('summary')}"
        else:
            title = {
                'opportunity': 'A local opening',
                'rumour': 'A circulating echo',
                'material_difficulty': 'A material difficulty',
                'relation': 'A relation that matters',
            }.get(hook_kind, 'A hook')
            body = f"{title}: {fact.get('summary')}"
        facet_rows = [
            facet_hook_for_fact(fact, facet=fac, language=language)
            for fac in chosen_facets
        ]
        hooks.append({
            'id': hid,
            'kind': hook_kind,
            'title': title,
            'playerFacing': body[:400],
            'factId': fact.get('id'),
            'factKind': fact.get('kind'),
            'factLayer': fact.get('layer'),
            'placeIds': list(fact.get('placeIds') or []),
            'communityId': fact.get('communityId'),
            'ignorable': True,
            'discardDoesNotEraseFact': True,
            'facets': facet_rows,
            'localSeed': _local_seed(hid, base=seed),
            'producerVersion': HOOKS_VERSION,
            'provenance': 'derived_from_accepted_facts',
            'validationStatus': 'accepted',
            'provider': SIMULATED_PROVIDER,
        })
    by_id = {f['id']: f for f in economic + historical}
    for hook in economic_hook_rows(economic) + historical_hook_rows(historical):
        fact = by_id[hook['factId']]
        hook.update({'facets': [facet_hook_for_fact(fact, facet=fac, language=language) for fac in chosen_facets],
                     'localSeed': _local_seed(hook['id'], base=seed), 'producerVersion': HOOKS_VERSION,
                     'provider': SIMULATED_PROVIDER})
        hooks.append(hook)
    return {
        'version': HOOKS_VERSION,
        'ready': bool(hooks),
        'provider': SIMULATED_PROVIDER,
        'factCount': len(all_facts),
        'hookCount': len(hooks),
        'hooks': hooks,
        'facets': list(chosen_facets),
        'localSeed': _local_seed(world_id, 'hooks', base=seed),
    }


def discard_hook(
    hooks_doc: dict[str, Any],
    *,
    hook_id: str,
) -> dict[str, Any]:
    """Mark a hook discarded without touching the referenced fact."""
    out = deepcopy(hooks_doc) if isinstance(hooks_doc, dict) else {'hooks': []}
    for h in out.get('hooks') or []:
        if isinstance(h, dict) and str(h.get('id') or '') == str(hook_id or ''):
            h['discarded'] = True
            h['ignorable'] = True
            h['discardDoesNotEraseFact'] = True
    out['discardedHookIds'] = [
        str(h.get('id'))
        for h in (out.get('hooks') or [])
        if isinstance(h, dict) and h.get('discarded')
    ]
    return out


def attach_play_hooks(
    world_doc: dict[str, Any],
    state: dict[str, Any] | None = None,
    *,
    seed: int = 0,
    language: str = 'fr',
) -> dict[str, Any]:
    """Attach hooks document onto the world without mutating source facts."""
    out = deepcopy(world_doc) if isinstance(world_doc, dict) else {}
    # Snapshot facts before hooks for integrity checks.
    facts_before = [f.get('id') for f in collect_accepted_facts(out, state)]
    hooks_doc = generate_play_hooks_from_facts(out, state, seed=seed, language=language)
    out['playHooks'] = hooks_doc
    facts_after = [f.get('id') for f in collect_accepted_facts(out, state)]
    hooks_doc['factsUnchanged'] = facts_before == facts_after
    out['playHooks'] = hooks_doc
    return out


_NAME_RE = re.compile(r'\b([A-ZÉÈÊÀÂÙÛÔÎÇ][\wÉÈÊÀÂÙÛÔÎÇéèêàâùûôîç-]{2,})\b')


def mask_proper_names(payload: Any, *, prefix: str = 'W') -> Any:
    """Replace proper-name-like tokens for masked structural comparison."""
    if isinstance(payload, dict):
        return {k: mask_proper_names(v, prefix=prefix) for k, v in payload.items()}
    if isinstance(payload, list):
        return [mask_proper_names(v, prefix=prefix) for v in payload]
    if isinstance(payload, str):
        counter = {'n': 0}
        mapping: dict[str, str] = {}

        def repl(match: re.Match[str]) -> str:
            token = match.group(1)
            # Keep known technical tokens.
            if token in {
                'True', 'False', 'None', 'Y', 'REGIME', 'LAYER', 'CAUSE',
            } or token.isupper():
                return token
            low = token.casefold()
            if low in {
                'collective', 'contractual', 'kinship', 'household', 'stewardship',
                'exchange', 'assembly', 'passage', 'module', 'dock', 'pressure',
            }:
                return token
            if token not in mapping:
                counter['n'] += 1
                mapping[token] = f'{prefix}{counter["n"]}'
            return mapping[token]

        return _NAME_RE.sub(repl, payload)
    return payload


def masked_mechanical_export(world_doc: dict[str, Any]) -> dict[str, Any]:
    """Export mechanical signature with names masked for bench comparison."""
    from branch_demo.causal_geography import network_mechanical_signature
    from branch_demo.causal_societies import mechanical_society_signature, society_history_signature
    from branch_demo.gm_world_views import gm_world_view

    raw = {
        'worldId': world_doc.get('worldId'),
        'title': world_doc.get('title'),
        'geography': network_mechanical_signature(world_doc),
        'societies': mechanical_society_signature(world_doc),
        'history': society_history_signature(world_doc),
        'hooks': {
            'count': len((world_doc.get('playHooks') or {}).get('hooks') or []),
            'kinds': sorted({
                h.get('kind')
                for h in ((world_doc.get('playHooks') or {}).get('hooks') or [])
                if isinstance(h, dict)
            }),
        },
        'gmView': {
            'regimes': ((gm_world_view(None, world_doc, viewer_role='gm').get('societies') or {}).get('regimes')),
            'mechanism': ((gm_world_view(None, world_doc, viewer_role='gm').get('geography') or {}).get('mechanism')),
        },
    }
    return mask_proper_names(raw, prefix='W')


def build_wf6_bench(*, profile: str, seed: int, language: str = 'fr') -> dict[str, Any]:
    """Deterministic benches A–E for qualification prep (simulated only)."""
    from branch_demo.causal_societies import build_wf4_bench

    # Map WF6 letters onto WF3/4 profiles; D = contemporary-like via contractual-heavy B.
    mapping = {
        'A': 'A',
        'B': 'B',
        'C': 'C',
        'D': 'B',  # kinship/contemporary-leaning social depth
        'E': 'E',
    }
    key = mapping.get(profile, profile)
    world = build_wf4_bench(profile=key, seed=seed, language=language)
    world = attach_play_hooks(world, seed=seed, language=language)
    world['wf6Profile'] = profile
    return world


def compare_masked_benches(benches: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Structural diversity check across masked bench exports."""
    exports = {k: masked_mechanical_export(v) for k, v in benches.items()}
    regimes = {
        k: tuple((exports[k].get('societies') or {}).get('regimes') or [])
        for k in exports
    }
    mechanisms = {
        k: (exports[k].get('gmView') or {}).get('mechanism')
        or ((exports[k].get('geography') or {}).get('mechanisms') or [None])[:1]
        for k in exports
    }
    hook_kinds = {
        k: tuple((exports[k].get('hooks') or {}).get('kinds') or [])
        for k in exports
    }
    distinct_regime_sets = len(set(regimes.values()))
    return {
        'benchCount': len(exports),
        'distinctRegimeSets': distinct_regime_sets,
        'regimes': {k: list(v) for k, v in regimes.items()},
        'mechanisms': mechanisms,
        'hookKinds': {k: list(v) for k, v in hook_kinds.items()},
        'structurallyDiverse': distinct_regime_sets >= 2,
        'exports': exports,
    }
