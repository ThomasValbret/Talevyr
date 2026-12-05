"""Bounded local ecology derived from accepted physical inputs, not genre names.

Values are planning estimates, not a meteorological simulation or inventory.
Do not infer a river, a crop stock, a road, or a functioning installation from
climate suitability. Existing geographic access and author choices retain authority.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
import math
from typing import Any

VERSION = 'local_ecology_v1'
FIELDS = ('terrain', 'climate', 'elevationM', 'annualPrecipitationMm', 'meanTemperatureC')
_TERRAIN = {'plain': (0, 250), 'plains': (0, 250), 'hills': (250, 900),
            'mountain': (900, 3200), 'mountains': (900, 3200), 'plateau': (500, 1800)}
_CLIMATE = {'arid': (50, 250, 15, 30), 'temperate': (500, 1200, 7, 17),
            'tropical': (1200, 2600, 20, 30), 'polar': (80, 350, -25, 0)}
_TERRESTRIAL = {'terrestrial_breathable', 'terrestrial', 'breathable'}


def _id(*parts):
    return 'eco.' + hashlib.sha256('|'.join(map(str, parts)).encode()).hexdigest()[:20]


def _draw(seed, pid, field, bounds):
    raw = hashlib.sha256(f'{seed}|{pid}|{field}'.encode()).digest()
    low, high = bounds
    return low + int.from_bytes(raw[:8], 'big') % (high - low + 1)


def _number(value, lower, upper):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and lower <= value <= upper


def attach_local_ecology(world, *, seed=0):
    out = deepcopy(world)
    if (out.get('localEcology') or {}).get('ready'):
        return out
    rows = []
    for p in out.get('places') or []:
        if not isinstance(p, dict) or not p.get('id'):
            continue
        pid = str(p['id'])
        env = str(p.get('physicalEnvironment') or p.get('environment') or '').strip().casefold()
        if env not in _TERRESTRIAL:
            continue
        terrain = str(p.get('terrain') or '').casefold()
        climate = str(p.get('climate') or '').casefold()
        terrain_range = _TERRAIN.get(terrain)
        climate_range = _CLIMATE.get(climate)
        values, provenance = {}, {}
        candidates = (
            ('elevationM', -500, 9000, terrain_range),
            ('annualPrecipitationMm', 0, 15000, climate_range[:2] if climate_range else None),
            ('meanTemperatureC', -90, 60, climate_range[2:] if climate_range else None),
        )
        for field, low, high, bounds in candidates:
            if field in p:
                if _number(p[field], low, high):
                    values[field] = p[field]
                    provenance[field] = (p.get('physicalFactProvenance') or {}).get(field, 'accepted_place')
                # Invalid explicit data is not silently replaced.
            elif bounds and out.get('historicalMode') != 'documented':
                values[field] = _draw(seed, pid, field, bounds)
                provenance[field] = 'seeded_estimate_from_terrain_or_climate'
        if not values:
            continue
        inputs = {'environment': env, 'terrain': terrain, 'climate': climate, **values}
        source_id = _id(out.get('worldId'), pid, 'physical')
        rows.append({'id': source_id, 'kind': 'local_physical_conditions', 'placeIds': [pid],
                     'values': inputs, 'provenance': provenance, 'dependsOn': [],
                     'summary': str(inputs)})
        rain, temp = values.get('annualPrecipitationMm'), values.get('meanTemperatureC')
        if rain is not None:
            demand = 'water_storage_or_supply_dependency' if rain < 250 else (
                'drainage_and_runoff_attention' if rain > 1800 else 'seasonal_water_management')
            rows.append({'id': _id(source_id, 'water'), 'kind': 'water_management_need', 'placeIds': [pid],
                         'dependsOn': [source_id], 'summary': demand, 'status': 'need_not_supply'})
        if rain is not None and temp is not None:
            potential = 'limited_rainfed_growing_potential' if rain < 350 or temp < 5 else 'possible_rainfed_growing'
            rows.append({'id': _id(source_id, 'growing'), 'kind': 'ecological_potential', 'placeIds': [pid],
                         'dependsOn': [source_id], 'summary': potential, 'status': 'potential_not_production'})
    if rows:
        out['localEcology'] = {'version': VERSION, 'ready': True, 'facts': rows,
                               'limits': 'Local estimates only; no inferred stock, infrastructure or river.'}
    return out


def attach_ecological_links(world):
    """Connect to existing routes/foundations; never create a route or change access."""
    out = deepcopy(world)
    eco = out.get('localEcology') or {}
    if not eco.get('ready'):
        return out
    facts = eco['facts']
    physical = {r['placeIds'][0]: r for r in facts if r['kind'] == 'local_physical_conditions'}
    routes = (out.get('causalGeographyNetwork') or {}).get('routes') or []
    links = []
    for route in routes:
        a, b = physical.get(route.get('fromPlaceId')), physical.get(route.get('toPlaceId'))
        if not a or not b:
            continue
        ea, eb = a['values'].get('elevationM'), b['values'].get('elevationM')
        if ea is None or eb is None:
            continue
        delta = abs(ea - eb)
        links.append({'id': _id(route['id'], 'relief'), 'kind': 'route_relief_cost',
                      'placeIds': [route['fromPlaceId'], route['toPlaceId']],
                      'dependsOn': [route['id'], a['id'], b['id']],
                      'routeId': route['id'], 'elevationDifferenceM': delta,
                      'summary': 'large elevation difference: allow for additional effort' if delta >= 500 else
                                 'small elevation difference: route distance and surface still matter',
                      'status': 'planning_estimate_not_access_or_duration_override'})
    eco['routeFactors'] = links
    for foundation in out.get('settlementFoundations') or []:
        related = [r['id'] for r in facts if foundation.get('placeId') in r['placeIds']]
        if related:
            foundation['ecologicalContextIds'] = related
    return out
