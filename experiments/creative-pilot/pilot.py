"""Experimental five-prompt pipeline. No Talevyr imports, no automatic billing."""
import argparse
import json
import random
from pathlib import Path

STAGES = (
    ('rules', 'Conçois un jeu original adapté aux choix. Décris des règles universelles, les tables à allocation et listes à choix, relations, prérequis, jauges, objets et résolution. Ne sélectionne pas une intrigue. Pour ce pilote exécutable, utilise le contrat minimal D100 ci-dessous; les mécanismes supplémentaires restent des propositions explicites.'),
    ('world', 'Invente un monde cohérent à partir des règles et du cadre. Explique les conséquences sociales, techniques, matérielles et culturelles des singularités. Pas de scénario imposé. Distingue faits historiques et fiction.'),
    ('depth', 'Développe des lieux, institutions, personnes, pratiques, ressources et relations causalement reliés. Donne des identifiants stables, des faits, des motivations et ce qui peut arriver hors scène. Ne prépare pas encore une intrigue obligatoire.'),
    ('scenario', 'Conçois une aventure singulière et ouverte dans ce monde, pour deux personnages possibles sans imposer leur choix. Prépare une situation, des possibilités de jeu, plusieurs approches réellement distinctes et ce qui se passe si les joueurs refusent. Les amorces sont des abstractions ou ressorts, pas des répliques ni des actions obligatoires.'),
    ('gm', 'Conçois le maître du jeu original de cette aventure. Définis registre, rythme, style, interventions, questions de règles, mémoire et frontières de savoir. Propose des directives abstraites pour les agents, pas des paroles à réciter. Donne une ouverture fictionnelle illustrative, non obligatoire.')
)
RULE_SCHEMA = '''Objet JSON: attributes={min,max,budget,items:[{id,label}]}; talents={budget,cap,items:[{id,label,parent}]}; lists=[{id,label,items:[{id,label,attribute_bonuses:{id:int},talent_bonuses:{id:int},requires:{attribute_id:min}}]}]; dice={sides:100,min:5,max:95,critical_floor:5,critical_divisor:5,critical_failure_from:96}; resources, equipment et propositions optionnelles en données; identifiants uniques. Une liste est facultative; si présente, sélectionner exactement un item. Les relations de liste sont appliquées dans l'ordre déclaré.'''


def prompt(stage, choices, previous, seed):
    key, instruction = STAGES[stage - 1]
    # Reordering input fields and an opaque nonce perturb the prompt, not the canon.
    rng = random.Random(f'{seed}:{key}')
    fields = list(choices.items()); rng.shuffle(fields)
    envelope = dict(fields)
    return '\n'.join((instruction, 'Variation non sémantique (ne pas interpréter ni recopier): '+str(rng.getrandbits(64)),
        'CHOIX:'+json.dumps(envelope, ensure_ascii=False),
        'PRODUCTIONS PRÉCÉDENTES:'+json.dumps(previous, ensure_ascii=False),
        RULE_SCHEMA if stage == 1 else 'Retourne un objet JSON avec tes propositions, leurs références et leurs incertitudes.',
        'Respecte les choix explicites. Ne prends aucune décision à la place du joueur.'))


def require(condition, message):
    if not condition: raise ValueError(message)


def items(rows):
    result = {x['id']: x for x in rows}
    require(len(result)==len(rows), 'duplicate ids')
    return result


def validate_rules(r):
    a,t = r['attributes'],r['talents']
    aa,tt = items(a['items']),items(t['items'])
    require(aa and tt and 0<a['min']<=a['max'], 'attribute bounds')
    require(len(aa)*a['min']<=a['budget']<=len(aa)*a['max'], 'allocation infeasible')
    require(0<=t['budget']<=len(tt)*t['cap'], 'talent allocation infeasible')
    require(all(x['parent'] in aa for x in tt.values()), 'unknown parent')
    for group in items(r['lists']).values():
        require(bool(group['items']), 'empty list')
        for entry in items(group['items']).values():
            for k, refs in [('attribute_bonuses',aa),('talent_bonuses',tt),('requires',aa)]:
                require(all(x in refs and type(v) is int for x,v in entry.get(k,{}).items()), 'invalid list reference')
    d=r['dice']; require(d['sides']==100 and 1<=d['critical_floor']<=d['min']<=d['max']<d['critical_failure_from']<=100 and d['critical_divisor']>=1, 'unsupported dice contract')
    return True


def build_sheet(r, attributes, talent_points, selections):
    validate_rules(r)
    aa,tt=items(r['attributes']['items']),items(r['talents']['items']); a,t=r['attributes'],r['talents']
    require(set(attributes)==set(aa) and all(type(v) is int and a['min']<=v<=a['max'] for v in attributes.values()) and sum(attributes.values())==a['budget'], 'invalid attributes')
    require(set(talent_points)<=set(tt) and all(type(v) is int and 0<=v<=t['cap'] for v in talent_points.values()) and sum(talent_points.values())==t['budget'], 'invalid talents')
    require(set(selections)=={x['id'] for x in r['lists']}, 'wrong list selections')
    values=dict(attributes); skills={k:talent_points.get(k,0) for k in tt}
    for group in r['lists']:
        entry=items(group['items']).get(selections[group['id']]); require(entry is not None, 'unknown selection')
        require(all(values[k]>=v for k,v in entry.get('requires',{}).items()), 'ineligible selection')
        for k,v in entry.get('attribute_bonuses',{}).items(): values[k]+=v
        for k,v in entry.get('talent_bonuses',{}).items(): skills[k]+=v
    return {'attributes':values,'talents':skills,'selections':dict(selections)}


def resolve(d, score, modifier, roll):
    require(type(roll) is int and 1<=roll<=100, 'invalid roll')
    s=max(d['min'],min(d['max'],score+modifier)); crit=max(d['critical_floor'],s//d['critical_divisor'])
    if roll>=d['critical_failure_from']: outcome='critical_failure'
    elif roll<=crit: outcome='critical_success'
    elif roll<=s: outcome='success'
    else: outcome='failure'
    return {'threshold':s,'roll':roll,'outcome':outcome}


def check(r,sheet,talent,modifier,roll):
    row=items(r['talents']['items'])[talent]
    return resolve(r['dice'], sheet['attributes'][row['parent']]+sheet['talents'][talent],modifier,roll)


def validate_case(case):
    require(all(key in case for key,_ in STAGES), 'missing stage')
    r=case['rules']; validate_rules(r)
    refs=set(items(case['depth']['entities']))
    for edge in case['depth']['relations']:
        require(edge['from'] in refs and edge['to'] in refs, 'bad world reference')
    for hook in case['scenario']['hooks']:
        require(set(hook['refs'])<=refs, 'bad scenario reference')
    sheets=[build_sheet(r,**p) for p in case['players']]
    # Exhaustive outcome classification for every admissible threshold and roll.
    counts=0; d=r['dice']
    for s in range(d['min'],d['max']+1):
        outcomes=[resolve(d,s,0,roll)['outcome'] for roll in range(1,101)]
        require(sum(x in ('success','critical_success') for x in outcomes)==s, 'success probability mismatch')
        require(outcomes.count('critical_failure')==101-d['critical_failure_from'], 'critical failure mismatch')
        counts+=len(outcomes)
    return {'title':case['world']['title'],'sheets':sheets,'outcomes_checked':counts,
            'checks':[check(r,sheets[i],p['talent'],p['modifier'],p['roll']) for i,p in enumerate(case['checks'])]}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('prompt');p.add_argument('stage',type=int,choices=range(1,6));p.add_argument('case',type=Path);p.add_argument('--seed',default='variation-1')
    v=sub.add_parser('validate');v.add_argument('case',type=Path)
    args=parser.parse_args(); case=json.loads(args.case.read_text())
    if args.command=='prompt': print(prompt(args.stage,case['choices'],{k:case[k] for k,_ in STAGES[:args.stage-1] if k in case},args.seed))
    else: print(json.dumps(validate_case(case),ensure_ascii=False,indent=2))
