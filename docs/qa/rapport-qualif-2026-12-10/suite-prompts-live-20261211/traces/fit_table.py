"""Deterministic table fitter for pilot cases: 2 sheets + 2 checks against any
generated ruleset. Every candidate is verified with pilot.build_sheet before use.
Usage: fit_table.py <rules.json> <out-table.json>
"""
import json, sys

sys.path.insert(0, '/home/work/Talevyrwork/talevyr/experiments/creative-pilot')
from pilot import build_sheet, items, validate_rules, check  # noqa: E402


def allocate(attribute_spec, requires_list):
    ids = [x['id'] for x in attribute_spec['items']]
    low, high, budget = attribute_spec['min'], attribute_spec['max'], attribute_spec['budget']
    values = dict.fromkeys(ids, low)
    left = budget - sum(values.values())
    i = 0
    order = sorted(ids)  # deterministic
    while left > 0:
        key = order[i % len(order)]
        if values[key] < high:
            values[key] += 1
            left -= 1
        i += 1
    for req in requires_list:  # lift required attributes to their minimum
        for key, floor in req.items():
            if values[key] < floor:
                delta = min(floor - values[key], sum(v - low for k, v in values.items() if k != key))
                values[key] += delta
                left = delta
                for other in sorted(values, reverse=True):
                    if other == key or left <= 0:
                        continue
                    take = min(values[other] - low, left)
                    values[other] -= take
                    left -= take
    return values


def fit(rules):
    validate_rules(rules)
    a, t = rules['attributes'], rules['talents']
    talents = [x['id'] for x in t['items']]
    reqs = [entry.get('requires', {}) for group in rules['lists'] for entry in group['items']]
    players, checks = [], []
    for variant in (reqs, []):
        attributes = allocate(a, variant)
        try:
            sheets_try = []
            selections = {}
            for group in rules['lists']:
                entries = items(group['items'])
                chosen = None
                for entry in group['items']:
                    if all(attributes[k] >= v for k, v in entry.get('requires', {}).items()):
                        chosen = entry['id']
                        break
                if chosen is None:
                    raise ValueError('aucune sélection éligible pour ' + group['id'])
                selections[group['id']] = chosen
            for i in range(2):
                points = {}
                remaining = t['budget']
                for talent in (talents if i == 0 else list(reversed(talents))):
                    take = min(t['cap'], remaining)
                    if take:
                        points[talent] = take
                        remaining -= take
                sheets_try.append(build_sheet(rules, dict(attributes), dict(points), dict(selections)))
                picks = [k for k, v in points.items() if v]
                checks.append({'talent': picks[0], 'modifier': 0, 'roll': 50})
                players.append({'attributes': dict(attributes), 'talent_points': dict(points),
                                'selections': dict(selections)})
            return players, checks, sheets_try
        except ValueError:
            players, checks = [], []
            continue
    raise SystemExit('FITTER: impossible de satisfaire les sélections')


def main():
    rules = json.load(open(sys.argv[1]))
    players, checks, sheets = fit(rules)
    json.dump({'players': players, 'checks': checks}, open(sys.argv[2], 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print(f'table: 2 fiches, {len(checks)} jets -> {sys.argv[2]}')
    for i, sheet in enumerate(sheets):
        print(f'  fiche {i+1}: sel={sheet["selections"]} check={checks[i]} -> {check(rules, sheet, checks[i]["talent"], checks[i]["modifier"], checks[i]["roll"])}')


if __name__ == '__main__':
    main()
