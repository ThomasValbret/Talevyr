"""Lot 68: local material economy, demographics and a durable causal ledger.

All quantities are integer amounts of a declared unit. Defaults are explicitly
fictional accounting assumptions, not geographic discoveries. The reusable
world is immutable; only campaign overlays advance. No LLM changes balances.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import math
import re

VERSION = 'material_economy_v1'
DAY = 1440
MAX_INPUT = 10**12
KINDS = {'economic_population', 'economic_balance', 'economic_trade',
         'economic_governance', 'economic_history'}
_TERRESTRIAL = {'terrestrial_breathable', 'terrestrial', 'breathable'}
_HABITAT = {'orbital_habitat', 'pressurized_habitat', 'microgravity_habitat'}
_BLOCKED_PRACTICES = {'suspended_pending_accord', 'renegotiation_required'}


def _id(*parts):
    return 'econ.' + hashlib.sha256('|'.join(map(str, parts)).encode()).hexdigest()[:24]


def _int(value, low=0, high=MAX_INPUT):
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def _token(value):
    return isinstance(value, str) and bool(re.fullmatch(r'[a-z][a-z0-9_-]{0,47}', value))


def _seeded(seed, place, key, low, high):
    digest = hashlib.sha256(f'{seed}|{place}|{key}'.encode()).digest()
    return low + int.from_bytes(digest[:8], 'big') % (high - low + 1)


def _rows(value):
    return [r for r in value if isinstance(r, dict)] if isinstance(value, list) else []


def _route_specs(world):
    """Existing canonical access or resolved authored/prepared travel links.

    A pair with a causal barrier never gains an alternative via a generic
    route summary. Directionality of ordinary routes is not invented.
    """
    network = _rows((world.get('causalGeographyNetwork') or {}).get('routes'))
    seen, causal_pairs = set(), set()
    for r in network:
        geo = r.get('causalSlice')
        if not isinstance(geo, dict) or not geo.get('ready'):
            continue
        for access in _rows(geo.get('accessRules')):
            if access.get('id') == r.get('accessId') and access.get('id') not in seen:
                seen.add(access['id'])
                causal_pairs.add(frozenset((access.get('fromPlaceId'), access.get('toPlaceId'))))
                yield {**r, 'routeKind': 'causal_access'}, access
    geo = world.get('causalGeography') or {}
    if geo.get('ready'):
        for access in _rows(geo.get('accessRules')):
            if access.get('id') and access['id'] not in seen:
                seen.add(access['id'])
                causal_pairs.add(frozenset((access.get('fromPlaceId'), access.get('toPlaceId'))))
                yield {'id': access['id'], 'durationHours': 1, 'routeKind': 'causal_access'}, access
    places = {str(p['id']): p for p in _rows(world.get('places')) if p.get('id')}
    ordinary = {}
    for origin, p in sorted(places.items()):
        for row in _rows(p.get('routes')):
            dest = str(row.get('toPlaceId') or '')
            if (world.get('historicalMode') == 'documented' and not _int(row.get('travelMinutes'), 0, 525600)):
                continue  # no invented travel duration in documented mode
            if (dest not in places or dest == origin or row.get('destinationStatus') != 'resolved'
                    or row.get('synthetic') or row.get('unexplored') or row.get('practicable') is False
                    or row.get('status') in {'proposed', 'planned', 'blocked'}
                    or row.get('existence') in {'proposed', 'planned', 'absent'}
                    or frozenset((origin, dest)) in causal_pairs):
                continue
            ordinary.setdefault((origin, dest), row)
    playable = (world.get('playableRegion') or {}).get('link') or {}
    seen_pairs = set()
    for (origin, dest), row in sorted(ordinary.items()):
        pair = frozenset((origin, dest))
        reverse = ordinary.get((dest, origin))
        # Combine only explicitly reciprocal routes with the same identity
        # (or neither direction has a separate identity).
        own_ref = str(row.get('linkId') or row.get('id') or '')
        reverse_ref = str((reverse or {}).get('linkId') or (reverse or {}).get('id') or '')
        reciprocal = reverse is not None and own_ref == reverse_ref
        if reciprocal and pair in seen_pairs:
            continue
        if reciprocal:
            seen_pairs.add(pair)
        playable_id = str(playable.get('id') or '') if pair == frozenset((playable.get('fromPlaceId'), playable.get('toPlaceId'))) else ''
        rid = str(own_ref or playable_id or _id(world.get('worldId'), origin, dest, 'resolved_route'))
        minutes = row.get('travelMinutes')
        hours = minutes / 60 if _int(minutes, 0, 525600) else row.get('durationHours', 1)
        route = {**row, 'id': rid, 'durationHours': hours, 'routeKind': 'accepted_place_route',
                 'playableLinkId': playable_id if rid == playable_id else '',
                 'reciprocal': reciprocal}
        access = {'id': _id(world.get('worldId'), origin, dest, 'resolved_access'),
                  'fromPlaceId': origin, 'toPlaceId': dest}
        yield route, access


def _practice_index(world):
    ordinary = {p['id']: p for p in _rows((world.get('inhabitedRegion') or {}).get('ordinaryPractices')) if p.get('id')}
    causal = {}
    for c in _rows((world.get('causalSocieties') or {}).get('communities')):
        p = c.get('practice') or {}
        if p.get('id'):
            causal[p['id']] = {**p, 'organizationRegime': c.get('organizationRegime'),
                               'communityId': c.get('id'),
                               'holderId': (c.get('responsibility') or {}).get('holderId')}
    return ordinary, causal


def _default_accounts(place, resident, eco, *, seed):
    """Generate planning numbers only for resident settlements, not transit visits."""
    pid = place['id']
    env = str(place.get('physicalEnvironment') or place.get('environment') or '').casefold()
    facts = [r for r in eco if pid in r.get('placeIds', [])]
    water_need = next((r for r in facts if r.get('kind') == 'water_management_need'), {})
    growing = next((r for r in facts if r.get('kind') == 'ecological_potential'), {})
    # A ration is a fictional resident-day unit, not litres, calories or a
    # statement of the existence of a farm, reservoir, mine or installation.
    if env in _TERRESTRIAL:
        specs = [('water', water_need, 55 if water_need.get('summary') == 'water_storage_or_supply_dependency' else 100),
                 ('provisions', growing, 55 if growing.get('summary') == 'limited_rainfed_growing_potential' else 95)]
    elif env in _HABITAT:
        specs = [('provisions', {}, 75), ('life_support_supplies', {}, 75)]
    else:
        specs = [('daily_supplies', {}, 95)]
    result = []
    for key, fact, center in specs:
        ratio = max(0, center + _seeded(seed, pid, key, -15, 25))
        result.append({'resourceKey': key, 'unit': key + '_resident_day',
                       'openingStock': resident * _seeded(seed, pid, key + ':stock', 3, 8),
                       'productionPerDay': resident * ratio // 100,
                       'consumptionPerResidentDay': 1, 'fixedConsumptionPerDay': 0,
                       'reserveDays': 3, 'tradable': True,
                       '_planningRatioPercent': ratio, '_ecologyFactId': fact.get('id')})
    return result


def attach_economic_model(world, *, seed=0):
    """Prepare a versioned immutable model after population and societies exist."""
    out = deepcopy(world)
    if (out.get('economicModel') or {}).get('ready'):
        return out
    region = out.get('inhabitedRegion') or {}
    places = {str(p['id']): p for p in _rows(out.get('places')) if p.get('id')}
    population = {str(p['id']): p for p in _rows(region.get('places')) if p.get('id')}
    ordinary, causal = _practice_index(out)
    eco = _rows((out.get('localEcology') or {}).get('facts'))
    demographic, accounts, issues = [], [], []
    wid = out.get('worldId') or 'world'
    for pid, p in sorted(places.items()):
        estimate = population.get(pid, {})
        if out.get('historicalMode') == 'documented' and not p.get('historicalPopulation'):
            continue  # unknown resident count is not zero
        resident = estimate.get('populationMagnitude', 0) if estimate.get('presencePattern') == 'resident' else 0
        if not _int(resident):
            resident = 0
        explicit = 'economyInputs' in p
        d = p.get('demographyInputs') or {}
        if not isinstance(d, dict):
            d = {}
        # The existing inhabited-region estimate remains authoritative. Never
        # count visitors, individual sheets or nested geographic aggregates twice.
        if not resident and not explicit:
            continue
        pop_id = _id(wid, pid, 'population')
        births = d.get('birthsPer1000Year', 0)
        deaths = d.get('deathsPer1000Year', 0)
        if not _int(births, 0, 1000) or not _int(deaths, 0, 1000):
            issues.append({'placeId': pid, 'reason': 'invalid_demography_rates'})
            births = deaths = 0
        workforce = d.get('workforceSharePermille', 600)
        household = d.get('householdSize', 4)
        if not _int(workforce, 0, 1000):
            workforce = 600
            issues.append({'placeId': pid, 'reason': 'invalid_workforce_share'})
        if not _int(household, 1, 1000):
            household = 4
            issues.append({'placeId': pid, 'reason': 'invalid_household_size'})
        demographic.append({'id': pop_id, 'placeId': pid, 'residents': resident,
                            'knownResidentsFloor': min(resident, max(0, int(estimate.get('writtenCount') or 0))),
                            'birthsPer1000Year': births, 'deathsPer1000Year': deaths,
                            'workforceSharePermille': workforce, 'householdSize': household,
                            'populationSource': estimate.get('populationProvenance') or 'inhabited_region_resident_estimate',
                            'historicalClaimId': (p.get('historicalPopulation') or {}).get('claimId'),
                            'demographicRatesSource': 'explicit_input' if d else 'unchanged_without_rates',
                            'workforceHouseholdSource': 'explicit_or_planning_assumption'})
        proposed = p.get('economyInputs') if explicit else _default_accounts(
            {**p, 'id': pid, 'physicalEnvironment': p.get('physicalEnvironment') or p.get('environment')
             or (out.get('milieuFacts') or {}).get('physicalEnvironment') or ''}, resident, eco, seed=seed)
        if not isinstance(proposed, list):
            issues.append({'placeId': pid, 'reason': 'economy_inputs_not_list'})
            continue
        keys = set()
        for row in proposed:
            if not isinstance(row, dict):
                issues.append({'placeId': pid, 'reason': 'account_not_object'})
                continue
            key, unit = row.get('resourceKey'), row.get('unit')
            amounts = {k: row.get(k, default) for k, default in (
                ('openingStock', None), ('productionPerDay', None),
                ('consumptionPerResidentDay', 0), ('fixedConsumptionPerDay', 0), ('reserveDays', 3))}
            valid = (_token(key) and _token(unit) and key not in keys
                     and all(_int(v) for v in amounts.values())
                     and amounts['reserveDays'] <= 365
                     and isinstance(row.get('tradable', True), bool))
            if not valid:
                issues.append({'placeId': pid, 'resourceKey': str(key)[:48], 'reason': 'invalid_or_duplicate_account'})
                continue
            practice_id = row.get('practiceId')
            if practice_id and (not isinstance(practice_id, str)
                                or (ordinary.get(practice_id) or causal.get(practice_id) or {}).get('placeId') != pid):
                issues.append({'placeId': pid, 'resourceKey': key, 'reason': 'unknown_or_nonlocal_practice'})
                continue
            # Exact resource matching only; a water crossing is not a potable
            # water monopoly. Without an explicit binding, no authority is invented.
            input_key = row.get('inputResourceKey')
            input_per = row.get('inputUnitsPerOutput', 0)
            if input_key is not None and (not _token(input_key) or input_key == key or not _int(input_per, 1)):
                issues.append({'placeId': pid, 'resourceKey': key, 'reason': 'invalid_production_input'})
                continue
            keys.add(key)
            source = ((p.get('physicalFactProvenance') or {}).get('economyInputs') or 'explicit_place_input') if explicit else 'procedural_model_assumption'
            account = {'id': _id(wid, pid, key), 'placeId': pid, 'populationId': pop_id,
                       'resourceKey': key, 'unit': unit, **amounts, 'source': source,
                       'tradable': row.get('tradable', True), 'practiceId': practice_id or '',
                       'inputResourceKey': input_key or '', 'inputUnitsPerOutput': input_per if input_key else 0,
                       'productionScalesWithPopulation': not explicit,
                       'planningRatioPercent': row.get('_planningRatioPercent') if not explicit else None,
                       'ecologyFactId': row.get('_ecologyFactId') if not explicit else None,
                       'historicalClaimId': p.get('historicalEconomyClaimId')}
            accounts.append(account)
    by_place_key = {(a['placeId'], a['resourceKey']): a for a in accounts}
    # A missing input cannot become free production. Preserve the account but
    # disable its recipe; emit a diagnostic rather than silently dropping stock.
    for a in accounts:
        if a['inputResourceKey']:
            origin = by_place_key.get((a['placeId'], a['inputResourceKey']))
            if not origin:
                a['productionDisabledReason'] = 'missing_input_account'
                issues.append({'placeId': a['placeId'], 'resourceKey': a['resourceKey'], 'reason': 'missing_input_account'})
            else:
                a['inputAccountId'] = origin['id']
    pop_by_id = {p['id']: p for p in demographic}
    links = []
    for route, access in _route_specs(out):
        origin, dest = str(access.get('fromPlaceId') or ''), str(access.get('toPlaceId') or '')
        if not origin or not dest or origin == dest:
            continue
        # A causal society practice that explicitly affects this access
        # activity may govern dispatch. An ordinary exchange practice on this
        # pair is useful social context, but does not confer a new veto.
        geo = route.get('causalSlice') or out.get('causalGeography') or {}
        activity_ids = {a['id'] for a in _rows(geo.get('activities'))
                        if a.get('requiresAccessId') == access['id']}
        route_practices = sorted(pid for pid, p in causal.items()
                                 if p.get('affectsActivityId') in activity_ids)
        exchange_practices = sorted(pid for pid, p in ordinary.items()
                                    if p.get('dependencyKind') == 'exchange'
                                    and {p.get('placeId'), p.get('linkedPlaceId')} == {origin, dest})
        for a in accounts:
            if a['placeId'] != origin or not a['tradable']:
                continue
            b = by_place_key.get((dest, a['resourceKey']))
            if not b or not b['tradable'] or b['unit'] != a['unit']:
                continue
            daily_a = _demand(a, pop_by_id[a['populationId']]['residents'])
            daily_b = _demand(b, pop_by_id[b['populationId']]['residents'])
            capacity = route.get('tradeCapacityPerDay')
            capacity_source = 'explicit_route_capacity' if _int(capacity) else 'procedural_per_resource_daily_capacity'
            if not _int(capacity):
                capacity = max(1, (daily_a + daily_b) // 2)
            hours = route.get('durationHours', 1)
            if not isinstance(hours, (int, float)) or isinstance(hours, bool) or not math.isfinite(hours) or not 0 <= hours <= 8760:
                hours = 1
            links.append({'id': _id(wid, access['id'], a['resourceKey']), 'routeId': route.get('id') or access['id'],
                          'accessId': access['id'], 'accountIds': [a['id'], b['id']],
                          'placeIds': [origin, dest], 'resourceKey': a['resourceKey'], 'unit': a['unit'],
                          'capacityPerDay': capacity, 'capacitySource': capacity_source,
                          'routePracticeIds': route_practices, 'exchangeContextIds': exchange_practices,
                          'routeKind': route.get('routeKind') or 'causal_access',
                          'playableLinkId': route.get('playableLinkId') or '',
                          'reciprocal': route.get('reciprocal', True),
                          'transitDays': max(1, math.ceil(hours / 24)),
                          'durationSource': 'daily_abstraction_of_baseline_route_duration'})
    if demographic or accounts or issues:
        out['economicModel'] = {'version': VERSION, 'ready': bool(demographic or accounts),
                                'demography': demographic, 'accounts': accounts, 'tradeLinks': links,
                                'issues': issues,
                                'assumptions': ['fictional_integer_units', 'resident_estimates_not_census',
                                                'daily_production_consumption_and_transport',
                                                'no_automatic_death_from_shortage', 'no_implied_price_or_currency']}
    return out


def _demand(account, residents):
    return account['fixedConsumptionPerDay'] + account['consumptionPerResidentDay'] * residents


def _initial(model, day=0):
    return {'version': VERSION, 'lastDay': day, 'startedDay': day,
            'stocks': {a['id']: a['openingStock'] for a in model['accounts']},
            'populations': {p['id']: {'residents': p['residents'], 'birthCarry': 0, 'deathCarry': 0}
                            for p in model['demography']},
            'shipments': [], 'days': [], 'events': [], 'lastBalances': {}}


def _runtime(world, state=None):
    model = world.get('economicModel') or {}
    continuity = (state or {}).get('campaignContinuity') or {}
    saved = (continuity.get('populationOverlays') or {}).get('materialEconomy')
    if isinstance(saved, dict) and saved.get('version') == VERSION:
        return saved  # Read-only callers do not copy the full historical journal.
    return _initial(model)


def _access_states(world, state):
    from branch_demo.causal_geography import effective_causal_geography
    result = {}
    for geo in [world.get('causalGeography')] + [
        r.get('causalSlice') for r in _rows((world.get('causalGeographyNetwork') or {}).get('routes'))]:
        if not isinstance(geo, dict) or not geo.get('ready'):
            continue
        current = effective_causal_geography({'causalGeography': geo}, state) or {}
        for a in _rows(current.get('accessRules')):
            result[a['id']] = {'open': a.get('practicable') is True, 'reason': a.get('reason') or ''}
    from branch_demo.world_prep_contract import effective_link_access
    playable = None
    for route, a in _route_specs(world):
        if route.get('routeKind') != 'accepted_place_route':
            continue
        accessible, reason = True, 'accepted_resolved_route'
        if route.get('playableLinkId'):
            if playable is None:
                playable = effective_link_access(state, world)
            if playable.get('linkId') == route['playableLinkId']:
                accessible = bool(playable.get('accessible'))
                reason = playable.get('blockedReason') or 'accepted_playable_link'
        if route.get('source') == 'regional_network_v1':
            from branch_demo.local_travel import _blocked
            if (_blocked(state or {},link=route['id'])
                    or _blocked(state or {},target=a['fromPlaceId'])
                    or _blocked(state or {},target=a['toPlaceId'])):
                accessible,reason=False,'regional_passage_closed'
        result[a['id']] = {'open': accessible, 'reason': reason}
    return result


def _practice_states(world, state):
    ordinary, causal = _practice_index(world)
    overlay = ((state or {}).get('campaignContinuity') or {}).get('populationOverlays') or {}
    result = {}
    for pid, p in ordinary.items():
        current = (overlay.get('practiceStates') or {}).get(pid) or {}
        result[pid] = {'status': 'changed' if current else 'active',
                       'modality': current.get('modality') or p.get('modality'),
                       'authorityRegime': p.get('authorityRegime'),
                       'registerOpen': current.get('accessMode') == 'public_register' or bool(p.get('registerOpen')),
                       'canModify': [{'characterId': r.get('characterId'), 'authority': r.get('authority')}
                                     for r in _rows(p.get('canModify'))]}
    for pid, p in causal.items():
        result[pid] = {'status': 'active', 'allocationRule': p.get('allocationRule'),
                       'authorityRegime': p.get('organizationRegime'), 'holderId': p.get('holderId')}
    for shift in _rows((overlay.get('causalSocieties') or {}).get('practiceShifts')):
        # Hourly background colour is not authorization to close a market.
        # Only an actual event or accepted initiative can change this gate.
        pid = shift.get('practiceId')
        if pid in causal and shift.get('kind') != 'offscreen_causal' and not shift.get('replaced') and not shift.get('validTo'):
            after = shift.get('after') or {}
            result[pid].update({'status': after.get('status') or 'active',
                                'allocationRule': after.get('allocationRule') or result[pid]['allocationRule'],
                                'changeId': shift.get('id')})
    return result


def _gate(link, accounts, access, practices):
    current = access.get(link['accessId']) or {}
    if not current.get('open'):
        return False, current.get('reason') or 'access_not_established'
    practice_ids = list(link.get('routePracticeIds') or []) + [accounts[aid]['practiceId'] for aid in link['accountIds']]
    for pid in practice_ids:
        if pid and (practices.get(pid) or {}).get('status') in _BLOCKED_PRACTICES:
            return False, 'allocation_accord_pending'
    return True, 'access_and_bound_practices_allow_dispatch'


def _event(runtime, day, kind, anchor, places, values, dependencies):
    ident = _id(day, kind, anchor)
    row = {'id': ident, 'day': day, 'eventKind': kind, 'anchorId': anchor,
           'placeIds': list(dict.fromkeys(places)), 'values': deepcopy(values),
           'dependsOn': list(dict.fromkeys(dependencies))}
    runtime['events'].append(row)
    return row


def _tick(model, runtime, *, day, access, practices, resident_floors):
    accounts = {a['id']: a for a in model['accounts']}
    links = {r['id']: r for r in model['tradeLinks']}
    pop = runtime['populations']
    events = []
    # Rates are explicit author/model inputs; no default population growth,
    # famine mortality or destruction of named actors.
    for p in model['demography']:
        row = pop[p['id']]
        before = row['residents']
        births, row['birthCarry'] = divmod(row['birthCarry'] + before * p['birthsPer1000Year'], 365000)
        deaths, row['deathCarry'] = divmod(row['deathCarry'] + before * p['deathsPer1000Year'], 365000)
        deaths = min(deaths, max(0, before - resident_floors.get(p['placeId'], p['knownResidentsFloor'])))
        row['residents'] = before + births - deaths
        if births or deaths:
            events.append(_event(runtime, day, 'demographic_change', p['id'], [p['placeId']],
                                 {'before': before, 'births': births, 'deaths': deaths, 'after': row['residents'],
                                  'scope': 'aggregate_no_named_actor_effect'}, [p['id']]))
    stocks = runtime['stocks']
    ledger = {aid: {'opening': stocks[aid], 'arrived': 0, 'produced': 0, 'usedAsInput': 0,
                    'consumed': 0, 'dispatched': 0, 'demand': _demand(a, pop[a['populationId']]['residents'])}
              for aid, a in accounts.items()}
    shipments = []
    # Already dispatched cargo remains real and in transit if a route closes.
    # No teleportation, cancellation, loss or second debit.
    for s in runtime['shipments']:
        link = links[s['linkId']]
        physical_open = bool((access.get(link['accessId']) or {}).get('open'))
        if day >= s['dueDay'] and physical_open:
            stocks[s['toAccountId']] += s['amount']
            ledger[s['toAccountId']]['arrived'] += s['amount']
            events.append(_event(runtime, day, 'shipment_arrived', s['id'], link['placeIds'],
                                 {'amount': s['amount'], 'unit': link['unit'], 'shipmentId': s['id'],
                                  'fromAccountId': s['fromAccountId'], 'toAccountId': s['toAccountId']},
                                 [link['id'], s['fromAccountId'], s['toAccountId']]))
        else:
            shipments.append(s)
    runtime['shipments'] = shipments
    # Input allocations use stock on hand before today's production, with
    # local consumption reserved first. No same-day cyclic free production.
    production = {}
    for aid in sorted(accounts):
        a = accounts[aid]
        amount = a['productionPerDay']
        if a['productionScalesWithPopulation']:
            base = next(p['residents'] for p in model['demography'] if p['id'] == a['populationId'])
            amount = amount * pop[a['populationId']]['residents'] // max(1, base)
        if a.get('productionDisabledReason'):
            amount = 0
        elif a.get('inputAccountId'):
            input_id = a['inputAccountId']
            available = max(0, stocks[input_id] - ledger[input_id]['demand'])
            amount = min(amount, available // a['inputUnitsPerOutput'])
            used = amount * a['inputUnitsPerOutput']
            stocks[input_id] -= used
            ledger[input_id]['usedAsInput'] += used
        production[aid] = amount
    for aid, amount in production.items():
        stocks[aid] += amount
        ledger[aid]['produced'] = amount
    for aid, row in ledger.items():
        consumed = min(stocks[aid], row['demand'])
        stocks[aid] -= consumed
        row['consumed'] = consumed
        row['unserved'] = row['demand'] - consumed
    # Trade is a real transfer with a per-link/per-resource daily capacity,
    # keeping reserves at the exporting place. Pending deliveries count once.
    incoming = {aid: 0 for aid in accounts}
    for s in shipments:
        incoming[s['toAccountId']] += s['amount']
    for lid, link in sorted(links.items()):
        allowed, reason = _gate(link, accounts, access, practices)
        if not allowed:
            continue
        a, b = link['accountIds']
        target = {aid: ledger[aid]['demand'] * accounts[aid]['reserveDays'] for aid in (a, b)}
        deficit = {aid: max(0, target[aid] - stocks[aid] - incoming[aid]) for aid in (a, b)}
        dst = min((a, b), key=lambda aid: (-deficit[aid], aid)) if link.get('reciprocal', True) else b
        src = b if dst == a else a
        amount = min(deficit[dst], max(0, stocks[src] - target[src]), link['capacityPerDay'])
        if amount <= 0:
            continue
        stocks[src] -= amount
        ledger[src]['dispatched'] += amount
        incoming[dst] += amount
        shipment = {'id': _id(lid, day, src, dst), 'linkId': lid, 'fromAccountId': src,
                    'toAccountId': dst, 'amount': amount, 'dispatchDay': day,
                    'dueDay': day + link['transitDays']}
        shipments.append(shipment)
        events.append(_event(runtime, day, 'shipment_dispatched', shipment['id'], link['placeIds'],
                             {'amount': amount, 'unit': link['unit'], 'shipmentId': shipment['id'],
                              'fromAccountId': src, 'toAccountId': dst, 'dueDay': shipment['dueDay'],
                              'gateReason': reason}, [lid, src, dst]))
    for aid, row in ledger.items():
        row['closing'] = stocks[aid]
        if row['closing'] != row['opening'] + row['arrived'] + row['produced'] - row['usedAsInput'] - row['consumed'] - row['dispatched'] or row['closing'] < 0:
            raise ValueError('economic_conservation_violation')
        old = runtime['lastBalances'].get(aid) or {}
        if bool(row['unserved']) != bool(old.get('unserved')):
            events.append(_event(runtime, day, 'shortage_began' if row['unserved'] else 'shortage_ended',
                                 aid, [accounts[aid]['placeId']],
                                 {'unit': accounts[aid]['unit'], 'unserved': row['unserved'],
                                  'demand': row['demand'], 'closingStock': row['closing']}, [aid]))
    runtime['lastBalances'] = ledger
    runtime['days'].append({'day': day, 'balances': deepcopy(ledger),
                            'inTransitTotalByAccount': incoming,
                            'events': [e['id'] for e in events]})
    runtime['lastDay'] = day
    return events


def advance_material_economy(state, world, *, previous_minute, current_minute):
    """Commit crossed elapsed-day boundaries once, atomically in campaign state."""
    model = (world or {}).get('economicModel') or {}
    if not model.get('ready') or current_minute <= previous_minute:
        return []
    previous_day, target = previous_minute // DAY, current_minute // DAY
    if target <= previous_day:
        return []
    from branch_demo.world_campaign_layers import ensure_campaign_continuity
    old_cont = state.get('campaignContinuity') or {}
    existing = (old_cont.get('populationOverlays') or {}).get('materialEconomy')
    # Old saves/newly enabled models start at the prior clock, never replay
    # unknown history. New worlds advance on the first full elapsed day.
    runtime = deepcopy(existing) if isinstance(existing, dict) and existing.get('version') == VERSION else _initial(model, previous_day)
    if runtime['lastDay'] >= target:
        return []
    access, practices = _access_states(world, state), _practice_states(world, state)
    # Later individualized residents also retain their identity; a statistical
    # death never removes an existing sheet or makes its resident count invalid.
    named = {}
    base_region = world.get('inhabitedRegion') or {}
    for row in _rows(base_region.get('inhabitants')) + _rows((old_cont.get('populationOverlays') or {}).get('inhabitantsAdded')):
        if row.get('id') and row.get('placeId'):
            named.setdefault(row['placeId'], set()).add(row['id'])
    resident_floors = {p['placeId']: max(p['knownResidentsFloor'], len(named.get(p['placeId'], set())))
                       for p in model['demography']}
    events = []
    for day in range(runtime['lastDay'] + 1, target + 1):
        events.extend(_tick(model, runtime, day=day, access=access, practices=practices, resident_floors=resident_floors))
    cont = ensure_campaign_continuity(state, seed=int(state.get('seed') or 0))
    cont.setdefault('populationOverlays', {})['materialEconomy'] = runtime
    state['campaignContinuity'] = cont
    return deepcopy(events)


def project_population(world, continuity):
    """Read model only: reuse the existing resident magnitude, not a second census."""
    model = world.get('economicModel') or {}
    saved = (continuity.get('populationOverlays') or {}).get('materialEconomy') or {}
    if not model.get('ready') or not saved.get('populations'):
        return
    region = world.get('inhabitedRegion') or {}
    by_place = {p['placeId']: p for p in model['demography']}
    for row in _rows(region.get('places')):
        spec = by_place.get(row.get('id'))
        if spec and row.get('presencePattern') == 'resident':
            row['baselinePopulationMagnitude'] = spec['residents']
            row['populationMagnitude'] = (saved['populations'].get(spec['id']) or {}).get('residents', spec['residents'])
    if isinstance(region.get('aggregate'), dict):
        region['aggregate']['totalMagnitudeEstimate'] = None if world.get('historicalMode') == 'documented' else sum(int(p.get('populationMagnitude') or 0) for p in _rows(region.get('places')))


def economic_facts(world, state=None):
    """Current read projection for GM/planner; bounded history, full durable ledger."""
    model = (world or {}).get('economicModel') or {}
    if not model.get('ready'):
        return []
    runtime = _runtime(world, state)
    practices, access = _practice_states(world, state), _access_states(world, state)
    accounts = {a['id']: a for a in model['accounts']}
    population = runtime['populations']
    pending = {aid: 0 for aid in accounts}
    for s in runtime['shipments']:
        pending[s['toAccountId']] += s['amount']
    facts = []
    for p in model['demography']:
        n = population[p['id']]['residents']
        facts.append({'id': p['id'], 'kind': 'economic_population', 'layer': 'material',
                      'placeIds': [p['placeId']],
                      'dependsOn': ['history.' + p['historicalClaimId']] if p.get('historicalClaimId') else [],
                      'summary': f"Simulated resident population: {n}; historical baseline provenance retained separately.",
                      'values': {'residents': n, 'baselineResidents': p['residents'],
                                 'estimatedWorkforce': n * p['workforceSharePermille'] // 1000,
                                 'estimatedHouseholds': (n + p['householdSize'] - 1) // p['householdSize'],
                                 'birthsPer1000Year': p['birthsPer1000Year'], 'deathsPer1000Year': p['deathsPer1000Year'],
                                 'workforceSharePermille': p['workforceSharePermille'], 'householdSize': p['householdSize'],
                                 'demographicRatesSource': p['demographicRatesSource'],
                                 'workforceHouseholdSource': p['workforceHouseholdSource'],
                                 'source': p['populationSource']}})
    for aid, a in accounts.items():
        stock = runtime['stocks'][aid]
        demand = _demand(a, population[a['populationId']]['residents'])
        last = runtime['lastBalances'].get(aid) or {}
        reserve = demand * a['reserveDays']
        planned = a['productionPerDay']
        if a['productionScalesWithPopulation']:
            base = next(p['residents'] for p in model['demography'] if p['id'] == a['populationId'])
            planned = planned * population[a['populationId']]['residents'] // max(1, base)
        if a.get('productionDisabledReason'):
            planned = 0
        status = 'shortage' if last.get('unserved') else 'low_reserve' if stock < reserve else 'surplus' if stock > reserve + demand else 'balanced'
        dependencies = [a['populationId']] + [a[k] for k in ('ecologyFactId', 'inputAccountId', 'practiceId') if a.get(k)]
        if a.get('historicalClaimId'):
            dependencies.append('history.' + a['historicalClaimId'])
        facts.append({'id': aid, 'kind': 'economic_balance', 'layer': 'material', 'placeIds': [a['placeId']],
                      'dependsOn': dependencies, 'status': status,
                      'summary': f"{a['resourceKey']}: stock {stock} {a['unit']}, demand {demand}/day, {status}.",
                      'values': {'resourceKey': a['resourceKey'], 'unit': a['unit'], 'stock': stock,
                                 'demandPerDay': demand, 'plannedProductionPerDay': planned,
                                 'plannedDailyBalance': planned - demand,
                                 'availableAboveReserve': max(0, stock - reserve),
                                 'reserveGapAfterPendingImports': max(0, reserve - stock - pending[aid]),
                                 'productionDisabledReason': a.get('productionDisabledReason'),
                                 'inputResourceKey': a['inputResourceKey'], 'inputUnitsPerOutput': a['inputUnitsPerOutput'],
                                 'lastProduced': last.get('produced'), 'lastConsumed': last.get('consumed'),
                                 'lastUnserved': last.get('unserved'), 'reserveTarget': reserve,
                                 'pendingImports': pending[aid], 'coverageDays': round(stock / demand, 2) if demand else None,
                                 'source': a['source'], 'asOfDay': runtime['lastDay']}})
        if a['practiceId']:
            current = practices.get(a['practiceId']) or {}
            facts.append({'id': _id(aid, 'governance'), 'kind': 'economic_governance', 'layer': 'institution',
                          'placeIds': [a['placeId']], 'dependsOn': [aid, a['practiceId']],
                          'summary': f"Allocation practice bound to {a['resourceKey']}; {current.get('status', 'unknown')}.",
                          'values': {'practiceId': a['practiceId'], **deepcopy(current)}})
    # Even absent a resource-specific authority, offer grounded institutional
    # situations from the actual local practices. Co-location is context only.
    ordinary, causal = _practice_index(world)
    bound_practices = {a['practiceId'] for a in accounts.values() if a['practiceId']}
    for pid, p in sorted({**ordinary, **causal}.items()):
        if pid in bound_practices:
            continue
        place = p.get('placeId')
        local_accounts = [a['id'] for a in accounts.values() if a['placeId'] == place]
        if not local_accounts:
            continue
        current = practices.get(pid) or {}
        facts.append({'id': _id(pid, 'local_governance'), 'kind': 'economic_governance', 'layer': 'institution',
                      'placeIds': [place], 'dependsOn': [pid],
                      'summary': f"Existing local practice: {p.get('label') or pid}; resource authority is not inferred.",
                      'values': {'practiceId': pid, 'contextAccountIds': local_accounts,
                                 'resourceBinding': 'local_context_only', **deepcopy(current)}})
    for link in model['tradeLinks']:
        opened, reason = _gate(link, accounts, access, practices)
        cargo = [s for s in runtime['shipments'] if s['linkId'] == link['id']]
        facts.append({'id': link['id'], 'kind': 'economic_trade', 'layer': 'material',
                      'placeIds': link['placeIds'], 'dependsOn': [*link['accountIds'], link['accessId'], *link.get('routePracticeIds', [])],
                      'status': 'open' if opened else 'blocked',
                      'summary': f"{link['resourceKey']} exchange: {reason}, pending cargo {sum(s['amount'] for s in cargo)} {link['unit']}.",
                      'values': {'resourceKey': link['resourceKey'], 'unit': link['unit'],
                                 'capacityPerDay': link['capacityPerDay'], 'capacitySource': link['capacitySource'],
                                 'transitDays': link['transitDays'], 'dispatchAllowed': opened, 'reason': reason,
                                 'accountIds': link['accountIds'], 'routeId': link['routeId'],
                                 'routeKind': link.get('routeKind'), 'accessId': link['accessId'],
                                 'reciprocal': link.get('reciprocal', True),
                                 'routePracticeIds': link.get('routePracticeIds', []),
                                 'exchangeContextIds': link.get('exchangeContextIds', []),
                                 'pendingCargo': sum(s['amount'] for s in cargo),
                                 'nextDueDay': min((s['dueDay'] for s in cargo), default=None)}})
    # Keep one recent event per event kind/affected account or link, plus
    # previously selected historical hooks. Do not delete the durable history.
    binding = (((state or {}).get('preparedScenario') or {}).get('providerScenarioPlan') or {}).get('causalThreadBinding') or {}
    pinned = set(binding.get('selectedIds') or [])
    seen = set()
    for e in reversed(runtime['events']):
        # Shipments have distinct IDs; group by their actual route/account refs.
        key = (e['eventKind'], tuple(e['dependsOn']))
        hook_id = 'econhook.' + e['id']
        if key in seen and hook_id not in pinned:
            continue
        seen.add(key)
        facts.append({'id': e['id'], 'kind': 'economic_history', 'layer': 'history',
                      'placeIds': e['placeIds'], 'dependsOn': e['dependsOn'],
                      'summary': f"Recorded day {e['day']}: {e['eventKind']}.",
                      'values': {'day': e['day'], 'eventKind': e['eventKind'], **deepcopy(e['values'])}})
    return facts


_ANGLES = {
    'economic_population': ['daily routines and household obligations', 'workforce and ordinary skills', 'intergenerational or personal relationships'],
    'economic_balance': ['availability and ordinary consumption', 'distribution, obligations and fairness', 'practical alternatives or productive opportunity'],
    'economic_trade': ['transport, route and delivery conditions', 'exchange partners and negotiation', 'waiting, substitution or cooperation'],
    'economic_governance': ['who can decide and who needs consent', 'competing interpretations of the allocation', 'participation, refusal or negotiation'],
    'economic_history': ['material trace or record of an actual change', 'people affected differently', 'present consequences or unresolved obligations'],
}


def _opening_angles(fact):
    """Select affordance questions from actual state, never fabricate an event."""
    k, v = fact['kind'], fact.get('values') or {}
    if k == 'economic_balance':
        status = fact.get('status')
        if status == 'shortage':
            return ['investigate the recorded unmet demand and distinguish it from rumour',
                    'negotiate access, priorities or substitution without assuming consent',
                    'personal ties and obligations strained by an actual shortfall']
        if status == 'surplus':
            return ['a non-crisis opportunity for exchange, gifts or joint work',
                    'who maintains or can legitimately distribute the reserve',
                    'relationships and competing uses of a real surplus']
        if v.get('inputResourceKey'):
            return ['find or negotiate the actual production input',
                    'observe the work and its practical limits', 'cooperate or seek an alternative recipe']
        return ['ordinary routines around this resource', 'verify reserves or investigate a discrepancy only if established',
                'personal encounters through production, service or exchange']
    if k == 'economic_trade':
        if not v.get('dispatchAllowed'):
            return ['inspect the actual access or institutional gate', 'negotiate, wait or seek an existing alternative',
                    'personal and commercial obligations affected by the delay']
        if v.get('pendingCargo'):
            return ['a scheduled meeting or task around a shipment still in transit',
                    'check its actual due date or evidence of dispatch', 'cooperation or rivalry over future delivery']
    if k == 'economic_governance' and v.get('registerOpen'):
        return ['consult the existing open register without inventing entries',
                'compare participant interests and authority', 'ordinary encounters around public access']
    if k == 'economic_history':
        return ['consult the dated ledger record, not a fictional witness confession',
                'explore how different people may interpret the same actual change',
                'follow the present consequences without replaying the past event']
    return _ANGLES[k]


def economic_hook_rows(facts):
    """All meaningful anchors retained; prompt admission is a separate decision."""
    return [{'id': 'econhook.' + f['id'], 'factId': f['id'], 'factKind': f['kind'],
             'factLayer': f['layer'], 'kind': 'material_difficulty' if f.get('status') in {'shortage', 'blocked'} else 'opportunity',
             'title': f['kind'], 'playerFacing': f['summary'],
             'placeIds': f['placeIds'], 'angles': _opening_angles(f),
             'ignorable': True, 'discardDoesNotEraseFact': True,
             'provenance': 'derived_from_accepted_economic_model_or_recorded_ledger',
             'validationStatus': 'accepted'}
            for f in facts if f.get('kind') in KINDS]


def economic_overview(world, state=None, *, place_ids=(), limit=8):
    facts = economic_facts(world, state)
    if not facts:
        return {}
    focus = set(str(x) for x in place_ids if x)
    priority = {'shortage': 4, 'blocked': 3, 'low_reserve': 2, 'surplus': 1}
    facts.sort(key=lambda f: (-int(bool(focus.intersection(f['placeIds']))),
                              -priority.get(f.get('status'), 0), f['kind'], f['id']))
    # Admit diverse dimensions, then fill by relevance, not first N accounts.
    chosen = []
    for kind in ('economic_balance', 'economic_trade', 'economic_governance', 'economic_population', 'economic_history'):
        row = next((f for f in facts if f['kind'] == kind and (not focus or focus.intersection(f['placeIds']))), None)
        if row and len(chosen) < limit:
            chosen.append(row)
    for f in facts:
        if len(chosen) >= limit:
            break
        if f not in chosen:
            chosen.append(f)
    return {'facts': [{k: f[k] for k in ('id', 'kind', 'placeIds', 'summary', 'values')} for f in chosen],
            'availableFactCount': len(facts),
            'rule': 'Quantities are model estimates or recorded transactions in declared units; do not convert into invented money or actual outcomes. Use local, perceptible implications, not compulsory crises.'}
