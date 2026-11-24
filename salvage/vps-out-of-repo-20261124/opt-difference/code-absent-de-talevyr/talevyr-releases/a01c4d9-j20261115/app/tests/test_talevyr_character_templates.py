"""Lot 5: numerical and contextual character contracts, without a model call."""
from copy import deepcopy
from types import SimpleNamespace as NS
import pytest
from branch_demo import character_rules as cr
from branch_demo.rule_systems import actor_action_modifier, build_check_proposal


def pack(kind, family='d20', options=None, requirements=None):
    return NS(id='test_'+kind,title='Station Méridienne',description='Un monde de jeu',module=NS(themeHints=[]),
        game={'frame':{'genre':'science_fiction','magicLevel':'none'},'ruleContract':{'family':family},
              'characterOptions':options or {},'characterRequirements':requirements or [],'publicBrief':'Réparer les réserves d’oxygène.'})


def actor_for(family='d20', setting='science_fiction', **options):
    world=pack('world',options={'setting':setting,**options});world.game['frame']['magicLevel']='medium' if setting=='fantasy' else 'none'
    rules=pack('rules',family);ctx=cr.catalog(world,pack('scenario'));role=ctx['roles'][0];origin=ctx['species'][0]
    actor=cr.build({'id':'h1','name':'Ariane','type':'human'},rules,ctx,role_id=role['id'],species_id=origin['id'])
    return actor,rules,ctx


@pytest.mark.parametrize('family',list(cr.SCALES))
@pytest.mark.parametrize('setting',list(cr.SETTINGS))
def test_every_setting_and_rule_family_is_playable(family,setting):
    actor,rules,ctx=actor_for(family,setting);sheet=actor['rulesSheet'];b=actor['characterBuild']
    cr.validate_allocation(cr.template(rules,ctx),ctx['roles'][0],ctx['species'][0],b['allocation'])
    assert sheet['family']==family and len(sheet['skills'])==10
    assert all(s['attributeId'] in b['allocation'] for s in sheet['skills'])
    assert 'Station Méridienne' in actor['biography'] and 'oxygène' in actor['biography']
    for action in ('attack','observe','parley','resist','cast_power'):
        grounded=actor_action_modifier(actor,rules.id,action)
        proposal=build_check_proposal(rules.id,action_id=action,actor_modifier=grounded['modifier'],game=sheet['ruleGame'])
        assert grounded['source'].startswith(('skill:','pool:')) and proposal['formula']
        if family=='d100':assert proposal['targetNumber']==grounded['modifier']
        if family=='d10_pool':assert proposal['formula']==f"{grounded['modifier']}d10"


def test_scenario_overrides_world_and_magic_is_contextual():
    ctx=cr.catalog(pack('world'),pack('scenario',options={'professions':[{'id':'pilot','label':'Pilote'}],
        'skills':[{'id':'special','name':'Navigation hyperspatiale'}],'attributeLabels':{'intelligence':'Navigation'}}))
    assert ctx['roles'][0]['id']=='pilot' and ctx['skills'][-1]['name']=='Navigation hyperspatiale'
    with pytest.raises(ValueError,match='magie'):
        actor_for(professions=[{'label':'Technicien','abilities':[{'id':'magic','name':'Sort','skillId':'special','kind':'magic'}]}])
    fantasy,_,_=actor_for(setting='fantasy',archetypes=['Sorcier'])
    sf,_,_=actor_for(archetypes=['Ingénieur'])
    assert fantasy['rulesSheet']['powers'][0]['kind']=='magic'
    assert sf['rulesSheet']['powers'][0]['kind']=='technique'
    assert fantasy['rulesSheet']['skills']!=sf['rulesSheet']['skills']


def test_minima_budget_origins_and_level():
    actor,rules,ctx=actor_for(professions=[{'label':'Navigateur','minimums':{'wits':15}}],species=[{'id':'adapted','label':'Adapté','bonuses':{'wits':1}}])
    role=ctx['roles'][0];origin=ctx['species'][0];t=cr.template(rules,ctx)
    minimum,_=cr.limits(t,role,origin,{'minimums':{'wits':10}})
    assert minimum['intelligence']==15
    assert next(a for a in actor['rulesSheet']['attributes'] if a['id']=='intelligence')['value']>=15
    allocation=deepcopy(actor['characterBuild']['allocation']);allocation['strength']+=1
    with pytest.raises(ValueError):cr.validate_allocation(t,role,origin,allocation)
    allocation['strength']=True
    with pytest.raises(ValueError):cr.validate_allocation(t,role,origin,allocation)
    high=cr.build(actor,rules,ctx,role_id=role['id'],species_id=origin['id'],level=5)
    assert high['rulesSheet']['creation']['budget']>t['budget'] and high['level']==5
    with pytest.raises(ValueError):cr.template(rules,ctx,11)


def test_random_reproducible_and_budget_valid():
    actor,rules,ctx=actor_for();role=ctx['roles'][0];origin=ctx['species'][0]
    def gen(seed):return cr.build(actor,rules,ctx,role_id=role['id'],species_id=origin['id'],randomize=True,seed=seed)['characterBuild']['allocation']
    assert gen(9)==gen(9) and gen(9)!=gen(12)


def test_imposed_roster_exact_count_and_private_requirements():
    ctx=cr.catalog(pack('world',options={'archetypes':['Ingénieur','Diplomate']}),pack('scenario',requirements=[{'roleId':'ingenieur','privateHook':'secret-mecanique','publicBrief':'Entretenir les sas.'}]))
    with pytest.raises(ValueError,match='imposés'):cr.party_plan(ctx,2,0,False)
    plan=cr.party_plan(ctx,2,1,True)
    assert len(plan['slots'])==3 and plan['slots'][0]['roleId']=='ingenieur'
    ctx['requirements'][0]['count']=4
    with pytest.raises(ValueError,match='plus de personnages'):cr.party_plan(ctx,2,1,True)


def test_all_actor_types_and_npc_occupation():
    _,rules,ctx=actor_for();actors={'humans':[{'id':'h','name':'H','type':'human'}],
        'aiPlayers':[{'id':'ai','name':'C','type':'ai'}],
        'npcs':[{'id':'n','name':'Marshal','role':'Agent de sécurité','type':'npc'},
                {'id':'e','name':'Rival','role':'Chasseur','type':'npc','actorCategory':'antagonist'}]}
    cast=cr.cast(actors,rules,ctx,cr.party_plan(ctx,1,1,False),{},123)
    assert cast['npcs'][0]['archetype']=='Agent de sécurité'
    assert cast['npcs'][1]['level']==2
    assert cast['npcs'][0]['rulesSheet']['skills'][0]['training']>0
    for group in cast.values():
        assert all(a['rulesSheet']['attributes'] and a['rulesSheet']['skills'] and a['rulesSheet']['powers'] for a in group)


@pytest.mark.parametrize('family',list(cr.SCALES))
def test_ability_cost_bonus_single_consumption(family):
    actor,_,_=actor_for(family,archetypes=['Ingénieur']);power=actor['rulesSheet']['powers'][0]
    before=cr.modifier(actor,'cast_power')['modifier'];reserve=next(r for r in actor['resources'] if r['id']=='character_effort')
    cr.activate(actor,power['id'])
    assert reserve['current']==reserve['max']-power['cost']
    assert cr.modifier(actor,'cast_power')['modifier']>before
    with pytest.raises(ValueError,match='attend'):cr.activate(actor,power['id'])
    cr.consume(actor,'attack');assert actor['rulesSheet']['activeAbility']
    cr.consume(actor,'cast_power');assert not actor['rulesSheet']['activeAbility']
    assert cr.modifier(actor,'cast_power')['modifier']==before
    cr.activate(actor,power['id']);cr.consume(actor,'cast_power')
    with pytest.raises(ValueError,match='insuffisante'):cr.activate(actor,power['id'])


def test_conflicting_impossible_requirements_fail():
    with pytest.raises(ValueError,match='budget'):
        actor_for(professions=[{'label':'Expert','minimums':{a[0]:18 for a in cr.ATTRS['d20']}}])
    with pytest.raises(ValueError,match='absente'):actor_for(professions=[{'label':'Expert','species':['elf']}])


def test_recovery_is_bounded_and_requires_success():
    actor,_,_=actor_for();track=next(r for r in actor['resources'] if r['id']=='character_effort');track['current']=0
    assert cr.recover_effort(actor,'recover','failure')==0
    assert cr.recover_effort(actor,'attack','success')==0
    assert cr.recover_effort(actor,'recover','success')==1
    assert cr.recover_effort(actor,'recover','mixed success')==1
    assert cr.recover_effort(actor,'recover','success')==0


def test_native_action_aliases_and_npc_specific_template():
    actor,rules,ctx=actor_for('d10_pool',archetypes=['Diplomate'])
    assert cr.modifier(actor,'mislead')['skill']=='social'
    assert cr.modifier(actor,'command')['skill']=='social'
    assert cr.modifier(actor,'feed')['skill']=='stealth'
    npc={'id':'npc','type':'npc','archetype':'Diplomate','species':'Synthétique',
        'characterTemplate':{'trainedSkills':['resistance'],'abilities':[{'id':'shield','name':'Écran de défense','skillId':'resistance'}]}}
    local=cr.actor_context(ctx,npc);role=local['roles'][0]
    built=cr.build(npc,rules,local,role_id=role['id'],species_id='synthetique')
    assert built['rulesSheet']['powers'][0]['id']=='shield' and built['species']=='Synthétique'


def test_host_role_filter_keeps_scenario_rules_and_live_resource_projection():
    world=pack('world',options={'professions':[{'id':'engineer','label':'Ingénieur','minimums':{'wits':14},'abilities':[{'id':'diagnostic','name':'Diagnostic','skillId':'special'}]}]})
    ctx=cr.catalog(world,config={'allowedCharacterRoles':['Ingénieur']})
    assert ctx['roles'][0]['id']=='engineer' and ctx['roles'][0]['minimums']=={'wits':14}
    actor=cr.build({'id':'a','type':'human'},pack('rules'),ctx,role_id='engineer',species_id='humain')
    cr.activate(actor,'diagnostic');assert actor['resources']==actor['rulesSheet']['resourceTracks']
    cr.recover_effort(actor,'recover','success');assert actor['resources']==actor['rulesSheet']['resourceTracks']
