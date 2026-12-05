"""Lot 71: data-defined mechanical vocabulary on the existing sheet path."""
from copy import deepcopy
from types import SimpleNamespace as NS
import json
import pytest
from branch_demo import character_rules as cr
from branch_demo.rule_systems import actor_action_modifier, build_check_proposal

def pack(kind, family='2d6', options=None):
    return NS(id='test_'+kind,title='Station Méridienne',description='Station',
              module=NS(themeHints=[]),game={'frame':{'genre':'science_fiction','magicLevel':'none'},
                  'ruleContract':{'family':family},'characterOptions':options or {}})

def options():
    return {
        'attributes':[{'id':'custom_'+k,'name':'Attribute '+k,'stat':k} for k in cr.STATS],
        'skills':[{'id':'pressure_engineering','name':'Pressure engineering','stat':'wits',
                   'attributeId':'custom_wits','description':'Diagnose a pressure circuit.'}],
        'actionSkills':{'search':'pressure_engineering'},
        'professions':[{'id':'engineer','label':'Ingénieur','trainedSkills':['pressure_engineering'],
                        'abilities':[{'id':'diagnostic','name':'Diagnostic','skillId':'pressure_engineering'}]}],
        'classless':True,
    }

def build(family='2d6', opts=None, role='engineer'):
    ctx=cr.catalog(pack('world',options=options() if opts is None else opts))
    rules=pack('rules',family)
    actor=cr.build({'id':'h1','name':'Ariane','type':'human'},rules,ctx,role_id=role,species_id='humain')
    return actor,rules,ctx

@pytest.mark.parametrize('family',list(cr.SCALES))
def test_custom_skill_changes_real_check_and_survives_serialization(family):
    actor,rules,ctx=build(family)
    sheet=actor['rulesSheet']
    skill=next(s for s in sheet['skills'] if s['id']=='pressure_engineering')
    assert skill['attributeId']=='custom_wits' and skill['training']>0
    before=actor_action_modifier(actor,rules.id,'search')
    assert before['skill']=='pressure_engineering' and before['modifier']==skill['value']
    cr.activate(actor,'diagnostic')
    after=actor_action_modifier(actor,rules.id,'search')
    assert after['abilityBonus']>0
    proposal=build_check_proposal(rules.id,action_id='search',actor_modifier=after['modifier'],game=sheet['ruleGame'])
    assert proposal['skill']=='pressure_engineering' and proposal['baseModifier']==after['modifier']
    restored=json.loads(json.dumps(actor))
    assert actor_action_modifier(restored,rules.id,'search')==after
    cr.consume(restored,'attack')
    assert restored['rulesSheet']['activeAbility']
    cr.consume(restored,'search')
    assert actor_action_modifier(restored,rules.id,'search')==before
    rebuilt=cr.build(actor,rules,ctx,role_id='engineer',species_id='humain',
                     allocation=actor['characterBuild']['allocation'])
    assert rebuilt['rulesSheet']['skills']==sheet['skills']

def test_classless_is_not_a_hidden_profession_bonus():
    actor,rules,ctx=build(role='unclassed')
    sheet=actor['rulesSheet']
    assert sheet['classless'] and not sheet['perks'] and not sheet['powers']
    assert all(s['training']==s['perkBonus']==0 for s in sheet['skills'])
    assert all(a['min']==sheet['creation']['minimums'][a['id']] for a in sheet['attributes'])
    assert actor_action_modifier(actor,rules.id,'search')['skill']=='pressure_engineering'
    assert cr.template(rules,ctx,2)['budget']>cr.template(rules,ctx,1)['budget']

@pytest.mark.parametrize('mutation',[
    lambda o:o['attributes'].pop(),
    lambda o:o['skills'].append(deepcopy(o['skills'][0])),
    lambda o:o['actionSkills'].update(search='missing'),
    lambda o:o['skills'][0].update(attributeId='missing'),
    lambda o:o['skills'][0].update(formula='exec(arbitrary_code)'),
    lambda o:o['professions'][0].update(trainedSkills=['missing']),
])
def test_invalid_definitions_fail_before_character_is_created(mutation):
    opts=options();mutation(opts)
    with pytest.raises(ValueError):
        build(opts=opts)
