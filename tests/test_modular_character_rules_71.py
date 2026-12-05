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


def test_rule_pack_owns_mechanical_options_and_bands():
    from branch_demo.rule_systems import resolve_reference_roll
    rules=pack('rules')
    rules.game['characterOptions']=options()
    rules.game['modularResolution']={'strong':11,'mixed':8}
    ctx=cr.catalog(pack('world',options={'classless':False}),rules=rules)
    actor=cr.build({'id':'h1','type':'human'},rules,ctx,role_id='engineer',species_id='humain')
    game=actor['rulesSheet']['ruleGame']
    proposal=build_check_proposal(rules.id,action_id='search',actor_modifier=0,game=game)
    assert '11+ strong' in proposal['difficulty'] and '8-10 mixed' in proposal['difficulty']
    roll={'total':7,'rolls':[3,4]}
    assert resolve_reference_roll('graphwrite_edge',action_id='search',roll=deepcopy(roll))['outcome']=='mixed success'
    assert resolve_reference_roll('graphwrite_edge',action_id='search',roll=deepcopy(roll),game=game)['outcome']=='failure'
    rules.game['modularResolution']={'strong':7,'mixed':8}
    with pytest.raises(ValueError,match='Bandes'):
        cr.template(rules,ctx)

def test_classless_host_filter():
    ctx=cr.catalog(pack('world',options=options()),config={'allowedCharacterRoles':['Sans classe']})
    assert [r['id'] for r in ctx['roles']]==['unclassed']


def test_engine_resolves_with_saved_bands_not_roll_metadata():
    from branch_demo import engine
    rules=pack('rules')
    rules.game['characterOptions']=options()
    rules.game['modularResolution']={'strong':11,'mixed':8}
    ctx=cr.catalog(pack('world'),rules=rules)
    actor=cr.build({'id':'h1','type':'human'},rules,ctx,role_id='engineer',species_id='humain')
    actor=json.loads(json.dumps(actor))
    state={'seed':71,'turn':1,'content':{'ruleset':{'id':rules.id}},'scene':{}}
    roll={'total':7,'rolls':[3,4],'label':'search','ruleCheckProposal':{'modularResolution':{'strong':6,'mixed':4}}}
    result=engine._resolve_turn(state,actor=actor,text='search',requested_roll=None,resolved_roll=roll)
    assert result.outcome=='failure'
