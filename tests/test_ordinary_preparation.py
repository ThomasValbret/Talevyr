"""Bounded prepared-material contract; all paths set before app imports."""
import os,tempfile,json
from pathlib import Path
R=Path(tempfile.mkdtemp(prefix='talevyr-ordinary-contract-'))
os.environ.update(DB_PATH=str(R/'game.sqlite'),TALEVYR_BETA_ROOT=str(R/'control'),TALEVYR_BETA_SPACES=str(R/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(R/'transport'),TALEVYR_REGIE_DB=str(R/'regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(R/'none.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
from copy import deepcopy
from branch_demo import engine,narrative_focus

def state():
 return {'config':{'scenarioMode':'generate'},'turn':0,'lobby':{'phase':'preparation'},'preparedScenario':{},'actors':{'humans':[{'id':'alice','name':'Alice'}],'npcs':[]},'campaignFrame':{'sceneLocationId':'canal','locations':[{'id':'canal','name':'Canal','aliases':[]}]},'scene':{'location':'Canal','objective':'Ancien objectif'},'content':{}}
def proposal():
 return {'title':'La vanne','summary':'Le passage du canal est interrompu, une vanne peut être remise en service.','objective':'Rétablir la vanne pour vérifier le passage.','hiddenTruth':'Une pièce est usée, aucune personne ne l’a sabotée.','leadWeb':[{'playerView':'Examiner la vanne'},{'playerView':'Demander conseil au veilleur'}],'fronts':[{'name':'Canal','pressure':'interruption'}],'completionRequirements':[{'family':'location_state','consequenceId':'sluice-latch','field':'condition','equals':'repaired'}],'consequenceReferences':[{'family':'location_state','consequenceId':'sluice-latch','locationId':'canal','label':'Vanne de répartition'}]}
def test_normal_generated_plan_installs_conditions_before_play():
 s=state();p=engine._normalize_provider_scenario_plan(proposal());narrative_focus.replace_generated_plan(s,p)
 assert s['scene'].get('completionRequirements')==proposal()['completionRequirements']
 assert s['scene']['objective']==proposal()['objective']
 assert not ((s.get('canonicalConsequenceLedger')or{}).get('records')),'A future reference must not create a material fact'

import pytest
@pytest.mark.parametrize('mutation',[
 lambda p:p['consequenceReferences'][0].update(locationId='secret-other-place'),
 lambda p:p['completionRequirements'][0].update(consequenceId='undefined'),
 lambda p:p['completionRequirements'][0].update(family='possession'),
 lambda p:p['completionRequirements'][0].update(knownByActorId='outsider'),
 lambda p:p['consequenceReferences'][0].update(command='execute'),
 lambda p:p.update(completionRequirements=p['completionRequirements']*2),
 lambda p:p['consequenceReferences'][0].update(consequenceId='Silent Renaming'),
 lambda p:p.update(consequenceReferences=None),
])
def test_invalid_reference_rejected_before_any_scenario_mutation(mutation):
 s=state();before=deepcopy(s);p=proposal();mutation(p)
 with pytest.raises(ValueError):narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 assert s==before


def test_open_goals_stay_open_and_future_references_reach_real_gm_context():
 from branch_demo import prepared_objectives as po
 s=state();p=proposal();narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 assert 'sluice-latch'in po.gm_context(s) and 'NOT acquired facts'in po.gm_context(s)
 assert 'preparedObjective'not in engine._player_state_projection(s)['scene']
 assert 'completionRequirements'not in engine._player_state_projection(s)['scene']
 p.pop('completionRequirements');p.pop('consequenceReferences');p['objective']='Parler librement aux habitants.'
 narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 assert 'completionRequirements'not in s['scene'] and po.gm_context(s)==''


def test_invalidation_preserves_unrelated_checkpoints_and_manual_conditions():
 from branch_demo import prepared_objectives as po,campaign_frame as cf
 s=state();narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(proposal()))
 s['asyncPreparation']={'tasks':{'scenario_plan':{'dependsOn':[]},'opening_frame':{'dependsOn':['scenario_plan']},'rules_context':{'dependsOn':[]}}}
 s['preparationArtifacts']={'tasks':{'scenario_plan':{'inputFingerprint':'old'},'rules_context':{'marker':'independent'}}}
 assert 'scenario_plan'in cf.invalidate_changed(s)
 assert 'completionRequirements'not in s['scene']
 assert s['preparationArtifacts']['tasks']['rules_context']=={'marker':'independent'}
 s['scene']['completionRequirements']=proposal()['completionRequirements'];po.invalidate(s)
 assert s['scene']['completionRequirements']==proposal()['completionRequirements']


def test_distinct_mechanism_and_proposal_wrong_established_place_are_bounded():
 from branch_demo import canonical_consequences as cc
 s=state();s['campaignFrame']['locations'].append({'id':'quay','name':'Quai'})
 p=proposal();p['objective']='Rétablir le frein pour vérifier le treuil.'
 p['completionRequirements'][0]['consequenceId']='hoist-brake';p['consequenceReferences'][0].update(consequenceId='hoist-brake',label='Frein de treuil')
 narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 public='Le frein est remis en état et le treuil fonctionne.'
 raw=public+'<canonical_consequences>'+json.dumps([{'family':'location_state','consequenceId':'hoist-brake','actorId':'alice','evidence':public,'data':{'locationId':'quay','label':'Frein de treuil','condition':'repaired'}}])+'</canonical_consequences>'
 text,rows=cc.split_gm_consequence_proposals(raw)
 r=cc.process_gm_consequence_proposals(s,rows,public_text=text,auto_commit_grounded_shared=True,acting_actor_id='alice',resolved_outcome='accepted')
 assert not r['committed']
 assert s['canonicalConsequenceProposals']['rows'][-1]['reviewReason']=='prepared_material_reference_mismatch'


def test_explicit_canonical_mode_requires_world_and_actor_knowledge_and_valid_resolution():
 from branch_demo import prepared_objectives as po,canonical_consequences as cc
 s=state();s['actors']['humans'].append({'id':'bob','name':'Bob'})
 p=proposal();p['completionMode']='canonical_requirements'
 narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 assert not po.ready(s,'alice','freeform')
 cc.apply_canonical_consequence(s,family='location_state',consequence_id='sluice-latch',visibility='actors',visible_actor_ids=['bob'],data={'locationId':'canal','label':'Vanne','condition':'repaired'},summary='Réparation connue de Bob seulement.')
 assert not po.ready(s,'alice','success')
 assert po.ready(s,'bob','success') and not po.ready(s,'bob','failure')
 assert s['scene'].get('progress',0)==0
 # Legacy conditions remain necessary clock gates, never silently upgraded.
 legacy=state();narrative_focus.replace_generated_plan(legacy,engine._normalize_provider_scenario_plan(proposal()))
 assert not po.canonical_mode(legacy)

@pytest.mark.parametrize('patch',[{'completionMode':'arbitrary'},{'completionMode':'canonical_requirements','completionRequirements':[],'consequenceReferences':[]}])
def test_invalid_completion_mode_does_not_mutate_preparation(patch):
 s=state();before=deepcopy(s);p=proposal();p.update(patch)
 with pytest.raises(ValueError):narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 assert s==before


from test_talevyr_lot5_integration import game
from test_world_engine_continuity import setup,persist,command

@pytest.mark.parametrize('material',['partially_repaired','repaired'])
def test_public_action_consumes_explicit_prepared_mode_without_fabricated_clock(game,monkeypatch,material):
 from branch_demo import prepared_objectives as po
 from branch_demo.session_authority import authority_snapshot
 c,sid,cap,actor,s=setup(game,monkeypatch,'placeholder')
 ref=(s.get('campaignFrame')or{})['sceneLocationId']
 p=proposal();p['completionMode']='canonical_requirements';p['consequenceReferences'][0]['locationId']=ref
 # Separate technical witness initialization; normal creation/browser proof is separate.
 po.install(s,po.validate(s,p));s['scene'].update(progress=0,status='active',objective=p['objective'])
 text='L’appui est stabilisé, mais la vanne reste inutilisable.' if material=='partially_repaired' else 'La vanne est réparée et son écoulement fonctionne à nouveau.'
 row={'family':'location_state','consequenceId':'sluice-latch','actorId':actor,'evidence':text,'data':{'locationId':ref,'label':'Vanne de répartition','condition':material,'accessible':material=='repaired'}}
 response=text+'<gm_ruling>{"mode":"accept","outcome":"final"}</gm_ruling><canonical_consequences>'+json.dumps([row],ensure_ascii=False)+'</canonical_consequences>'
 from branch_demo import providers
 monkeypatch.setattr(providers,'call_chat_provider',lambda **kw:{'text':response,'provider':kw['provider'],'model':kw['model']})
 persist(sid,s);before_xp=engine._get_actor_by_id(s,actor)['progression']['xp']
 body={'actorId':actor,'text':'Je règle l’appui, puis le joint du mécanisme.','expressionClass':'declared_intent'}
 rev=authority_snapshot(sid)['revision'];key='ordinary-direct-material-'+material
 h={'X-Table-Capability':cap,'X-Command-Id':key,'X-Expected-Revision':str(rev)}
 r=c.post('/api/play/sessions/'+sid+'/action',json=body,headers=h);assert r.status_code==200,r.text
 after=engine._load_session_state(sid)
 assert after['scene']['progress']==0,'No clock-filling bonus'
 assert after['scene']['status']==('resolved'if material=='repaired'else'active'), {'resolution':after.get('lastResolution'),'proposals':after.get('canonicalConsequenceProposals'),'contract':after['scene'].get('preparedObjective'),'records':after.get('canonicalConsequenceLedger',{}).get('records')}
 assert engine._get_actor_by_id(after,actor)['progression']['xp']==before_xp+(2 if material=='repaired'else 0)
 assert after['lastResolution']['actorProgression']==engine._get_actor_by_id(after,actor)['progression'],'The returned summary includes the actual closure reward'
 if material=='repaired':assert engine._player_state_projection(after)['scene']['completionReason']=='validated_material_effect'
 replay=c.post('/api/play/sessions/'+sid+'/action',json=body,headers=h)
 assert replay.status_code==200 and replay.json()['authority']['duplicate']
 assert engine._load_session_state(sid)==after


def test_stale_belief_never_completes_a_current_physical_goal():
 from branch_demo import prepared_objectives as po,canonical_consequences as cc
 s=state();s['actors']['humans'].append({'id':'bob','name':'Bob'})
 p=proposal();p['completionMode']='canonical_requirements';p['completionRequirements'][0]['knownByActorId']='$actor'
 narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p))
 cc.apply_canonical_consequence(s,family='location_state',consequence_id='sluice-latch',visibility='shared',data={'locationId':'canal','label':'Vanne','condition':'repaired'},summary='V1 publique.')
 assert po.ready(s,'alice','success')
 cc.apply_canonical_consequence(s,family='location_state',consequence_id='sluice-latch',visibility='actors',visible_actor_ids=['bob'],data={'locationId':'canal','label':'PRIVATE-V2','condition':'damaged'},summary='PRIVATE-V2')
 assert not po.ready(s,'alice','success') and not po.ready(s,'bob','success')
 assert 'PRIVATE-V2'not in json.dumps(cc.consequence_summary(s,actor_id='alice'))


def test_prepared_completion_is_not_reused_for_a_new_scene_or_rewritten_goal():
 from branch_demo import prepared_objectives as po
 s=state();p=proposal();p['completionMode']='canonical_requirements'
 narrative_focus.replace_generated_plan(s,engine._normalize_provider_scenario_plan(p));assert po.canonical_mode(s)
 s['scene']['objective']='Un autre objectif';assert not po.canonical_mode(s)
 s['scene']['objective']=p['objective'];s['scene']['id']='next-scene';assert not po.canonical_mode(s)
 po.invalidate(s);assert 'completionRequirements'not in s['scene']


def test_authorized_scene_transition_does_not_carry_old_prepared_goal(game,monkeypatch):
 from branch_demo import prepared_objectives as po
 from branch_demo.session_authority import issue_capability,authority_snapshot
 c,sid,cap,actor,s=setup(game,monkeypatch,'OK');p=proposal();p['completionMode']='canonical_requirements';p['consequenceReferences'][0]['locationId']=s['campaignFrame']['sceneLocationId']
 s['scene']['objective']=p['objective'];po.install(s,po.validate(s,p));persist(sid,s)
 host=issue_capability(sid,role='operator')['token']
 r=c.post('/api/play/sessions/'+sid+'/scene/transition',json={'location':'Atelier suivant','objective':'Discuter de la suite.'},headers={'X-Table-Capability':host,'X-Command-Id':'ordinary-authorized-next-scene','X-Expected-Revision':str(authority_snapshot(sid)['revision'])})
 assert r.status_code==200,r.text
 after=engine._load_session_state(sid)
 assert after['scene']['objective']=='Discuter de la suite.'
 assert 'completionRequirements'not in after['scene'] and 'preparedObjective'not in after['scene']
